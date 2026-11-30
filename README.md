# Evidence-Bound Tool Use for Wear-Degradation Data

**DASE7506 final project (individual).** Status: implementation and frozen test run complete; the IEEE report is being written. The repository runs offline with no API key and no third-party packages.

Repository: **https://github.com/cheneryang0616-bot/dase7506-evidence-bound-agent**

## Research question

When a question needs both a data reading and a document basis, LLM agents often fail not by missing a document but by **crossing an evidence boundary**: treating a distribution statistic as a pointwise measurement, an incremental count as a cumulative quantity, or an instrument-limit stop as a physical failure. Can a plan-then-verify agent reduce these violations compared with rule routing and direct tool selection, and at what cost?

The agent is deliberately narrow: an LLM proposes a **tool plan**; a deterministic template writes the answer from tool results. This separates routing quality from answer-generation quality and keeps the main results reproducible.

## Results (30-question frozen test split)

| Strategy | Evidence-complete | 95% CI | Routing | Violations | Refusal correct | Mean calls |
|---|---|---|---|---|---|---|
| A rule | 22/30 (73.3%) | [0.56, 0.86] | 29/30 | 7 | 5/6 | 1.3 |
| B direct LLM | 17/30 (56.7%) | [0.39, 0.73] | 23/30 | 11 | 1/6 | 1.5 |
| C plan+verify | 21/30 (70.0%) | [0.52, 0.83] | 25/30 | 7 | 5/6 | 2.0 |

Paired McNemar: A vs C p = 1.00 (2 vs 1 discordant); B vs C p = 0.22 (1 vs 5). **Plan+verify clearly improves refusal behaviour over direct LLM selection (5/6 vs 1/6) but does not beat the rule baseline on evidence completeness.** The remaining failures concentrate on questions that need two documents (a regime boundary and the stage-to-hour table), i.e. the bottleneck is post-retrieval evidence composition, not tool routing. Full failure tables are in `results/summary.md`.

Live generation used `deepseek-chat` at about 0.90 s/question (B) and 1.86 s/question (C); offline replay is under 0.01 s. Latency is not part of the main claim.

## What is in the repository

| Path | Content |
|---|---|
| `data/derived/stage_metrics.csv` | Five inspection stages × depth metrics, transcribed from the dissertation's `A_report.md` |
| `data/derived/stage_time.csv` | Stage → test hour (20, 80, 190, 250, 326 h) |
| `data/corpus/cards.jsonl` | 24 evidence cards from 5 documents plus a project note, each with `doc`, `section`, `page`, `scope`, `source_url` |
| `data/questions/dev.jsonl` | 10 development questions with labels |
| `data/questions/test.jsonl` | 30 frozen test questions (7 data / 10 document / 7 mixed / 6 unanswerable) |
| `src/tools/depth.py` | `query_depth(stage, metric)`; rejects unsupported stages/metrics |
| `src/tools/docs.py` | `search_docs(query, k)`; pure-Python BM25 with light stemming |
| `src/agents/rule.py` | A: keyword router |
| `src/agents/direct.py` | B: one LLM call for a tool plan |
| `src/agents/plan_verify.py` | C: evidence needs + up to two candidate plans + deterministic verifier |
| `src/agents/verifier.py` | R1–R6 plan checks |
| `src/answer.py` | Executes a plan and builds an extractive, citation-bearing answer |
| `src/score.py` | Deterministic scoring: behaviour, value, required sources, keywords, routing, violations |
| `artifacts/llm_cache/` | Cached plans for every LLM call; this is what makes replay exact |
| `runs/` | Per-question logs for dev and test |
| `results/` | Summary tables, paired tests and failure lists |

## Quick start (offline)

Requires Python 3.9+; no third-party packages.

```bash
python3 -m venv .venv && source .venv/bin/activate
python scripts/smoke_test.py     # tool checks
bash scripts/reproduce.sh        # main table from cached plans
```

`scripts/reproduce.sh` runs A, B and C on the frozen test split, re-scores them, rebuilds `results/summary.md`, and ends with `OK: reproduced counts match expected_results.json`. It needs no API key and no network.

## LLM mode (development only)

The reported results use a **replay cache**, so the reproduction agent needs neither a key nor a network. Two interchangeable providers are configured:

| Config | Endpoint | Model | Key env |
|---|---|---|---|
| `configs/model.json` (default) | `https://api.deepseek.com` | `deepseek-chat` | `DEEPSEEK_API_KEY` |
| `configs/model.rawchat.json` (fallback relay) | `https://rawchat.cn/v1` | `gpt-6.2-sol` | `RAWCHAT_API_KEY` |

```bash
printf 'DEEPSEEK_API_KEY=sk-...\n' > .env   # .env is gitignored; never commit it
python scripts/check_llm.py "Return exactly: {\"ok\":true}"
```

Live calls write a cache entry keyed by the SHA-256 of the provider, endpoint and full request; `chat(..., live=False)` replays it.

## Data provenance and scope

- The five-stage table comes from a previous run on the XJTU **Lifecycle wear degradation multimodal dataset of a ball-ring unit** (Wang et al., 2025, DOI [10.13140/RG.2.2.25027.05924](https://doi.org/10.13140/RG.2.2.25027.05924)). Raw `.npy` files are not redistributed: they are large and the release states no redistribution licence.
- A test at 326 h stopped because vibration exceeded the sensor range; it is **not** a defined physical failure. The project therefore does **not** predict remaining useful life.
- Cross-stage topography is not axially aligned. Only distribution-level statistics are comparable; pointwise subtraction is invalid.
- The NSK guide cards are short paraphrases for research use, with page references and a link to the original. They are not a substitute for the guide.

## Next

1. IEEE two-column report (8 pages, main text) with this repository linked in the abstract.
2. One figure: evidence-complete by question type, plus a failure taxonomy.
3. Optional follow-up (not evaluated here): a post-retrieval evidence check that verifies each evidence need is actually covered by a retrieved card, rather than only checking the plan.

## Licence and disclosure

Code: MIT. Derived table, evidence cards and question labels: CC BY 4.0 for the parts created here; quoted material remains with its original source. The project reuses the author's dissertation data pipeline; the course report will disclose this and any substantive AI assistance.
