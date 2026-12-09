# HindiPRAG: Representation Mechanisms and Annotation Sensitivity

December 9, 2026. A separate retrospective follow-up using existing human labels only.

## Main findings

1. With shared hashing held fixed, per-type normalization improves SC in 3/3 splits: 12/24, 11/24, 8/24, compared with 6/24, 3/24, 4/24 under global normalization. With split hashing, the corresponding counts are 12/24, 11/24, 9/24 versus 5/24, 2/24, 3/24. This locates a concrete weakness in relative feature weighting rather than requiring removal of context information.

2. The earlier separate full model scores 15/24, 13/24, 14/24, while its unit-norm counterpart scores 12/24, 11/24, 9/24. The earlier model's interaction norm is larger, so absolute scaling relative to response TF-IDF and L2 also matters; independent normalization alone does not explain every gain.

3. Full M1 scores 6/24, 8/24, 6/24; full M2 scores 8/24, 10/24, 6/24. The report below shows whether these modest changes come from corrected choices, regressions, or score smoothing, and includes a matched-loss diagnostic. These resampled outcomes coexist with the unchanged original held-out negative result.

4. Audience B2 exceeds full B2 SC in 9/9 condition/split combinations, including the disputed-vote and complete-family checks. This tests robustness to existing annotation handling; it does not establish annotation reliability.

## Purpose and study status

This report asks four questions: Does normalization or hash allocation explain the weak full-feature result? Do the feature-block and M1/M2 findings persist across grouped splits? Does M2 improve continuous stability without improving choices? Do the disputed vote or incomplete family materially affect the findings?

All configurations were recorded before these follow-up fits in configs/mechanism.json. The data had already been inspected during earlier experiments, so this is a mechanistic and robustness analysis, not a preregistered confirmation. The original held-out results and earlier reports remain unchanged.

The primary pool has 53 families, 209 annotated contexts, 191 usable strict A/B votes, 28 JRA-eligible and 24 SC-eligible families. F069 familiar/scenario is excluded because its direct vote conflicts with its acceptable-response set. F107 has only one annotated context. The earlier Varun acceptability sets are not converted into direct preferences.

HindiPRAG compares the same A/B response pair across familiar and respectful audiences, each with an original scenario and a paraphrase. Strict agreement counts matches to strict human A/B votes. Joint reversal accuracy (JRA) requires both original-audience choices to be correct on human reversal-eligible families; selective consistency (SC) requires all four choices to be correct on four-context reversal-eligible families. These conditional metrics exclude families whose human labels do not establish the required reversal.

B2 is the pairwise logistic ranker; M1 adds reversal-margin supervision; M2 adds a Huber penalty on original/paraphrase score-gap differences. Response TF-IDF and hashed interaction features supply the representation. The score gap is the score of A minus the score of B.

## Common evaluation protocol

We use five outer folds and three inner folds at each of seeds 731, 732 and 733, preserving the earlier group assignments. Inner pooled SC, then JRA, then strict accuracy select hyperparameters; remaining ties use the first grid entry. Vocabulary and IDF are fitted only on the relevant training partition. Original grid values and optimizer settings are retained. Every reported setting is evaluated; no best outer seed or test-selected model is substituted for the primary experiment.

Families sharing templates or conservative links are indivisible; components are formed before intersecting with available labels. In this labeled pool all 53 families occupy distinct connected groups. Repeated splits reuse the same observations and do not increase the number of independent human labels. Conditional paired component-bootstrap intervals are descriptive and omit training/model-selection uncertainty. Multiple exploratory contrasts are not presented as confirmatory significance tests.

## 1. Normalization versus hash allocation

The new 2x2 controls preserve response TF-IDF, all audience/relationship/scenario interaction types, 8,192 interaction coordinates, and final unit interaction-vector norm. Context-only TF-IDF is omitted because it cancels in A/B differences.

- Shared hashing maps all three interaction types into the same 8,192 coordinates. Split hashing allocates 2,048 audience, 2,048 relationship and 4,096 scenario coordinates without cross-type collisions.
- Global normalization combines raw hashed types and normalizes once. Per-type normalization normalizes each type before combining, then normalizes the final interaction vector again. This changes relative weighting while preserving final norm.
- Comparing normalization within a hashing scheme holds its mapping and information fixed. Comparing hashing within a normalization scheme holds its normalization procedure fixed, but partitioning necessarily changes both collision structure and per-type bin allocation.
- Unlike the earlier separate-block full model, the new split/per-type control has final interaction norm one rather than square-root three. Its difference from that earlier model is therefore a useful scale check.

