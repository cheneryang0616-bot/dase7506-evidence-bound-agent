# Maintenance question annotation

The 30 questions in `data/questions/maintenance_public.jsonl` are English adaptations of real public questions. Each record gives its post link, author, changes and CC BY-SA 4.0 license. The question adaptations use [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Use `intent_group` to keep related questions together when assigning evaluation splits. The project's 14 regression prompts are in `v4_pilot.jsonl`.

Make separate files for two human reviewers. Give each reviewer only their packet, this protocol and the frozen v4 evidence pack. Reviewers assess the supplied evidence without looking up the forum answers or reading model output. Use anonymized reviewer IDs.

```sh
python3 scripts/annotate_maintenance.py packet --annotator reviewer-a --out /tmp/reviewer-a.json
python3 scripts/annotate_maintenance.py packet --annotator reviewer-b --out /tmp/reviewer-b.json
```

For each question, assign `answerability` as `answerable`, `partially_answerable`, `insufficient_evidence` or `needs_clarification`. Write separately checkable claims in `claims`. Use `scope_note` to explain equipment limits, missing evidence or the information needed from the requester. A qualified negative can be `answerable` when evidence supports the qualification. Use `evidence_groups` as a list of alternative sufficient sets of card IDs. Include any stage-bound measurement in `expected_structured`, with a `fields` object and `absolute_tolerance` when needed. The v4 pilot illustrates field names and units.

```sh
python3 scripts/annotate_maintenance.py agree /tmp/reviewer-a.json /tmp/reviewer-b.json
python3 scripts/annotate_maintenance.py packet --annotator consensus --out /tmp/adjudicated.json
# Complete consensus labels and give an adjudication_note on each disagreement.
python3 scripts/annotate_maintenance.py freeze /tmp/reviewer-a.json /tmp/reviewer-b.json \
    /tmp/adjudicated.json --out /tmp/maintenance-gold.json
```

The 30 questions are available for independent human review. Report reference validity and disagreements before using adjudicated labels as evaluation evidence.

## Exploratory single review

The project author can complete one packet against the frozen evidence and freeze it as `single_reviewed`. The maintenance evaluator records the annotation status and reviewer count. Report these scores as exploratory and describe the author's role in question selection and labeling. Agreement statistics require two independently completed packets.

```sh
python3 scripts/annotate_maintenance.py packet --annotator author --out /tmp/author.json
# Complete the labels in /tmp/author.json.
python3 scripts/annotate_maintenance.py freeze-single /tmp/author.json --out /tmp/maintenance-single.json
```

## Evaluate a strategy

After adjudication, run a strategy and create an automatic evidence-check report. Use the recorded conclusions and claims for manual review of scope, correctness and follow-up questions.

```sh
python3 -m src.run --strategy rule --split maintenance_public --out /tmp/maintenance-rule.json
python3 -m src.score --split maintenance_public --run /tmp/maintenance-rule.json \
    --maintenance-gold /tmp/maintenance-gold.json --out /tmp/maintenance-review.json
```

Use `--maintenance-labels /tmp/maintenance-single.json` for the exploratory single-review file.

## AI-simulated labels for a pipeline smoke test

[`maintenance-ai-simulated.json`](maintenance-ai-simulated.json) freezes the supplied AI-simulated labels for all 30 questions using the v4 evidence snapshot. The scoring report records `annotation_status: ai_simulated`, `reviewer_count: 0`, and `evaluation_purpose: pipeline_smoke_test`. Report the automatic checks as comparisons against the simulated labels. Claim quality requires separate assessment.

```sh
# Optional when the original AI-filled packet is available.
python3 scripts/annotate_maintenance.py freeze-ai /path/to/annotation.json --out /tmp/maintenance-ai-simulated.json

# Run the rule baseline offline and score against the supplied frozen labels.
python3 -m src.run --strategy rule --split maintenance_public --out /tmp/maintenance-ai-rule.json
python3 -m src.score --split maintenance_public --run /tmp/maintenance-ai-rule.json \
    --maintenance-labels data/annotations/maintenance-ai-simulated.json \
    --out /tmp/maintenance-ai-rule.score.json
```

Use `freeze-ai` with a packet declaring `annotation_provenance.method` as `ai_simulated`. The human review commands reject packets with this declaration.
