# Human pilot progress — December 1, 2026

**Varun's first-pass pilot labels are usable for exploratory analysis. They are not a complete human-supervised release.** Source: commit `1136fbf`, `pilot/varun/preferences.csv` and `pilot/varun/candidate_ratings.csv`. Imported records pass source-text, candidate, answer-value, uniqueness and coverage checks.

## New evidence

- 24 pilot families, F001–F024; all belong to the original training partition.
- 96 preferences (two audiences × original/paraphrase) and 288 candidate ratings.
- One reviewer, `varun`; no second reviewer, adjudication or annotation timestamps in the CSVs.
- Six additional targeted qualitative reviews; F056's B response was flagged for implying the librarian personally owns the book. That correction remains proposed, not applied or adjudicated.

The draft's embedded preference placeholders remain null because the original reviewer records are stored separately. Their null values no longer mean that no human labels exist anywhere in the project.

## What the preferences say

| Preference type | Contexts |
| --- | ---: |
| One clear winner | 24 |
| Two candidates tied at the top | 12 |
| All three candidates tied | 60 |
| None / unclear | 0 |

Of the single-winner judgments, 22 favor B in respectful contexts and two favor C in familiar contexts. The selected top set matches between original and paraphrase in all 48 within-audience comparisons. This is within-reviewer consistency, not independent agreement or proof of paraphrase equivalence.

The records logically entail **72 strict winner-over-nonwinner comparisons**. We do not force an ordering within a tied set or between two candidates that both lost to the third candidate.

| Exploratory fixed pair | Strict first-pass reversal families | Also consistent on paraphrases |
| --- | --- | --- |
| A vs. B | F003 (1 family) | F003 |
| C vs. B | F001, F003 (2 families) | F001, F003 |

These are descriptive diagnostics, not a team-approved pair policy or independently validated evaluation denominator. For A/B, two contexts remain unordered because C alone wins. All-three ties cannot be relabeled as informal/formal reversals. The first pilot therefore provides very little evidence for the proposal's strict reversal task.

## Experiment completed

A separate **three-candidate B2 pilot experiment** uses leave-one-template-component-out cross-validation: 19 folds, all four contexts and all three candidates of a family held together. Components combine existing template groups and the declared conservative overlap links, including transitive links through other dataset families. Only the 24 annotated pilot families contribute training examples; no original validation or test family is used.

The feature vocabulary and IDF are fitted anew on each fold's training families. Hyperparameters are fixed in `configs/pilot.json` (rho=0.01); there is no tuning on held-out pilot predictions. The model uses the existing CPU pairwise logistic objective, learning only strict comparisons entailed by the three-candidate top sets. Full ties add no preference-training pairs; partial ties contribute each tied winner over the remaining candidate. Tied winners are not trained against each other.

Evaluation selects the highest-scored candidate and counts it correct if it belongs to the reviewer's preferred set. Exact model-score ties choose A, then B, then C by a fixed rule. This measures top-set membership, not whether the model reproduces the complete tie set.

| Model/reference | All 96 contexts | 36 informative contexts | 24 single-winner contexts |
| --- | ---: | ---: | ---: |
| B2, grouped out-of-fold | 90/96 (93.75%) | 30/36 (83.33%) | 22/24 (91.67%) |
| B1, lexical relationship/register rule | 94/96 (97.92%) | 34/36 (94.44%) | 22/24 (91.67%) |
| Always choose A | 70/96 (72.92%) | 10/36 (27.78%) | 0/24 (0%) |
| Always choose B | 90/96 (93.75%) | 30/36 (83.33%) | 22/24 (91.67%) |
| Always choose C | 68/96 (70.83%) | 8/36 (22.22%) | 2/24 (8.33%) |

“Informative” excludes the 60 contexts where every choice is accepted. Uniform random selection would have expected top-set membership of 79.17% overall and 44.44% on informative contexts; these are analytical references, not sampled model runs.

**Main takeaway:** B2 chose B in every held-out pilot context. Its apparent 93.75% overall accuracy is explained by the high prevalence of ties and the frequent acceptability of B. It does not improve over always choosing B and is worse descriptively than the lexical baseline on informative contexts. No statistical superiority claim is made. The six B2 errors are the original/paraphrase familiar contexts for F001, F003 and F012.

These results are not comparable directly with the November rule-supervised test scores: the label source, candidate set, data population, metric and evaluation procedure differ. They provide an initial human-grounded check, not final held-out test performance. M1/M2 are intentionally not run here because there are only one/two potential reversal families under the diagnostic pairs and the final mapping is unresolved.

## Reproduce and inspect

```bash
python3 scripts/annotations.py \
  --preferences pilot/varun/preferences.csv \
  --ratings pilot/varun/candidate_ratings.csv \
  --output /private/tmp/varun-pilot-import-new.json
python3 -m hindiprag pilot-human \
  --preferences pilot/varun/preferences.csv \
  --ratings pilot/varun/candidate_ratings.csv \
  --output runs/human-pilot-new
```

The completed local run is `runs/human-pilot-2026-12-01/cross_validation/`. `results.json` records source/config/code hashes, folds, training-pair counts, convergence, pair diagnostics and model metrics. `oof_predictions.csv` records all 96 out-of-fold predictions and candidate scores. `summary.md` is the compact result table. The parent directory contains validated annotation import and protocol coverage reports. Existing output paths are never overwritten.

The original draft, reviewer preference/rating CSVs and train/validation/test split files are unchanged. Pilot status metadata now correctly says `awaiting_second_review`. The structural validator was updated to accept attributed first-pass targeted reviews, check their source text, and require adjudicator/decision fields for claimed adjudication. It still does not infer human approval or frozen status.

## What remains for Fahim's final experiment

1. Obtain the second independent pilot review; discuss the large tie rate without forcing reviewers to prefer an informal candidate.
2. Document the intended final pairwise/three-candidate protocol. With this pilot, strict reversals may be rare; report that result honestly rather than assuming 50 eligible test families.
3. Complete the remaining annotations: **1,120 judgments** remain toward the current 1,216 minimum (480 training, 240 validation, 400 test). No validation/test labels are present.
4. Resolve required disagreements and semantic issues, then create a genuine frozen release. F056's proposed correction needs a versioned decision before inclusion in a final study.
5. Run the preplanned matched B2/M1/M2 experiment only when the agreed protocol has adequate labels; then conduct the secondary generation study and write the final findings.

Inter-rater agreement cannot be computed from one reviewer. The pilot is a convenience sample; 96 related contexts are not 96 independent families. These limitations should accompany any presentation of the numbers above.