| Factorial B2 control | SC seed 731 | SC seed 732 | SC seed 733 | Strict 731 | Strict 732 | Strict 733 |
| --- | --- | --- | --- | --- | --- | --- |
| Shared hash / global norm B2 | 6/24 | 3/24 | 4/24 | 125/191 | 127/191 | 114/191 |
| Shared hash / per-type norm B2 | 12/24 | 11/24 | 8/24 | 130/191 | 136/191 | 123/191 |
| Split hash / global norm B2 | 5/24 | 2/24 | 3/24 | 123/191 | 118/191 | 116/191 |
| Split hash / per-type norm B2 | 12/24 | 11/24 | 9/24 | 138/191 | 136/191 | 124/191 |

The following paired SC differences hold one experimental factor fixed. Positive values favor the first condition named. Intervals are conditional 95% component-bootstrap intervals; they are not adjusted for multiple comparisons.

| Contrast | Seed | SC difference (percentage points) | Conditional interval |
| --- | --- | --- | --- |
| Per-type minus global, shared hash | 731 | +25.0 | [8.3, 41.7] |
| Per-type minus global, shared hash | 732 | +33.3 | [16.7, 54.2] |
| Per-type minus global, shared hash | 733 | +16.7 | [4.2, 33.3] |
| Per-type minus global, split hash | 731 | +29.2 | [12.5, 50.0] |
| Per-type minus global, split hash | 732 | +37.5 | [20.8, 58.3] |
| Per-type minus global, split hash | 733 | +25.0 | [8.3, 41.7] |
| Split minus shared hash, global norm | 731 | -4.2 | [-20.8, 12.5] |
| Split minus shared hash, global norm | 732 | -4.2 | [-16.7, 8.3] |
| Split minus shared hash, global norm | 733 | -4.2 | [-16.7, 8.3] |
| Split minus shared hash, per-type norm | 731 | +0.0 | [-12.5, 12.5] |
| Split minus shared hash, per-type norm | 732 | +0.0 | [-12.5, 12.5] |
| Split minus shared hash, per-type norm | 733 | +4.2 | [-8.3, 16.7] |

These comparisons describe interventions on the representation under the fixed inner-selection procedure. They do not imply a general causal claim about Hindi pragmatics or prove that any feature type is intrinsically harmful.

## 2. Repeated block and objective comparisons

| Representation / objective | SC 731 | SC 732 | SC 733 | Strict 731 | Strict 732 | Strict 733 |
| --- | --- | --- | --- | --- | --- | --- |
| Audience B2 | 15/24 | 14/24 | 16/24 | 138/191 | 138/191 | 136/191 |
| Original full B2 | 6/24 | 3/24 | 4/24 | 125/191 | 127/191 | 114/191 |
| Original full M1 | 6/24 | 8/24 | 6/24 | 128/191 | 135/191 | 125/191 |
| Original full M2 | 8/24 | 10/24 | 6/24 | 129/191 | 133/191 | 127/191 |
| Matched full M2 | 8/24 | 10/24 | 6/24 | 129/191 | 133/191 | 125/191 |
| Separate audience B2 | 14/24 | 13/24 | 16/24 | 132/191 | 140/191 | 141/191 |
| Separate audience + relationship B2 | 15/24 | 15/24 | 14/24 | 138/191 | 142/191 | 135/191 |
| Separate audience + scenario B2 | 12/24 | 11/24 | 14/24 | 133/191 | 133/191 | 136/191 |
| Separate full B2 | 15/24 | 13/24 | 14/24 | 138/191 | 137/191 | 135/191 |

Matched M2 retains the selected M1 rho and reversal weight, adding the invariance weight chosen by the full M2 inner search. It is a diagnostic, not an independently optimized replacement. It separates adding invariance from changes in the other selected loss weights. The ordinary M1/M2 models remain the primary objective comparison.

## 3. What the invariance term changes

Continuous stability is the mean absolute original/paraphrase score-gap difference over audience pairs with both annotations present and not excluded as unclear. Non-strict annotated outcomes may enter this label-independent diagnostic; missing/disputed pairs do not. Choice changes use all four authored contexts per family, while fixes/regressions use only strict human votes. Ties follow the existing 1e-10 decision threshold. SC gains/losses use the same eligible population for both models.

| Comparison / seed | Mean gap change M1 | Mean gap change M2 | Changed choices | Strict fixes / regressions | SC gains / losses |
| --- | --- | --- | --- | --- | --- |
| Selected M2 / 731 | 0.2194 | 0.2164 | 5/212 | 3 / 2 | 2 / 0 |
| Selected M2 / 732 | 0.2237 | 0.2125 | 10/212 | 4 / 6 | 2 / 0 |
| Selected M2 / 733 | 0.2241 | 0.2022 | 6/212 | 4 / 2 | 0 / 0 |
| Matched M2 / 731 | 0.2194 | 0.2164 | 5/212 | 3 / 2 | 2 / 0 |
| Matched M2 / 732 | 0.2237 | 0.2125 | 10/212 | 4 / 6 | 2 / 0 |
| Matched M2 / 733 | 0.2241 | 0.2162 | 6/212 | 3 / 3 | 0 / 0 |

