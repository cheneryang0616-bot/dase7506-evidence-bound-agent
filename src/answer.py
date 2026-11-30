"""Execute a plan and build an extractive, citation-bearing answer."""
from __future__ import annotations

from .agents import evidence
from .agents.synthesis import synthesize, verify_claims
from .tools import ToolError, bracket_inspections, lookup_inspection, query_depth, search_docs
from .tools.profiles import using_v4


def execute(plan: list[dict], docs_k: int | None = None) -> dict:
    data, docs, errors, inspections = [], [], [], []
    seen = set()
    for call in plan:
        try:
            if call["tool"] == "query_depth":
                data.append(query_depth(**call["args"]))
            elif using_v4() and call["tool"] == "lookup_inspection":
                inspections.append(lookup_inspection(**call["args"]))
            elif using_v4() and call["tool"] == "bracket_inspections":
                inspections.append(bracket_inspections(**call["args"]))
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
    return {"data": data, "docs": docs, "errors": errors, "inspections": inspections}


def _inspection_line(row: dict) -> str:
    if "before" in row:
        left, right = row["before"], row["after"]
        if left["stage"] == right["stage"]:
            return f"{row['hour']:g} h matches stage {left['stage']}. " + _inspection_line(left)
        return (f"{row['hour']:g} h is bracketed by stages {left['stage']} and {right['stage']} "
                f"({left['inspection_h']} h and {right['inspection_h']} h). "
                + " ".join(_inspection_line(item) for item in (left, right) if item["time_status"] == "inferred"))
    stage = row["stage"]
    if row["topography_status"] == "no_3d":
        return f"Stage {stage} monitoring window: {row['window_start_h']}–{row['window_end_h']} h. No released 3D inspection."
    line = f"Stage {stage} 3D inspection: {row['inspection_h']} h ({row['time_status']})."
    if row["time_status"] == "inferred":
        line += f" The release prints {row['inspection_readme_raw_h']} h; the monitoring window ends at {row['window_end_h']} h."
    if row["test_event"] == "instrument_limit":
        line += " The test ended at the instrument limit."
    return line


def _quote(text: str, limit: int = 420) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def build(question: str, plan_result: dict, docs_k: int | None = None, claim_check: bool = True) -> dict:
    executed = execute(plan_result.get("plan", []), docs_k=docs_k)
    data, docs, errors = executed["data"], executed["docs"], executed["errors"]
    inspections = executed["inspections"]
    needs = plan_result.get("evidence_needs") or []
    evidence_report = None
    if plan_result.get("evidence_check") and needs:
        docs, data, evidence_report = evidence.repair(needs, docs, data)
    missing = list(plan_result.get("missing", [])) + errors
    if evidence_report and evidence_report.get("gaps"):
        missing.extend(f"no evidence for: {g}" for g in evidence_report["gaps"])
    refuse = bool(plan_result.get("refuse")) or not (data or docs or inspections)
    if using_v4() and errors and not (data or inspections):
        refuse = True

    data_lines = []
    numbers = []
    for item in data:
        status = ", inferred time" if item.get("time_status") == "inferred" else ""
        data_lines.append(
            f"Stage {item['stage']} ({item['time_h']} h{status}): {item['label']} = {item['value']:g} {item['unit']}."
        )
        numbers.append(item["value"])
    if len(data) >= 2 and data[0]["metric"] == data[-1]["metric"]:
        diff = data[-1]["value"] - data[0]["value"]
        numbers.append(round(diff, 4))
        data_lines.append(
            f"Difference between stage {data[0]['stage']} and stage {data[-1]['stage']}: "
            f"{diff:+g} {data[0]['unit']}."
        )

    data_lines.extend(_inspection_line(item) for item in inspections)
    doc_lines = [
        f"[{d['chunk_id']}] {d['doc']} §{d['section']} p.{d['page']}: \"{_quote(d['text'])}\""
        + (f" (PDF page {d['pdf_page']}; {d['source_url']})" if d.get("pdf_page") else "")
        for d in docs[:8]
    ]

    top_docs = evidence.select_docs(needs, docs) if needs else docs[:2]
    if data_lines and top_docs:
        conclusion = " ".join(data_lines) + " Documentation: " + " ".join(
            f"{d['doc']} §{d['section']} p.{d['page']}: {_quote(d['text'], 220)}" for d in top_docs
        )
    elif data_lines:
        conclusion = " ".join(data_lines)
    elif top_docs:
        conclusion = " ".join(
            f"According to {d['doc']} §{d['section']} p.{d['page']}: {_quote(d['text'])}" for d in top_docs
        )
    else:
        conclusion = "Cannot answer from the available evidence."

    synthesis_meta = None
    primary_override = None
    if plan_result.get("synthesis") and not refuse and docs and not inspections:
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
    result = {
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
    if using_v4():
        structured = [*data, *inspections]
        ids = [item["source_id"] for item in structured]
        result["primary_citations"] = list(dict.fromkeys(result["primary_citations"] + ids))
        result["citations"] = list(dict.fromkeys(result["citations"] + ids))
        result["structured_evidence"] = structured
        result["document_locations"] = [
            {k: d[k] for k in ("chunk_id", "section", "page", "pdf_page", "source_url") if k in d}
            for d in docs
        ]
    return result
