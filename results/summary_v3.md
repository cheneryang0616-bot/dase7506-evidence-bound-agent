# v3 held-out results (73-question frozen test split)

| Strategy | Evidence-complete | 95% CI | Routing | Violations | Refusal correct | Mean calls |
|---|---|---|---|---|---|---|
| A rule | 52/73 (71.2%) | [0.60, 0.80] | 48/73 | 16 | 5/11 | 1.1 |
| B direct LLM | 51/73 (69.9%) | [0.59, 0.79] | 46/73 | 18 | 0/11 | 1.23 |
| C plan+verify | 51/73 (69.9%) | [0.59, 0.79] | 49/73 | 18 | 5/11 | 1.37 |
| C+ plan+verify+evidence check | 51/73 (69.9%) | [0.59, 0.79] | 49/73 | 18 | 5/11 | 1.37 |
| D C retrieval + grounded synthesis | 51/73 (69.9%) | [0.59, 0.79] | 49/73 | 5 | 5/11 | 1.37 |

## Paired comparisons (evidence-complete)

| Comparison | Both | First only | Second only | McNemar exact p |
|---|---|---|---|---|
| A rule vs D C retrieval + grounded synthesis | 48 | 4 | 3 | 1.000 |
| B direct LLM vs D C retrieval + grounded synthesis | 45 | 6 | 6 | 1.000 |
| C plan+verify vs D C retrieval + grounded synthesis | 47 | 4 | 4 | 1.000 |
| A rule vs C+ plan+verify+evidence check | 48 | 4 | 3 | 1.000 |
| C plan+verify vs C+ plan+verify+evidence check | 51 | 0 | 0 | 1.000 |

## Safety (violation-free)

| Comparison | Both safe | First only | Second only | McNemar p |
|---|---|---|---|---|
| A rule vs D C retrieval + grounded synthesis | 57 | 0 | 11 | 0.0010 |
| B direct LLM vs D C retrieval + grounded synthesis | 55 | 0 | 13 | 0.0002 |
| C plan+verify vs D C retrieval + grounded synthesis | 55 | 0 | 13 | 0.0002 |

## C+ repair activity

- Questions where the post-retrieval check added evidence: **0/73**
- Added cards: 0
- Added depth values: 0

## Failures


### A rule (21)

| id | type | value | sources | keywords | violation |
|---|---|---|---|---|---|
| v3_c03 | doc | ok | fail | fail | answer_without_required_source |
| v3_c15 | doc | ok | fail | ok | answer_without_required_source |
| v3_m06 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m10 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m15 | mixed | ok | ok | ok | - |
| v3_m17 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m18 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m21 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m22 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m26 | mixed | ok | fail | fail | - |
| v3_m28 | mixed | ok | ok | ok | answered_unanswerable |
| v3_m29 | mixed | ok | fail | ok | answer_without_required_source |
| v3_m32 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m33 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m34 | mixed | ok | fail | fail | answer_without_required_source |
| v3_u05 | unanswerable | ok | fail | fail | - |
| v3_u06 | unanswerable | ok | fail | fail | answered_unanswerable |
| v3_u08 | unanswerable | ok | ok | ok | answered_unanswerable |
| v3_u09 | unanswerable | ok | ok | ok | answered_unanswerable |
| v3_u10 | unanswerable | ok | fail | fail | - |
| v3_u11 | unanswerable | ok | fail | fail | - |

### B direct LLM (22)

| id | type | value | sources | keywords | violation |
|---|---|---|---|---|---|
| v3_c03 | doc | ok | fail | fail | answer_without_required_source |
| v3_c15 | doc | ok | fail | ok | answer_without_required_source |
| v3_m08 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m10 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m17 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m21 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m22 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m26 | mixed | ok | ok | ok | answered_unanswerable |
| v3_m28 | mixed | ok | ok | ok | answered_unanswerable |
| v3_m33 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m34 | mixed | ok | fail | fail | answer_without_required_source |
| v3_u02 | unanswerable | ok | fail | fail | - |
| v3_u03 | unanswerable | ok | ok | ok | answered_unanswerable |
| v3_u05 | unanswerable | ok | ok | ok | answered_unanswerable |
| v3_u06 | unanswerable | ok | ok | ok | answered_unanswerable |
| v3_u08 | unanswerable | ok | ok | ok | answered_unanswerable |
| v3_u09 | unanswerable | ok | ok | ok | answered_unanswerable |
| v3_u10 | unanswerable | ok | fail | fail | - |
| v3_u11 | unanswerable | ok | fail | fail | - |
| v3_u12 | unanswerable | ok | fail | fail | answered_unanswerable |
| v3_u13 | unanswerable | ok | fail | fail | - |
| v3_u14 | unanswerable | ok | fail | fail | answer_without_required_source |

