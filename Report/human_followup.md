# HindiPRAG: late human-label experiments

December 8, 2026. Completed experiments; no new API requests.

## Data and experimental boundaries

The 209-context export supersedes the 110-context export of the same later batch. It supplies 209 direct A/B judgments, 209 three-way choices and 627 candidate ratings from reviewer account devarchith, covering F055–F106 completely plus one context of F107. This direct-comparison experiment uses only those records. The broader annotation history also contains Varun's pilot (F001–F024; 96 contexts) and a distinct first-pass preference CSV (F025–F054; 120 contexts). Across all three batches, 106 families have four reviewed contexts and F107 has one, totaling 425 contexts. The earlier CSV has 24 contradictory rationale rows and no matching direct A/B labels; neither it nor Varun's acceptable sets are silently converted into additional binary training votes. The paid annotator's actual identity and independence are not established by the export account name.

The direct A/B judgments are the outcome for these experiments. Three-way acceptable sets are not converted into additional binary votes. Varun’s top-set pilot is excluded from new binary training because it lacks equivalent direct A/B questions. The private raw files are unchanged and Git-ignored. All train/validation/test assignments and the hyperparameter grid are preserved.

The new export provides 27 complete training families (108 contexts), seven complete validation families (28 contexts), and 18 complete test families plus one partially labeled family (73 contexts). Missing contexts remain unknown, not imputed. All observed strict test judgments are evaluated: 65 strict contexts across 19 touched families. Eight observed test judgments are none; the three unobserved F107 contexts contribute to no denominator. JRA and SC each have 11 eligible, fully labeled test families.

F069 familiar/scenario lists A/C in the three-way question but chooses B directly. Because the meanings of these responses are unresolved, the primary human-training run excludes that context. The sensitivity run retains the recorded direct B choice. Both preserve all other votes. The disagreement is in training, so test outcomes and eligibility do not change.

The saved AI-trained models were loaded without changing their features, weights or selected settings. New human-only models use exactly the original shared features and grid, fitted on the 27 human training families and selected by SC/JRA/strict agreement on seven validation families. Test scores had already been inspected during the preceding audit, so this is an exploratory follow-up, not a pristine confirmatory test. No settings were adjusted after these results.

## Same human test subset: main comparison

| Training/source | Model | JRA | SC | Strict context agreement |
| --- | --- | --- | --- | --- |
| Saved AI targets | B2 | 4/11 (36.4%) | 4/11 (36.4%) | 43/65 (66.2%) |
| Saved AI targets | M1 | 5/11 (45.5%) | 5/11 (45.5%) | 44/65 (67.7%) |
| Saved AI targets | M2 | 5/11 (45.5%) | 5/11 (45.5%) | 43/65 (66.2%) |
| Human direct, disputed context excluded | B2 | 1/11 (9.1%) | 0/11 (0.0%) | 37/65 (56.9%) |
| Human direct, disputed context excluded | M1 | 1/11 (9.1%) | 0/11 (0.0%) | 37/65 (56.9%) |
| Human direct, disputed context excluded | M2 | 1/11 (9.1%) | 0/11 (0.0%) | 37/65 (56.9%) |
| Fixed baseline | B1 | 7/11 (63.6%) | 7/11 (63.6%) | 35/65 (53.8%) |
| Fixed baseline | always_A | 0/11 (0.0%) | 0/11 (0.0%) | 38/65 (58.5%) |
| Fixed baseline | always_B | 0/11 (0.0%) | 0/11 (0.0%) | 27/65 (41.5%) |

The saved AI-trained M1/M2 models achieve 5/11 human SC, below the lexical baseline’s 7/11. Human-only training yields 0/11 SC for B2/M1/M2 in the primary analysis. M1 and M2 each match 37/65 strict test contexts, below the constant-A control’s 38/65. They match 29/33 familiar strict contexts but only 8/32 respectful ones. The result is weak generalization, particularly to respectful contexts; it is not evidence that human supervision is intrinsically worse. The AI and human training sets differ substantially in size and coverage.

## Sensitivity and uncertainty

Retaining the disputed direct vote gives B2 1/11 SC, M1 0/11, and M2 1/11. M2’s strict agreement increases from 37/65 to 38/65; M1 stays at 37/65. This one-context result is sensitive to the unresolved annotation and does not establish an invariance benefit.

| Comparison | SC difference M2 minus M1 | Family bootstrap 95% interval | Exact McNemar p |
| --- | --- | --- | --- |
| Saved models on human test | 0.0% | [0.0%, 0.0%] | 1.000 |
| Human primary | 0.0% | [0.0%, 0.0%] | 1.000 |
| Human sensitivity | 9.1% | [0.0%, 27.3%] | 1.000 |

Bootstrap samples resample eligible families 10,000 times with seed 731. Degenerate empirical intervals at zero reflect the observed outcomes; they do not prove zero population error or equivalence. The same 11 families define JRA and SC here, unlike the earlier AI-defined populations. Scores against AI and human labels must not be subtracted as a controlled performance drop because both targets and eligible subsets change.

## Conclusions and remaining limitations

The project now includes a late human-grounded test of saved models and a matched human-only training experiment. Neither primary comparison finds a gain from invariance regularization. A single annotation-sensitive success in the sensitivity analysis does not change that conclusion. The lexical rule remains the strongest SC baseline in these observed families.

This is still a single-reviewer subset, not an adjudicated or double-reviewed benchmark. No inter-rater agreement is estimable here: Varun and the new reviewer cover different families. The labels may be non-representative, seven validation families provide only three SC-eligible selection cases, and the test subset was inspected before the new training run. Independent human generated-response evaluation and sentiment labels remain unavailable. The existing AI-only generation scores are not relabeled as human results.

## Reproduce

Run from the repository root with the private export present and a fresh output directory:

python3 -m hindiprag.human_followup --export HindiPRAG_completed_reviews_devarchith_209_contexts --output runs/human-followup-new

Private outputs include source hashes, recorded protocol, all model artifacts, validation trials and per-context predictions. Public aggregates are in results/human_followup/summary.json. No private reviewer exports or individual raw votes are copied into that directory.
