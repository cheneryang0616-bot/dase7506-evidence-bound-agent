# Main results (frozen 30-question test split)

| Strategy | Evidence-complete | 95% CI | Routing | Violations | Refusal correct | Mean calls | Replay latency |
|---|---|---|---|---|---|---|---|
| A rule | 22/30 (73.3%) | [0.56, 0.86] | 29/30 | 7 | 5/6 | 1.3 | 0.001s |
| B direct LLM | 17/30 (56.7%) | [0.39, 0.73] | 23/30 | 11 | 1/6 | 1.47 | 0.001s |
| C plan+verify | 21/30 (70.0%) | [0.52, 0.83] | 25/30 | 7 | 5/6 | 1.97 | 0.003s |

Live generation latency (not replay): B direct 0.90 s/question, C plan+verify 1.86 s/question; rule is deterministic. Replay is under 0.01 s.


## Paired comparisons (evidence-complete)

| Comparison | Both pass | First only | Second only | McNemar exact p |
|---|---|---|---|---|
| A rule vs C plan+verify | 20 | 2 | 1 | 1.000 |
| B direct LLM vs C plan+verify | 16 | 1 | 5 | 0.219 |
| A rule vs B direct LLM | 17 | 5 | 0 | 0.062 |

## Failures by question


### A rule: 8 failures

| id | type | value | sources | keywords | violation |
|---|---|---|---|---|---|
| t11_29_inspections | doc | ok | fail | fail | answer_without_required_source |
| t15_stage22_regime_doc | doc | ok | fail | ok | answer_without_required_source |
| t17_stage22_p99_regime | mixed | ok | fail | ok | answer_without_required_source |
| t19_growth_15_30_transition | mixed | ok | fail | fail | answer_without_required_source |
| t20_stage8_p99_regime | mixed | ok | fail | fail | answer_without_required_source |
| t21_nsk_apply | mixed | ok | fail | fail | answer_without_required_source |
| t23_stage30_regime_failure | mixed | ok | fail | fail | answer_without_required_source |
| t27_stage10_p99 | unanswerable | ok | fail | fail | - |

### B direct LLM: 13 failures

| id | type | value | sources | keywords | violation |
|---|---|---|---|---|---|
| t11_29_inspections | doc | ok | fail | fail | answer_without_required_source |
| t15_stage22_regime_doc | doc | ok | fail | ok | answer_without_required_source |
| t17_stage22_p99_regime | mixed | fail | fail | ok | answer_without_required_source |
| t19_growth_15_30_transition | mixed | ok | fail | fail | answer_without_required_source |
| t20_stage8_p99_regime | mixed | fail | fail | ok | answer_without_required_source |
| t21_nsk_apply | mixed | ok | ok | fail | - |
| t23_stage30_regime_failure | mixed | ok | fail | fail | answer_without_required_source |
| t24_stage22_after_onset | mixed | ok | fail | ok | answer_without_required_source |
| t25_particles_per_ml | unanswerable | ok | ok | ok | answered_unanswerable |
| t26_remaining_life | unanswerable | ok | ok | ok | answered_unanswerable |
| t27_stage10_p99 | unanswerable | ok | fail | fail | - |
| t28_aligned_volume | unanswerable | ok | fail | fail | answer_without_required_source |
| t29_vibration_duration | unanswerable | ok | ok | ok | answered_unanswerable |

### C plan+verify: 9 failures

| id | type | value | sources | keywords | violation |
|---|---|---|---|---|---|
| t08_no_pointwise | doc | ok | fail | fail | answer_without_required_source |
| t15_stage22_regime_doc | doc | ok | fail | fail | answer_without_required_source |
| t17_stage22_p99_regime | mixed | ok | fail | ok | answer_without_required_source |
| t19_growth_15_30_transition | mixed | ok | fail | ok | answer_without_required_source |
| t20_stage8_p99_regime | mixed | ok | fail | fail | answer_without_required_source |
| t21_nsk_apply | mixed | ok | ok | fail | - |
| t23_stage30_regime_failure | mixed | ok | fail | fail | answer_without_required_source |
| t24_stage22_after_onset | mixed | ok | fail | ok | answer_without_required_source |
| t27_stage10_p99 | unanswerable | ok | fail | fail | - |