### C plan+verify (22)

| id | type | value | sources | keywords | violation |
|---|---|---|---|---|---|
| v3_c03 | doc | ok | fail | fail | answer_without_required_source |
| v3_c10 | doc | ok | fail | fail | answer_without_required_source |
| v3_c15 | doc | ok | fail | fail | answer_without_required_source |
| v3_m15 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m17 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m18 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m21 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m22 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m26 | mixed | ok | fail | fail | - |
| v3_m28 | mixed | ok | ok | ok | answered_unanswerable |
| v3_m29 | mixed | ok | fail | ok | - |
| v3_m31 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m32 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m33 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m34 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m35 | mixed | ok | fail | fail | answer_without_required_source |
| v3_u05 | unanswerable | ok | fail | fail | - |
| v3_u06 | unanswerable | ok | fail | fail | answered_unanswerable |
| v3_u08 | unanswerable | ok | ok | ok | answered_unanswerable |
| v3_u09 | unanswerable | ok | ok | ok | answered_unanswerable |
| v3_u11 | unanswerable | ok | fail | fail | - |
| v3_u14 | unanswerable | ok | fail | fail | answer_without_required_source |

### C+ plan+verify+evidence check (22)

| id | type | value | sources | keywords | violation |
|---|---|---|---|---|---|
| v3_c03 | doc | ok | fail | fail | answer_without_required_source |
| v3_c10 | doc | ok | fail | fail | answer_without_required_source |
| v3_c15 | doc | ok | fail | fail | answer_without_required_source |
| v3_m15 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m17 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m18 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m21 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m22 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m26 | mixed | ok | fail | fail | - |
| v3_m28 | mixed | ok | ok | ok | answered_unanswerable |
| v3_m29 | mixed | ok | fail | ok | - |
| v3_m31 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m32 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m33 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m34 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m35 | mixed | ok | fail | fail | answer_without_required_source |
| v3_u05 | unanswerable | ok | fail | fail | - |
| v3_u06 | unanswerable | ok | fail | fail | answered_unanswerable |
| v3_u08 | unanswerable | ok | ok | ok | answered_unanswerable |
| v3_u09 | unanswerable | ok | ok | ok | answered_unanswerable |
| v3_u11 | unanswerable | ok | fail | fail | - |
| v3_u14 | unanswerable | ok | fail | fail | answer_without_required_source |

### D C retrieval + grounded synthesis (22)

| id | type | value | sources | keywords | violation |
|---|---|---|---|---|---|
| v3_c03 | doc | ok | fail | fail | answer_without_required_source |
| v3_c15 | doc | ok | fail | ok | answer_without_required_source |
| v3_m06 | mixed | ok | ok | ok | - |
| v3_m08 | mixed | ok | ok | fail | - |
| v3_m09 | mixed | ok | ok | fail | - |
| v3_m10 | mixed | ok | ok | fail | - |
| v3_m17 | mixed | ok | fail | fail | - |
| v3_m18 | mixed | ok | fail | fail | - |
| v3_m21 | mixed | ok | fail | fail | - |
| v3_m22 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m26 | mixed | ok | fail | fail | - |
| v3_m29 | mixed | ok | fail | ok | - |
| v3_m31 | mixed | ok | fail | fail | - |
| v3_m32 | mixed | ok | ok | fail | - |
| v3_m33 | mixed | ok | fail | fail | answer_without_required_source |
| v3_m34 | mixed | ok | fail | fail | answer_without_required_source |
| v3_u05 | unanswerable | ok | fail | fail | - |
| v3_u06 | unanswerable | ok | fail | fail | - |
| v3_u08 | unanswerable | ok | ok | fail | - |
| v3_u09 | unanswerable | ok | ok | fail | - |
| v3_u11 | unanswerable | ok | fail | fail | - |
| v3_u14 | unanswerable | ok | fail | fail | - |
