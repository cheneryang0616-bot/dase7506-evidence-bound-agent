"""Grounded synthesis: an LLM writes claims, each bound to retrieved evidence."""
from __future__ import annotations

import re

from ..llm import chat
from .common import parse_json

SYSTEM = """You answer a question using ONLY the evidence supplied below.
Return ONE JSON object:
{"refuse":false,"claims":[{"text":"one sentence","citations":["chunk_id"],"data":["stage 22 p99 = 7.43 um"]}]}

Rules:
- Every claim must cite at least one chunk_id or one data line from the evidence.
- Use only numbers that appear in the cited chunk or the data lines. Do not add outside knowledge.
- If the evidence cannot answer the question, set refuse=true and write one claim that states what is missing,
  citing the card that shows the gap.
- Keep the answer to at most six claims. Do not cite a page number as a fact."""


def _evidence_text(docs: list[dict], data: list[dict]) -> str:
    lines = []
    for d in docs:
        lines.append(f"[{d['chunk_id']}] {d['doc']} §{d['section']} p.{d['page']}: {d['text']}")
    for item in data:
        lines.append(f"DATA stage {item['stage']} ({item['time_h']} h) {item['metric']} = {item['value']:g} {item['unit']}")
    return "\n".join(lines)


def _numbers(text: str) -> list[str]:
    # Ignore digits glued to letters (p99) and require a word boundary before the number.
    return re.findall(r"(?<![A-Za-z])-?\d+(?:\.\d+)?", text)


def verify_claims(claims: list[dict], docs: list[dict], data: list[dict]) -> tuple[list[dict], list[dict]]:
    """Keep claims whose citations exist and whose numbers occur in the cited evidence."""
    by_id = {d["chunk_id"]: d for d in docs}
    data_text = " ".join(
        f"stage {item['stage']} ({item['time_h']} h) {item['metric']} = {item['value']:g} {item['unit']}"
        for item in data
    )
    values = []
    for item in data:
        values.append(f"{item['value']:g}")
        values.append(f"{item['time_h']:g}")
    for a in data:
        for b in data:
            if a["metric"] == b["metric"]:
                values.append(f"{b['value'] - a['value']:g}")
    supported, rejected = [], []
    for claim in claims:
        text = str(claim.get("text", "")).strip()
        if not text:
            continue
        cites = [c for c in claim.get("citations", []) if c in by_id]
        data_refs = [d for d in claim.get("data", []) if isinstance(d, str)]
        if not cites and not data_refs:
            rejected.append({"text": text, "reason": "no citation or data reference"})
            continue
        corpus = " ".join(by_id[c]["text"] for c in cites) + " " + data_text
        missing = [n for n in _numbers(text) if n not in corpus and not any(n == v or n in v for v in values)]
        if missing:
            rejected.append({"text": text, "reason": f"numbers not in evidence: {missing}"})
            continue
        supported.append({"text": text, "citations": cites, "data": data_refs})
    return supported, rejected


def synthesize(question: str, docs: list[dict], data: list[dict], live: bool = False) -> dict:
    """Return {'refuse': bool, 'claims': [...], 'error': str|None}."""
    evidence = _evidence_text(docs, data)
    if not evidence.strip():
        return {"refuse": True, "claims": [], "error": "no evidence retrieved"}
    user = f"Question: {question}\n\nEvidence:\n{evidence}"
    try:
        text = chat(
            [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
            live=live,
            max_tokens=900,
        )
        obj = parse_json(text)
        claims = obj.get("claims", [])
        if not isinstance(claims, list):
            raise ValueError("claims must be a list")
        return {"refuse": bool(obj.get("refuse", False)), "claims": claims, "error": None}
    except Exception as exc:
        return {"refuse": True, "claims": [], "error": str(exc)[:200]}
