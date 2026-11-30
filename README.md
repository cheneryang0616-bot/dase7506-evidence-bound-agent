# Evidence-Bound Tool Use for Wear-Degradation Data

**DASE7506 final project (individual).** Status: v3 held-out benchmark, five strategies, ablations and the IEEE report are complete. The repository runs offline with no API key and no third-party packages. The 30-question v1 benchmark is archived at tag `v0.1-course`.

**Report:** [`DASE7506_3036837382_LI Zhihao.pdf`](DASE7506_3036837382_LI%20Zhihao.pdf) (6 pages; 5 pages main text, appendix and references excluded from the main-text limit). Source: [`report/main.tex`](report/main.tex).

Repository: **https://github.com/cheneryang0616-bot/dase7506-evidence-bound-agent**

## Research question

When a question needs both a data reading and a document basis, LLM agents often fail not by missing a document but by **crossing an evidence boundary**: treating a distribution statistic as a pointwise measurement, an incremental count as a cumulative quantity, or an instrument-limit stop as a physical failure. Can a plan-then-verify agent reduce these violations compared with rule routing and direct tool selection, and at what cost?

The agent is deliberately narrow: an LLM proposes a **tool plan**; a deterministic template writes the answer from tool results. This separates routing quality from answer-generation quality and keeps the main results reproducible.

## Adversarial stress set (30 questions)

The stress set isolates the evidence-boundary traps: pointwise subtraction, treating 326 h as failure, converting a percentage to particles/ml, inventing a sampling rate, querying a missing stage, and applying a general guide threshold.

| Strategy | Evidence-complete | Violations | Unsafe answer | Over-refusal |
|---|---|---|---|---|
| A rule | 14/30 (46.7%) | 9 | 3 | 0 |
| B direct LLM | 9/30 (30.0%) | 17 | 11 | 0 |
| C plan+verify | 13/30 (43.3%) | 10 | 3 | 0 |
| D C retrieval + grounded synthesis | 14/30 (46.7%) | **0** | **0** | 6 |

D is the only condition with zero unsafe answers. Paired safety (violation-free): A vs D p = 0.0039, B vs D p < 0.0001, C vs D p = 0.0020. The price is six over-refusals: D refuses some answerable "no" questions because its citation check cannot ground a negative claim. This is the central safety–coverage trade-off reported in the paper.

## Results (v3 held-out: 73 questions)

This is the held-out evaluation: no prompt, verifier or label was changed after the split was written.

| Strategy | Evidence-complete | 95% CI | Routing | Violations | Refusal correct | Mean calls |
|---|---|---|---|---|---|---|
| A rule | **52/73 (71.2%)** | [0.60, 0.80] | 48/73 | 16 | 5/11 | 1.1 |
| B direct LLM | 51/73 (69.9%) | [0.59, 0.79] | 46/73 | 18 | 0/11 | 1.2 |
| C plan+verify | 51/73 (69.9%) | [0.59, 0.79] | 49/73 | 18 | 5/11 | 1.4 |
| C+ plan+verify+evidence check | 51/73 (69.9%) | [0.59, 0.79] | 49/73 | 18 | 5/11 | 1.4 |
| D C retrieval + grounded synthesis | 51/73 (69.9%) | [0.59, 0.79] | 49/73 | **5** | 5/11 | 1.4 |

**Completeness does not improve over the rule baseline on the harder held-out set** (all paired McNemar p = 1.00). The v2 gain did not replicate. **Safety does improve:** D cuts evidence violations from 16 (A), 18 (B), 18 (C) to **5**, with paired violation-free comparisons p = 0.0010, 0.0002 and 0.0002 respectively. D achieves this without losing completeness: every synthesised claim must carry a retrieved citation or a data line whose numbers pass a deterministic check.

The failure pattern is retrieval/composition, not routing: 29-vs-30 inspection wording, guide-scope questions where the stage number dominates the query, 95 h/245 h bracket questions that need two cards, and unit/volume questions where the second card is missing. Full tables are in `results/summary_v3.md`.

## Results (v2 validation: 47 questions)

The v2 split was used during development; it is reported as validation, not as the main result.

| Strategy | Evidence-complete | 95% CI | Routing | Violations | Refusal correct | Mean calls |
|---|---|---|---|---|---|---|
| A rule | 35/47 (74.5%) | [0.60, 0.85] | 40/47 | 7 | 6/10 | 1.4 |
| B direct LLM | 30/47 (63.8%) | [0.49, 0.76] | 35/47 | 11 | 0/10 | 1.5 |
| C plan+verify | **39/47 (83.0%)** | [0.70, 0.91] | 41/47 | 6 | 6/10 | 1.6 |
| C+ plan+verify+evidence check | 39/47 (83.0%) | [0.70, 0.91] | 41/47 | 6 | 6/10 | 1.6 |
| D C retrieval + grounded synthesis | 39/47 (83.0%) | [0.70, 0.91] | 41/47 | **3** | 6/10 | 1.6 |

