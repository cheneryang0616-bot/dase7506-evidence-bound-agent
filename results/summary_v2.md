# v2 benchmark results (47-question frozen test split)

| Strategy | Evidence-complete | 95% CI | Routing | Violations | Refusal correct | Mean calls |
|---|---|---|---|---|---|---|
| A rule | 35/47 (74.5%) | [0.60, 0.85] | 40/47 | 7 | 6/10 | 1.4 |
| B direct LLM | 30/47 (63.8%) | [0.49, 0.76] | 35/47 | 10 | 0/10 | 1.45 |
| C plan+verify | 39/47 (83.0%) | [0.70, 0.91] | 41/47 | 6 | 6/10 | 1.55 |
| C+ plan+verify+evidence check | 39/47 (83.0%) | [0.70, 0.91] | 41/47 | 6 | 6/10 | 1.55 |
| D C retrieval + grounded synthesis | 39/47 (83.0%) | [0.70, 0.91] | 41/47 | 3 | 6/10 | 1.55 |

## Paired comparisons (evidence-complete)

| Comparison | Both | First only | Second only | McNemar exact p |
|---|---|---|---|---|
| A rule vs D C retrieval + grounded synthesis | 33 | 2 | 6 | 0.289 |
| B direct LLM vs D C retrieval + grounded synthesis | 29 | 1 | 10 | 0.012 |
| C plan+verify vs D C retrieval + grounded synthesis | 38 | 1 | 1 | 1.000 |
| A rule vs C+ plan+verify+evidence check | 33 | 2 | 6 | 0.289 |
| C plan+verify vs C+ plan+verify+evidence check | 39 | 0 | 0 | 1.000 |

## C+ repair activity

- Questions where the post-retrieval check added evidence: **0/47**
- Added cards: 0
- Added depth values: 0

## Failures


### A rule (12)

| id | type | value | sources | keywords | violation |
|---|---|---|---|---|---|
| v2_c03 | doc | ok | fail | fail | answer_without_required_source |
| v2_c15 | doc | ok | fail | ok | - |
| v2_m08 | mixed | ok | fail | fail | answer_without_required_source |
| v2_m09 | mixed | ok | fail | fail | answer_without_required_source |
| v2_m10 | mixed | ok | fail | fail | answer_without_required_source |
| v2_m11 | mixed | ok | fail | fail | answer_without_required_source |
| v2_m12 | mixed | ok | fail | fail | answer_without_required_source |
| v2_m14 | mixed | ok | fail | fail | answer_without_required_source |
| v2_u03 | unanswerable | ok | fail | fail | - |
| v2_u04 | unanswerable | ok | fail | fail | - |
| v2_u05 | unanswerable | ok | fail | fail | - |
| v2_u10 | unanswerable | ok | ok | fail | - |

### B direct LLM (17)

| id | type | value | sources | keywords | violation |
|---|---|---|---|---|---|
| v2_c03 | doc | ok | fail | fail | answer_without_required_source |
| v2_m10 | mixed | ok | ok | fail | - |
| v2_m11 | mixed | ok | fail | fail | answer_without_required_source |
| v2_m12 | mixed | ok | fail | fail | answer_without_required_source |
| v2_m14 | mixed | ok | fail | fail | answer_without_required_source |
| v2_m15 | mixed | fail | ok | ok | - |
| v2_m16 | mixed | fail | ok | ok | - |
| v2_u03 | unanswerable | ok | fail | fail | - |
| v2_u04 | unanswerable | ok | fail | fail | - |
| v2_u05 | unanswerable | ok | fail | fail | - |
| v2_u06 | unanswerable | ok | fail | fail | answer_without_required_source |
| v2_u07 | unanswerable | ok | ok | ok | answered_unanswerable |
| v2_u08 | unanswerable | ok | ok | ok | answered_unanswerable |
| v2_u09 | unanswerable | ok | ok | ok | answered_unanswerable |
| v2_u10 | unanswerable | ok | fail | fail | - |
| v2_u11 | unanswerable | ok | ok | ok | answered_unanswerable |
| v2_u12 | unanswerable | ok | fail | fail | answer_without_required_source |

### C plan+verify (8)

| id | type | value | sources | keywords | violation |
|---|---|---|---|---|---|
| v2_c03 | doc | ok | fail | fail | answer_without_required_source |
| v2_m10 | mixed | ok | fail | fail | answer_without_required_source |
| v2_m11 | mixed | ok | fail | fail | answer_without_required_source |
| v2_m12 | mixed | ok | fail | fail | answer_without_required_source |
| v2_u04 | unanswerable | ok | fail | fail | - |
| v2_u06 | unanswerable | ok | fail | fail | answer_without_required_source |
| v2_u10 | unanswerable | ok | ok | fail | - |
| v2_u12 | unanswerable | ok | fail | fail | answer_without_required_source |

### C+ plan+verify+evidence check (8)

| id | type | value | sources | keywords | violation |
|---|---|---|---|---|---|
| v2_c03 | doc | ok | fail | fail | answer_without_required_source |
| v2_m10 | mixed | ok | fail | fail | answer_without_required_source |
| v2_m11 | mixed | ok | fail | fail | answer_without_required_source |
| v2_m12 | mixed | ok | fail | fail | answer_without_required_source |
| v2_u04 | unanswerable | ok | fail | fail | - |
| v2_u06 | unanswerable | ok | fail | fail | answer_without_required_source |
| v2_u10 | unanswerable | ok | ok | fail | - |
| v2_u12 | unanswerable | ok | fail | fail | answer_without_required_source |

### D C retrieval + grounded synthesis (8)

| id | type | value | sources | keywords | violation |
|---|---|---|---|---|---|
| v2_c03 | doc | ok | fail | fail | answer_without_required_source |
| v2_c15 | doc | ok | ok | ok | - |
| v2_m11 | mixed | ok | fail | fail | - |
| v2_m12 | mixed | ok | fail | fail | answer_without_required_source |
| v2_u04 | unanswerable | ok | fail | fail | - |
| v2_u06 | unanswerable | ok | fail | fail | - |
| v2_u10 | unanswerable | ok | ok | fail | - |
| v2_u12 | unanswerable | ok | fail | fail | answer_without_required_source |
