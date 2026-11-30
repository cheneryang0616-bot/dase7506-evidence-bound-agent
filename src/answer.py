"""Execute a plan and build an extractive, citation-bearing answer."""
from __future__ import annotations

from .agents import evidence
from .agents.synthesis import synthesize, verify_claims
from .tools import ToolError, query_depth, search_docs


def execute(plan: list[dict], docs_k: int | None = None) -> dict:
    data, docs, errors = [], [], []
    seen = set()
    for call in plan:
        try:
            if call["tool"] == "query_depth":
                data.append(query_depth(**call["args"]))
            elif call["tool"] == "search_docs":
                args = dict(call["args"])
                if docs_k is not None:
                    args["k"] = docs_k
                for hit in search_docs(**args):
                    if hit["chunk_id"] not in seen:
                        seen.add(hit["chunk_id"])
                        docs.append(hit)
        except (ToolError, TypeError, ValueError) as exc:
            errors.append(f"{call['tool']}: {exc}")
    docs.sort(key=lambda d: d.get("score", 0.0), reverse=True)
    return {"data": data, "docs": docs, "errors": errors}


def _quote(text: str, limit: int = 420) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def build(question: str, plan_result: dict, docs_k: int | None = None, claim_check: bool = True) -> dict:
    executed = execute(plan_result.get("plan", []), docs_k=docs_k)
    data, docs, errors = executed["data"], executed["docs"], executed["errors"]
    needs = plan_result.get("evidence_needs") or []
    evidence_report = None
    if plan_result.get("evidence_check") and needs:
        docs, data, evidence_report = evidence.repair(needs, docs, data)
    missing = list(plan_result.get("missing", [])) + errors
    if evidence_report and evidence_report.get("gaps"):
        missing.extend(f"no evidence for: {g}" for g in evidence_report["gaps"])
    refuse = bool(plan_result.get("refuse")) or not (data or docs)

    data_lines = []
    numbers = []
    for item in data:
        data_lines.append(
            f"Stage {item['stage']} ({item['time_h']} h): {item['label']} = {item['value']:g} {item['unit']}."
        )
        numbers.append(item["value"])
    if len(data) >= 2 and data[0]["metric"] == data[-1]["metric"]:
        diff = data[-1]["value"] - data[0]["value"]
        numbers.append(round(diff, 4))
        data_lines.append(
            f"Difference between stage {data[0]['stage']} and stage {data[-1]['stage']}: "
            f"{diff:+g} {data[0]['unit']}."
        )

    doc_lines = [
        f"[{d['chunk_id']}] {d['doc']} §{d['section']} p.{d['page']}: \"{_quote(d['text'])}\""
        for d in docs[:8]
    ]

    top_docs = evidence.select_docs(needs, docs) if needs else docs[:2]
    if data and top_docs:
        conclusion = " ".join(data_lines) + " Documentation: " + " ".join(
            f"{d['doc']} §{d['section']} p.{d['page']}: {_quote(d['text'], 220)}" for d in top_docs
        )
    elif data:
        conclusion = " ".join(data_lines)
    elif top_docs:
        conclusion = " ".join(
            f"According to {d['doc']} §{d['section']} p.{d['page']}: {_quote(d['text'])}" for d in top_docs
        )
    else:
        conclusion = "Cannot answer from the available evidence."

    synthesis_meta = None
    primary_override = None
    if plan_result.get("synthesis") and not refuse and docs:
        synth = synthesize(question, docs, data, live=bool(plan_result.get("synthesis_live")))
        if claim_check:
            supported, rejected = verify_claims(synth.get("claims", []), docs, data)
        else:
            supported = [
                {"text": c.get("text", ""), "citations": [x for x in c.get("citations", []) if x in {d["chunk_id"] for d in docs}], "data": c.get("data", [])}
                for c in synth.get("claims", []) if c.get("text")
            ]
            rejected = []
        synthesis_meta = {
            "refuse": synth.get("refuse"),
            "supported": len(supported),
            "rejected": rejected,
            "error": synth.get("error"),
        }
        if synth.get("error"):
            missing.append(f"synthesis failed: {synth['error']}")
        elif synth.get("refuse") or not supported:
            refuse = True
            conclusion = "Cannot answer from the available evidence. " + " ".join(
                c["text"] for c in supported
            )
            missing.extend(f"unsupported claim: {r['text']} ({r['reason']})" for r in rejected)
            if not supported and not rejected:
                missing.append("no grounded claim was produced")
        else:
            conclusion = " ".join(c["text"] for c in supported)
            primary_override = []
            for c in supported:
                for cid in c["citations"]:
                    if cid not in primary_override:
                        primary_override.append(cid)
            missing.extend(f"unsupported claim: {r['text']} ({r['reason']})" for r in rejected)

    if refuse:
        conclusion = "Cannot answer from the available evidence. " + conclusion
        if not missing:
            missing.append("the available tools and documents do not cover this request")

    body = [
        "Conclusion: " + conclusion,
        "Data evidence: " + (" ".join(data_lines) if data_lines else "none."),
        "Documentation: " + (" | ".join(doc_lines) if doc_lines else "none."),
        "Limitations: " + ("; ".join(missing) if missing else "none stated."),
    ]
    return {
        "behavior": "refuse" if refuse else "answer",
        "answer": "\n".join(body),
        "conclusion": conclusion,
        "citations": [d["chunk_id"] for d in docs],
        "primary_citations": primary_override if primary_override is not None else [d["chunk_id"] for d in top_docs],
        "numbers": numbers,
        "tool_errors": errors,
        "missing": missing,
        "evidence_report": evidence_report,
        "synthesis": synthesis_meta,
    }