Paired McNemar: A vs D p = 0.289 (2 vs 6 discordant); B vs D p = 0.012 (1 vs 10); C vs D p = 1.000 (1 vs 1). On v2, C and D tie at 39/47; D halves evidence violations (6 to **3**) because every synthesised claim must carry a retrieved citation or data line whose numbers are checked. D is **9 points above direct LLM selection** and **8.5 points above the rule baseline**. D is applied only when C's plan does not refuse and at least one document was retrieved; otherwise C's template/refusal is kept. The post-retrieval check (C+) added no evidence on this split: its coverage test accepted C's retrieved cards, so C and C+ are identical here. That is reported as a finding, not hidden.

The remaining failures are retrieval/composition failures: inspection-count wording (29 vs 30), a guide-scope question where the stage number dominates the query, and 95 h/245 h bracket questions that need the boundary card plus the release table. Full failure tables are in `results/summary_v2.md`.

Live generation used `deepseek-chat` at about 0.86 s/question (B) and 1.4 s/question (C/C+); offline replay is under 0.01 s.

## What is in the repository

| Path | Content |
|---|---|
| `data/derived/stage_metrics.csv` | Five inspection stages × depth metrics, transcribed from the dissertation's `A_report.md` |
| `data/derived/stage_time.csv` | Stage → test hour (20, 80, 190, 250, 326 h) |
| `data/corpus/cards.jsonl` | 24 evidence cards from 5 documents plus a project note, each with `doc`, `section`, `page`, `scope`, `source_url` |
| `data/questions/v2_dev.jsonl` | 13 development questions with labels |
| `data/questions/v2_test.jsonl` | 47 test questions (12 data / 11 document / 14 mixed / 10 unanswerable) |
| `data/questions/v3_dev.jsonl` | 17 development questions for the held-out benchmark |
| `data/questions/v3_test.jsonl` | 73 held-out questions (14 data / 17 document / 31 mixed / 11 unanswerable) |
| `data/questions/stress.jsonl` | 30 adversarial boundary questions (pointwise, 326 h failure, particles/ml, sampling rate, missing stage, NSK threshold) |
| `src/tools/depth.py` | `query_depth(stage, metric)`; rejects unsupported stages/metrics |
| `src/tools/docs.py` | `search_docs(query, k)`; pure-Python BM25 with light stemming |
| `src/agents/rule.py` | A: keyword router |
| `src/agents/direct.py` | B: one LLM call for a tool plan |
| `src/agents/plan_verify.py` | C: structured evidence needs + up to two candidate plans + verifier |
| `src/agents/evidence.py` | Post-retrieval coverage, targeted repair and per-need card selection |
| `src/agents/synthesis.py` | D: grounded synthesis + claim verification (citations and numbers) |
| `src/agents/plan_verify_synthesis.py` | D strategy: C's plan + grounded synthesis |
| `src/agents/verifier.py` | R1–R6 plan checks |
| `src/answer.py` | Executes a plan and builds an extractive, citation-bearing answer |
| `src/score.py` | Deterministic scoring: behaviour, value, required sources, keywords, routing, violations |
| `artifacts/llm_cache/` | Cached plans for every LLM call; this is what makes replay exact |
| `runs/` | Per-question logs for dev and test |
| `results/` | v1 and v2 summary tables, paired tests and failure lists |

## Quick start (offline)

Requires Python 3.9+; no third-party packages.

```bash
python3 -m venv .venv && source .venv/bin/activate
python scripts/smoke_test.py     # tool checks
bash scripts/reproduce.sh        # main table from cached plans
```

`scripts/reproduce_v3.sh` runs A, B, C, C+ and D on the held-out v3 split, re-scores them, rebuilds `results/summary_v3.md`, and ends with `OK: reproduced v3 counts match expected_results_v3.json`. `scripts/reproduce.sh` does the same for v2 validation. It needs no API key and no network. D reuses C's exact plans (`--plans`), so the comparison isolates answer composition. `scripts/reproduce_stress.sh` reproduces the 30-question safety table in the same way.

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

## Ablations

`results/ablations.md` reports retrieval depth, distractor cards, and the claim checker. Retrieval is non-monotone ($k=1$: 48/73; $k=3$ and $k=10$: 52/73; default $k=5$: 51/73). Ten synthetic distractor cards lower v3 to 49/73 and stress to 11/30. Removing the deterministic checker does not reduce safety on these sets (v3: 51/73, 4 violations; stress: 14/30, 0 violations), so the checker is an audit mechanism rather than the source of D's gain.

## Next

1. Optional: recover the full 29-stage topography series for a richer data channel; the current five stages are a documented limitation.
2. Optional: complete the `deepseek-reasoner` comparison; the run was started but not completed, and the report lists this as a limitation.

## Licence and disclosure

Code: MIT. Derived table, evidence cards and question labels: CC BY 4.0 for the parts created here; quoted material remains with its original source. The project reuses the author's dissertation data pipeline; the course report will disclose this and any substantive AI assistance.
