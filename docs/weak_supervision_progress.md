# Rule-based proof of concept — synthetic targets only

No human judgments were used. This run tests pipeline execution and learning of an imposed A/B register rule.

**Rule:** choose A for familiar contexts and B for respectful contexts; keep that choice on paraphrases. Candidate C is excluded.

**Split:** 120 training / 30 validation / 50 test families. Vocabulary is fitted on training only; hyperparameters are selected on validation only.

| Model | Joint reversal agreement | Selective consistency agreement | Context agreement |
| --- | --- | --- | --- |
| B1 | 35/50 (70.0%) | 35/50 (70.0%) | 140/200 (70.0%) |
| B2 | 40/50 (80.0%) | 38/50 (76.0%) | 178/200 (89.0%) |
| M1 | 40/50 (80.0%) | 38/50 (76.0%) | 178/200 (89.0%) |
| M2 | 40/50 (80.0%) | 38/50 (76.0%) | 179/200 (89.5%) |
| Labeling-rule oracle (by construction) | 100% | 100% | 100% |

B1 is the text-based lexical heuristic, distinct from the labeling-rule oracle.

M2 minus M1 on synthetic SC: +0.0%; paired family-bootstrap 95% interval: [0.0, 0.0]; exact McNemar p=1.

These numbers do not establish social appropriateness, naturalness, or human preference accuracy. The rule oracle is perfect because it defines the targets.

The complete metrics, per-context predictions, selected configurations, fitted features and weights are saved alongside this summary.

## Progress update — November 29, 2026

The ranking pipeline has now completed an actual rule-supervised run on the project dataset. This is separate from the synthetic unit-test fixtures and separate from a human-evaluated experiment. No human annotation fields were populated.

Suggested message to the team:

> I ran the first end-to-end proof of concept using synthetic A/B targets while human labels are pending. Using our 120/30/50 family split, B2/M1/M2 all reached 80% joint-reversal agreement and 76% selective-consistency agreement on the test families. M2 did not improve the primary metric over M1 in this run. Training, validation selection, saved-model loading, and held-out evaluation are working. These scores measure agreement with the imposed register rule, not human judgments of naturalness or appropriateness. We still need to settle the final candidate-pair protocol and collect human judgments if we want to evaluate that original claim.

## Ownership and next step

Under `work_split.md`, Devarchitch owns Stage 2 annotation coordination, independent judgments, adjudication records and the frozen dataset. Varun provides the second review where appropriate or coordinates another Hindi-proficient reviewer. Fahim owns modeling, evaluation and most report writing. Neither teammate's completed preference judgments are currently available.

This proof of concept does not change those assignments or settle the final three-candidate/pairwise policy. A/B was selected explicitly for this run before evaluation; C is excluded. If human evaluation is omitted entirely, revise the study's claims and report the lack of human validation.

## Reproduce and inspect

```bash
python3 -m hindiprag weak-poc --output runs/weak-poc-new
```

The completed run is `runs/weak-poc-2026-11-29-v2/`. The first directory without the `-v2` suffix is an incomplete integration attempt: training completed, but an evaluation-call wiring error stopped execution before test evaluation. That error was fixed before the completed run; no grid or feature settings were changed based on test results. Use only the completed `-v2` artifacts.

- Input snapshot and separate synthetic targets: `synthetic-input/` (explicitly not a frozen human release).
- Full grid: `configs/ranking.json`; 2 B2 + 4 M1 + 8 M2 configurations.
- Validation-only selection: `models/validation_trials.json` and `models/selection.json`.
- Saved weights/features/configuration and software/source hashes: `models/`.
- Test metrics, intervals and family-level exclusions: `evaluation/results.json`.
- Context-level score gaps and synthetic targets: `evaluation/predictions.csv`.

Selected parameters: all three use rho=0.001; M1 and M2 use reversal weight=0.1 and margin=1; M2 uses invariance weight=1. All three selected models achieved 26/30 validation-family SC agreement. Vocabulary/IDF fitting used only training data. Training and validation search took approximately 4.34 seconds on this execution host, excluding initial data loading and feature construction; this is not a general hardware benchmark.

The observed M2−M1 SC difference is zero because the models have identical binary SC outcomes on these 50 test families. The resulting [0, 0] bootstrap interval and p=1 do not prove general equivalence or absence of an effect on human preferences. M2's 0.5 percentage-point context-agreement difference is one additional correct context out of 200, not an improvement in the prespecified family-level outcome.

Run artifacts are local and ignored by Git. This summary can be shared without distributing raw model artifacts or implying that human grading has been completed.
