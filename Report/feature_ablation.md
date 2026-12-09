# Feature ablation: what information helps HindiPRAG?

Exploratory follow-up — December 9, 2026. No new API calls or human-label collection.

## Question and fixed protocol

Does scenario and relationship wording help the learned ranker, or does a simpler representation of response wording and audience generalize better on the small human-labeled sample? We recorded configs/feature_ablation.json before fitting these variants, after earlier test inspection. This is a post-hoc diagnostic, not a confirmatory superiority test.

All variants use the same direct-human dataset, F069 disputed-context exclusion, original split assignments and hyperparameter grid. There are 27 training families (102 strict training pairs after exclusion), seven validation families, and 19 touched test families (18 complete plus partial F107). Test scoring uses 65 observed strict contexts and 11 eligible families for JRA/SC. Validation has only three SC-eligible families. Each variant fits 2 B2, 4 M1 and 8 M2 grid entries: 42 fits total. Each model is selected by validation SC/JRA/strict accuracy, not test performance. All nine selected models are reported.

| Variant | Features retained | Built-in limitation |
| --- | --- | --- |
| Response only | Response character TF-IDF | Same candidate pair has the same score gap in every context; strict reversal is impossible |
| Response + audience | Response TF-IDF plus audience-token × response-token interactions | Ignores scenario/relationship wording; paraphrase loss is exactly zero |
| Full features | Existing context/response TF-IDF plus scenario, audience and relationship interactions | Original representation; reproduces the primary human run exactly |

The full variant’s standalone context TF-IDF block cancels in pairwise score differences. Its extra context-sensitive ranking information comes from scenario/relationship interactions, not that additive block. Both interaction variants use 8,192 hashing bins; their active features, hash collisions and block normalization differ. This ablation does not isolate information content from those representational effects.

## Results on the same human test subset

| Features | Model | JRA | SC | Strict-context agreement |
| --- | --- | --- | --- | --- |
| Response only | B2 | 0/11 (0.0%) | 0/11 (0.0%) | 35/65 (53.8%) |
| Response only | M1 | 0/11 (0.0%) | 0/11 (0.0%) | 35/65 (53.8%) |
| Response only | M2 | 0/11 (0.0%) | 0/11 (0.0%) | 35/65 (53.8%) |
| Response + audience | B2 | 7/11 (63.6%) | 7/11 (63.6%) | 49/65 (75.4%) |
| Response + audience | M1 | 7/11 (63.6%) | 7/11 (63.6%) | 47/65 (72.3%) |
| Response + audience | M2 | 7/11 (63.6%) | 7/11 (63.6%) | 47/65 (72.3%) |
| Full features | B2 | 1/11 (9.1%) | 0/11 (0.0%) | 37/65 (56.9%) |
| Full features | M1 | 1/11 (9.1%) | 0/11 (0.0%) | 37/65 (56.9%) |
| Full features | M2 | 1/11 (9.1%) | 0/11 (0.0%) | 37/65 (56.9%) |
| Fixed baseline | B1 | 7/11 (63.6%) | 7/11 (63.6%) | 35/65 (53.8%) |
| Fixed baseline | always_A | 0/11 (0.0%) | 0/11 (0.0%) | 38/65 (58.5%) |
| Fixed baseline | always_B | 0/11 (0.0%) | 0/11 (0.0%) | 27/65 (41.5%) |

Response-plus-audience improves the observed result over the full representation: all three models reach 7/11 SC, and B2 matches 49/65 strict choices. This equals B1’s SC count while improving on B1’s 35/65 strict-context agreement. It is the highest strict-context count among these reported learned variants; it was not adopted as a new test-selected primary system.

For each objective, the exploratory audience-minus-full SC contrast is +7/11 (+63.6 percentage points), with a family-bootstrap 95% interval [36.4,90.9] percentage points and raw exact McNemar p=0.015625. These unadjusted contrasts are post-hoc and correlated across models, not three independent confirmations. Small selected populations, prior test inspection and multiple comparisons prevent a broad superiority claim.

