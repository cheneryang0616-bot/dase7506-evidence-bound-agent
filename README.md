# Evidence-Bound Tool Use for Wear-Degradation Data

**DASE7506 final project (individual).** Status: **scaffold** (2026-11-30). Tools, the evidence-card corpus and six pilot questions run offline; the three routing strategies, the 30-question test set and the cached plans are being added. No result is claimed yet.

Repository: `https://github.com/cheneryang0616-bot/dase7506-evidence-bound-agent` (to be made public before submission).

## Research question

When a question needs both a data reading and a document basis, LLM agents often fail not by missing a document but by **crossing an evidence boundary**: treating a distribution statistic as a pointwise measurement, an incremental count as a cumulative quantity, or an instrument-limit stop as a physical failure. Can a plan-then-verify agent reduce these violations compared with rule routing and direct tool selection, and at what cost?

The agent is deliberately narrow: an LLM proposes a **tool plan**; a deterministic template writes the answer from tool results. This separates routing quality from answer-generation quality and keeps the main results reproducible.

## What is in the repository

| Path | Content |
|---|---|
| `data/derived/stage_metrics.csv` | Five inspection stages × depth metrics, transcribed from the dissertation's `A_report.md` |
| `data/derived/stage_time.csv` | Stage → test hour (20, 80, 190, 250, 326 h) |
| `data/corpus/cards.jsonl` | 23 evidence cards from 5 documents, each with `doc`, `section`, `page`, `scope`, `source_url` |
| `data/questions/pilot.jsonl` | 6 pilot questions with required evidence, allowed tools, expected answer/refusal and source ids |
| `src/tools/depth.py` | `query_depth(stage, metric)`; rejects unsupported stages/metrics |
| `src/tools/docs.py` | `search_docs(query, k)`; pure-Python BM25 over the cards |
| `src/llm/client.py` | OpenAI-compatible client with a replay cache; no key is stored in the repo |
| `scripts/smoke_test.py` | Offline checks for both tools and all six pilot questions' evidence needs |

## Data provenance and scope

- The five-stage table comes from a previous run on the XJTU **Lifecycle wear degradation multimodal dataset of a ball-ring unit** (Wang et al., 2025, DOI [10.13140/RG.2.2.25027.05924](https://doi.org/10.13140/RG.2.2.25027.05924)). The raw `.npy` files are not redistributed: they are large and the release states no redistribution licence.
- A test at 326 h stopped because vibration exceeded the sensor range; it is **not** a defined physical failure. The project therefore does **not** predict remaining useful life.
- Cross-stage topography is not axially aligned. Only distribution-level statistics are comparable; pointwise subtraction is invalid.
- The NSK guide cards are short paraphrases for research use, with page references and a link to the original. They are not a substitute for the guide.

## Quick start (offline)

Requires Python 3.9+; no third-party packages.

```bash
python3 -m venv .venv && source .venv/bin/activate
python scripts/smoke_test.py
```

Expected: all checks `PASS`, including `depth p99 values`, `depth difference`, and the six document-retrieval targets.

## LLM mode (development only)

The reported results will use a **replay cache** so that a reproduction agent needs neither a key nor a network.

Two interchangeable providers are configured:

| Config | Endpoint | Model | Key env |
|---|---|---|---|
| `configs/model.deepseek.json` (preferred) | `https://api.deepseek.com` | `deepseek-chat` | `DEEPSEEK_API_KEY` |
| `configs/model.json` (fallback relay) | `https://rawchat.cn/v1` | `gpt-6.2-sol` | `RAWCHAT_API_KEY` |

```bash
printf 'DEEPSEEK_API_KEY=sk-...\n' > .env   # .env is gitignored; never commit it
MODEL_CONFIG=configs/model.deepseek.json \
  python scripts/check_llm.py "Return exactly: {\"ok\":true}"
```

Live calls write a cache entry keyed by the SHA-256 of the provider, endpoint and full request; `chat(..., live=False)` replays it. The relay config sets a browser user agent because that endpoint rejects the default Python agent.

## Roadmap before 2026-12-10

1. Rule, direct-LLM and plan-then-verify strategies over the same tools and questions.
2. Ten development questions and thirty frozen test questions (8 document / 6 data / 10 mixed / 6 unanswerable).
3. R1–R6 verifier for evidence coverage, argument validity, unit compatibility, document scope, failure semantics and coverage gaps.
4. Cached plans, `scripts/reproduce.sh`, and the main table (evidence-complete rate, boundary-violation rate, refusal correctness, cost).
5. IEEE two-column report, 8 pages, with this repository linked in the abstract.

## Licence and disclosure

Code: MIT. Derived table, evidence cards and question labels: CC BY 4.0 for the parts created here; quoted material remains with its original source. The project reuses the author's dissertation data pipeline; the course report will disclose this and any substantive AI assistance.
