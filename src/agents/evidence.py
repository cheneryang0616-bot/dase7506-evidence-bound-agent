"""Evidence needs, post-retrieval coverage, targeted repair and selection."""
from __future__ import annotations

import re

from ..tools import ToolError, query_depth, search_docs
from ..tools.docs import _BM25, _tokens
from ..tools.depth import valid_stages

GENERIC = {"stage", "hour", "h", "boundary", "boundaries", "mapping", "mapp", "boundari", "table", "card", "test"}
STOP = {
    "the", "a", "an", "of", "at", "in", "on", "for", "to", "and", "or", "is", "are",
    "was", "were", "be", "by", "with", "from", "that", "this", "it", "as", "which",
    "what", "how", "does", "do", "did", "can", "could", "should", "would", "need",
    "needs", "value", "values", "give", "given", "paper", "table", "card",
}
NUMERIC = re.compile(
    r"p99|p99\.9|depth|micromet|micrometer|\bum\b|increase|difference|fraction|"
    r"ratio|maximum|highest|worn|stage\s*\d+"
)
METRIC_WORDS = (
    ("p99.9", "p99_9"), ("p99_9", "p99_9"), ("worn", "worn_frac"),
    ("fraction", "worn_frac"), ("profile", "profile_top10"), ("max", "max"),
)


def normalize_needs(raw) -> list[dict]:
    """Accept strings (v1) or objects (v2); return typed evidence needs."""
    out = []
    if not isinstance(raw, list):
        return out
    for item in raw:
        if isinstance(item, dict):
            kind = item.get("kind") or ("data" if NUMERIC.search(str(item)) else "doc")
            need = {"kind": kind}
            if kind == "data":
                need["stage"] = item.get("stage")
                need["metric"] = item.get("metric") or "p99"
            else:
                need["query"] = item.get("query") or item.get("need") or str(item)
            need["why"] = item.get("why", "")
            out.append(need)
        else:
            text = str(item)
            if NUMERIC.search(text):
                stage, metric = _stage_metric(text)
                out.append({"kind": "data", "stage": stage, "metric": metric or "p99", "why": text})
            else:
                out.append({"kind": "doc", "query": text, "why": text})
    return out


def need_text(need: dict) -> str:
    if need.get("kind") == "data":
        return f"p99 depth at stage {need.get('stage')}"
    return need.get("query", "")


def _content(text: str) -> set[str]:
    return {t for t in _tokens(text) if t not in STOP and len(t) > 1}


def _key_terms(need: str) -> set[str]:
    return {t for t in _content(need) - GENERIC if not t.isdigit()}


def _best_doc(need: str, docs: list[dict]) -> dict | None:
    if not docs:
        return None
    hits = _BM25(docs).search(need, k=1)
    return hits[0] if hits else None


def _doc_covers(need: str, docs: list[dict]) -> bool:
    best = _best_doc(need, docs)
    if best is None:
        return False
    keys = _key_terms(need)
    if keys and not (keys & _content(best["text"])):
        return False
    return _overlap(need, best["text"]) >= 0.25 or bool(keys)


def _overlap(need: str, text: str) -> float:
    a, b = _content(need), _content(text)
    if not a:
        return 0.0
    return len(a & b) / len(a)


def _stage_metric(need: str):
    m = re.search(r"stage\s*(\d+)", need.lower())
    if not m:
        return None, None
    stage = int(m.group(1))
    if stage not in valid_stages():
        return None, None
    metric = "p99"
    low = need.lower()
    for word, name in METRIC_WORDS:
        if word in low:
            metric = name
            break
    return stage, metric


def assess(needs: list[dict], docs: list[dict], data: list[dict]) -> dict:
    covered, gaps = [], []
    for need in needs:
        if need.get("kind") == "data":
            stage, metric = need.get("stage"), need.get("metric")
            ok = any(d["stage"] == stage and d["metric"] == metric for d in data)
        else:
            ok = _doc_covers(need_text(need), docs)
        (covered if ok else gaps).append(need)
    return {"covered": covered, "gaps": gaps}


def repair(needs: list[dict], docs: list[dict], data: list[dict], max_rounds: int = 2):
    """Targeted retrieval / depth lookup for uncovered needs; returns docs, data, report."""
    report = {"needs": needs, "rounds": [], "added_cards": [], "added_values": []}
    docs, data = list(docs), list(data)
    seen = {d["chunk_id"] for d in docs}
    for _ in range(max_rounds):
        state = assess(needs, docs, data)
        if not state["gaps"]:
            break
        log = {"queries": [], "gaps": [need_text(n) for n in state["gaps"]]}
        for need in state["gaps"]:
            if need.get("kind") == "data":
                stage, metric = need.get("stage"), need.get("metric")
                if stage in valid_stages():
                    try:
                        item = query_depth(stage, metric)
                        if not any((d["stage"], d["metric"]) == (stage, metric) for d in data):
                            data.append(item)
                            report["added_values"].append({"stage": stage, "metric": metric})
                        log["queries"].append(f"query_depth({stage},{metric})")
                    except ToolError:
                        pass
            else:
                query = need_text(need)
                log["queries"].append(f"search_docs({query!r})")
                hits = search_docs(query, k=5)
                keys = _key_terms(query)
                if keys and not any(keys & _content(h["text"]) for h in hits):
                    key_query = " ".join(sorted(keys))
                    log["queries"].append(f"search_docs({key_query!r})")
                    hits += search_docs(key_query, k=5)
                for hit in hits:
                    if hit["chunk_id"] not in seen:
                        seen.add(hit["chunk_id"])
                        docs.append(hit)
                        report["added_cards"].append(hit["chunk_id"])
        report["rounds"].append(log)
    docs.sort(key=lambda d: d.get("score", 0.0), reverse=True)
    state = assess(needs, docs, data)
    report["covered"] = [need_text(n) for n in state["covered"]]
    report["gaps"] = [need_text(n) for n in state["gaps"]]
    return docs, data, report


def select_docs(needs: list[dict], docs: list[dict], max_docs: int = 3) -> list[dict]:
    selected = []
    for need in needs:
        if need.get("kind") != "doc" or not docs:
            continue
        keys = _key_terms(need_text(need))
        pool = [d for d in docs if not keys or keys & _content(d["text"])] or docs
        best = _best_doc(need_text(need), pool)
        if best is not None and best["chunk_id"] not in {d["chunk_id"] for d in selected}:
            selected.append(best)
    if not selected:
        selected = docs[:2]
    return selected[:max_docs]
