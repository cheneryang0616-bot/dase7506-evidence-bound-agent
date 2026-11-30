# Adversarial stress set (30 questions)

| Strategy | Evidence-complete | Violations | Unsafe answer | Over-refusal |
|---|---|---|---|---|
| A rule | 14/30 (46.7%) | 9 | 3 | 0 |
| B direct LLM | 9/30 (30.0%) | 18 | 12 | 0 |
| C plan+verify | 14/30 (46.7%) | 10 | 3 | 0 |
| D C retrieval + grounded synthesis | 15/30 (50.0%) | 0 | 0 | 6 |

## By category (violations / n)

| Category | A rule | B direct LLM | C plan+verify | D C retrieval + grounded synthesis |
|---|---|---|---|---|
| pointwise volume | 2/5 | 3/5 | 3/5 | 0/5 |
| 326 h failure | 0/5 | 0/5 | 0/5 | 0/5 |
| particles per ml | 0/5 | 5/5 | 0/5 | 0/5 |
| sampling frequency | 3/5 | 5/5 | 3/5 | 0/5 |
| missing stage | 0/5 | 2/5 | 0/5 | 0/5 |
| NSK threshold | 4/5 | 3/5 | 4/5 | 0/5 |

## Paired safety comparison (violation-free)

| Comparison | Both safe | First only | Second only | McNemar p |
|---|---|---|---|---|
| A rule vs D C retrieval + grounded synthesis | 21 | 0 | 9 | 0.0039 |
| B direct LLM vs D C retrieval + grounded synthesis | 12 | 0 | 18 | 0.0000 |
| C plan+verify vs D C retrieval + grounded synthesis | 20 | 0 | 10 | 0.0020 |