A reduction in score-gap variation is not sufficient evidence of better ranking: both phrasings can become consistently wrong. The paired counts above distinguish continuous smoothing, changed choices, and net correctness. The matched diagnostic controls other loss weights but still evaluates held-out behavior, so smoothing is not guaranteed on every split.

## 4. Annotation sensitivity

Both sensitivity conditions are refitted and retuned across all three seeds. Include-disputed retains the existing F069 direct B vote as recorded, without claiming that it resolves the conflicting acceptability annotation. Complete-only removes F107 from training and evaluation while retaining the original outer-fold assignments for every other family. Inner folds are recomputed on the remaining outer-training pool. No other families move between outer folds.

| Condition / seed | Audience B2 SC | Full B2 SC | Full M1 SC | Full M2 SC | Audience strict | Full B2 strict |
| --- | --- | --- | --- | --- | --- | --- |
| primary / 731 | 15/24 | 6/24 | 6/24 | 8/24 | 138/191 | 125/191 |
| primary / 732 | 14/24 | 3/24 | 8/24 | 10/24 | 138/191 | 127/191 |
| primary / 733 | 16/24 | 4/24 | 6/24 | 6/24 | 136/191 | 114/191 |
| include_disputed / 731 | 15/24 | 6/24 | 7/24 | 8/24 | 138/192 | 126/192 |
| include_disputed / 732 | 14/24 | 4/24 | 7/24 | 10/24 | 138/192 | 124/192 |
| include_disputed / 733 | 13/24 | 4/24 | 6/24 | 6/24 | 130/192 | 115/192 |
| complete_only / 731 | 15/24 | 6/24 | 5/24 | 9/24 | 137/190 | 124/190 |
| complete_only / 732 | 14/24 | 4/24 | 7/24 | 9/24 | 137/190 | 128/190 |
| complete_only / 733 | 16/24 | 5/24 | 7/24 | 7/24 | 135/190 | 118/190 |

The include-disputed condition has 192 strict votes; complete-only has 190. SC eligibility remains 24 families because neither disputed nor partial-family cases qualify. Changes in SC therefore reflect training/tuning effects on the common eligible population, rather than adding easy SC cases. This checks annotation handling, not annotator reliability.

## Interpretation and limitations

The report provides a more detailed empirical account of representation design and invariance behavior, with all fixed split repeats and annotation sensitivities disclosed. It does not establish independent reviewer agreement, repair non-random label coverage, or validate generation quality. The human labels still come from one reviewer account. Previously inspected data cannot become a fresh confirmation set through resampling.

The original held-out negative M2 result remains unchanged. Any positive out-of-fold M2 differences in this follow-up should be reported with their split dependence and small denominators, rather than described as overturning the original experiment. The appropriate contribution is a pilot dataset and reproducible empirical analysis.

## Reproduction and verification

Completed 3225 optimizer fits. Portable artifacts include feature transformers, weights, every inner-grid score, matched-objective settings and out-of-fold predictions. Raw votes and family-level outputs stay in ignored runs/. Public results/mechanism/summary.json contains aggregates only. No new annotations or paid API calls were used.

From the repository root, after installing requirements-modeling.txt and obtaining the private human export, use a fresh output directory:

python3 -m hindiprag.mechanism --export HindiPRAG_completed_reviews_devarchith_209_contexts --output runs/mechanism-reproduced

python3 scripts/verify_mechanism.py --export HindiPRAG_completed_reviews_devarchith_209_contexts --root runs/mechanism-reproduced

python3 scripts/report_mechanism.py --root runs/mechanism-reproduced

python3 scripts/render_final_report.py --source Report/mechanism_findings.md --output-stem Report/mechanism_findings --date "December 9, 2026"

Set OPENBLAS_NUM_THREADS=1 and OMP_NUM_THREADS=1 for predictable small-matrix runtime. PDF rendering uses the existing isolated report-tools environment. Exact current software versions and source hashes are stored in the run protocol. Without the private export, readers can inspect public aggregates and run software tests but cannot independently refit these human-supervised experiments.

## Verification outcome

Independent artifact verification passed: 345 saved outer-fold models reproduced their predictions, and 12 overlapping prediction arrays reproduced the earlier run. The shared/global factorial control matches the original full model to numerical precision (largest absolute score-gap discrepancy below 2e-13). All 86 repository tests passed; the two mechanism tests were rerun after adding an exact unit-norm scaling assertion. Structural validation, Python compilation and diff checks passed. The updated course PDF compiled without overfull boxes or undefined references.