Validation SC is 2/3 for both response-plus-audience and full features, for every selected objective. Their validation strict counts are 22/24 and 21/24 respectively. The tiny validation set provides little resolution; the test gap may reflect sample-specific generalization and representation effects. This is consistent with the richer interaction design being poorly supported here, but it does not prove that scenario wording is generally harmful.

## What this says about the original negative result

1. Audience information matters for the reversal task. Response-only models necessarily score zero JRA/SC because their A/B ordering cannot change with the relationship. Their 35/65 strict matches do not demonstrate context sensitivity.

2. Paraphrase stability can be obtained by ignoring paraphrases. In the reduced variants, every invariance-matrix entry is zero; selected M1 and M2 weights are exactly identical. Their equality is a property of the representation, not evidence that the regularizer successfully learned invariance. Correctness must be checked alongside stability.

3. In the full representation the regularizer does change the learned weights. For M1, mean absolute original/paraphrase gap change on the 19 test families is 0.1396; M2 reduces it to 0.1274 (about 8.8%). Yet all 76 candidate-choice signs remain unchanged, and SC remains 0/11. Reducing a continuous instability measure did not correct the preference directions or produce a discrete SC gain.

4. The experiment strengthens the interpretation, not the original hypothesis. A simpler audience-interaction representation works better on this observed human subset, while there is still no evidence that M2 improves over M1. More representative labels and an untouched evaluation set are needed before generalizing.

## Diagnostics and selected settings

| Features | Total feature columns | Nonzero invariance entries | M1/M2 weights identical |
| --- | --- | --- | --- |
| Response only | 4571 | 0 | True |
| Response + audience | 12763 | 0 | True |
| Full features | 19096 | 13490 | False |

Total columns are not a direct measure of useful capacity: the full variant includes context-only coordinates that cancel in pairwise learning. Loss component normalization, L2 settings, optimizer and training examples are held fixed. Interaction normalization changes when scenario and relationship features are removed.

| Features | Model | rho | Reversal weight | Invariance weight |
| --- | --- | --- | --- | --- |
| Response only | B2 | 0.001 | 0.0 | 0.0 |
| Response only | M1 | 0.001 | 0.1 | 0.0 |
| Response only | M2 | 0.001 | 0.1 | 0.1 |
| Response + audience | B2 | 0.001 | 0.0 | 0.0 |
| Response + audience | M1 | 0.001 | 0.1 | 0.0 |
| Response + audience | M2 | 0.001 | 0.1 | 0.1 |
| Full features | B2 | 0.001 | 0.0 | 0.0 |
| Full features | M1 | 0.001 | 0.1 | 0.0 |
| Full features | M2 | 0.001 | 0.1 | 0.1 |

## Verification and reproduction

The full-feature control reproduced the earlier human primary result, feature serialization and model weights exactly. Regression tests check that reduced variants cannot access omitted context/relationship fields, audience sensitivity behaves as intended, reduced invariance matrices are zero, and all feature modes round-trip through saved artifacts. All 77 repository tests passed, along with structural and Python/JavaScript syntax checks.

Run from the repository root with the private export and original human-primary model artifacts available, using a fresh output directory:

python3 -m hindiprag.ablation --export HindiPRAG_completed_reviews_devarchith_209_contexts --output runs/feature-ablation-new

The comparison requires runs/human-followup-2026-12-08/human_primary as its reproduction control; rerun the human follow-up there first if it is unavailable. The source/configuration hashes, trained artifacts, validation trials and per-context predictions stay in ignored runs/feature-ablation-2026-12-09/. Published results/feature_ablation/summary.json contains aggregates only. No raw private annotations are published.

The original AI-supervised and human-follow-up reports remain intact as historical evidence. The current course report includes this separately labeled ablation.
