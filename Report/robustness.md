# Retrospective grouped evaluation and learning curves

This code-only extension uses existing labels. It strengthens the experimental analysis without claiming a new independent benchmark or replacing the original held-out results.

## Fixed protocol and data

We use 53 touched families (52 complete and one partial), 53 connected template groups, 209 directly annotated contexts, and 191 strict A/B labels after excluding the disputed F069 familiar/scenario vote. There are 28 JRA-eligible and 24 SC-eligible families. Varun’s acceptability sets are not converted into direct preferences. Unlabeled, neither, tie and excluded outcomes are not treated as strict labels.

The original train/validation/test data are pooled only for this separately labeled retrospective analysis. Five outer folds hold out entire connected groups. Three inner folds select hyperparameters using pooled inner SC, then JRA, then strict accuracy, then the first grid entry. Vocabulary and IDF are refitted on each inner training partition and again on each outer training partition; outer outcomes never select a model. Group assignment is label-blind and balances family counts. Template components are constructed on all 200 families before intersecting the labeled subset. All 53 selected families happen to occupy distinct components.

The original hyperparameter grid and optimizer are unchanged. Seed 731 evaluates all eight learned variants and three baselines; seeds 732 and 733 repeat only the declared audience-B2 versus original-full-B2 comparison. Seeds were recorded before these runs. Repeated predictions are not pooled as independent data.

For the new block controls, the 8,192 interaction columns are partitioned into 2,048 audience, 2,048 relationship and 4,096 scenario columns. Each block is normalized independently; omitted blocks are zero. Thus adding scenario or relationship information cannot dilute or collide with the audience block. These controls isolate block inclusion within this design; they do not separately isolate normalization from hash allocation relative to the legacy representation. Adding blocks also changes total vector norm.

## Primary-seed out-of-fold results

| Representation / objective | JRA | SC | Strict agreement | Familiar strict | Respectful strict |
| --- | --- | --- | --- | --- | --- |
| Audience B2 | 18/28 | 15/24 | 138/191 | 84/98 | 54/93 |
| Original full B2 | 9/28 | 6/24 | 125/191 | 83/98 | 42/93 |
| Original full M1 | 10/28 | 6/24 | 128/191 | 82/98 | 46/93 |
| Original full M2 | 10/28 | 8/24 | 129/191 | 81/98 | 48/93 |
| Separate audience B2 | 16/28 | 14/24 | 132/191 | 84/98 | 48/93 |
| Separate audience + relationship B2 | 18/28 | 15/24 | 138/191 | 86/98 | 52/93 |
| Separate audience + scenario B2 | 15/28 | 12/24 | 133/191 | 82/98 | 51/93 |
| Separate full B2 | 17/28 | 15/24 | 138/191 | 84/98 | 54/93 |
| Lexical B1 | 15/28 | 14/24 | 86/191 | 53/98 | 33/93 |
| Always A | 0/28 | 0/24 | 120/191 | 92/98 | 28/93 |
| Always B | 0/28 | 0/24 | 71/191 | 6/98 | 65/93 |

The audience B2 improvement is reproduced across held-out folds rather than relying on the original seven-family validation set. Separate full blocks recover the same primary-seed aggregate SC and strict counts as audience B2. This weakens the interpretation that scenario wording is intrinsically harmful: the original shared hashing/normalization design is a plausible contributor. The block variants are diagnostic comparisons evaluated on one fixed outer partition, not independently confirmed winners.

Audience B2 minus original full B2 has a pooled SC difference of 37.5%; the paired component-bootstrap 95% interval is [20.8%, 58.3%]. It is conditional on these out-of-fold models and does not capture training-set/model-selection uncertainty or remove prior data-inspection bias.

Original full M2 minus M1 changes SC by 8.3%, with conditional interval [0.0%, 20.8%]. This small descriptive difference does not overturn the unchanged original held-out negative result.

## Split sensitivity

| Outer seed | Audience B2 SC | Original full B2 SC | Audience strict | Original full strict |
| --- | --- | --- | --- | --- |
| 731 | 15/24 | 6/24 | 138/191 | 125/191 |
| 732 | 14/24 | 3/24 | 138/191 | 127/191 |
| 733 | 16/24 | 4/24 | 136/191 | 114/191 |

These are three overlapping resamplings of the same families, not three independent studies. The primary comparison and all settings are reported without selecting the best outer seed.

## Learning curves

At 25%, 50% and 75%, three fixed subset seeds choose nested prefixes of shuffled outer-training groups. Each subset gets its own inner tuning and feature fit. At 100%, the primary run is reused once. Every point evaluates the same outer-held-out families. The figure shows means and min–max across subset choices; the band is not a confidence interval.

![Learning curves](../results/robustness/learning_curves.png)

| Training groups retained | Mean training families | Audience SC mean (range) | Original full SC mean (range) | Audience strict mean | Original full strict mean |
| --- | --- | --- | --- | --- | --- |
| 25% | 11.0 | 48.6% (41.7%–58.3%) | 13.9% (12.5%–16.7%) | 63.4% | 60.4% |
| 50% | 21.4 | 58.3% (54.2%–62.5%) | 13.9% (8.3%–20.8%) | 70.0% | 59.9% |
| 75% | 32.4 | 55.6% (54.2%–58.3%) | 15.3% (4.2%–20.8%) | 69.3% | 62.8% |
| 100% | 42.4 | 62.5% (62.5%–62.5%) | 25.0% (25.0%–25.0%) | 72.3% | 65.4% |

The curves describe sensitivity to the available training sample and selection rule; they do not justify extrapolating performance beyond this labeled pool. Non-monotonic points can arise from subset composition and discrete SC-based tuning.

## Scope, verification and reproduction

The run completed 1170 optimizer fits. The repository test suite and an independent artifact verification check software correctness and reproduction; they cannot establish annotation correctness. There is still one reviewer account, non-random labeled coverage, no inter-rater agreement, and no new human validation of generated responses. The code-based extension is a more thorough retrospective study, not a fully validated benchmark.

Run from the repository root using the private direct-label export and a fresh output directory:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m hindiprag.robustness \
  --export HindiPRAG_completed_reviews_devarchith_209_contexts \
  --output runs/robustness-reproduced
python3 scripts/verify_robustness.py \
  --export HindiPRAG_completed_reviews_devarchith_209_contexts \
  --root runs/robustness-reproduced
```

The protocol is `configs/robustness.json`. Saved private artifacts include every outer model, transformer, inner grid score, optimizer outcome, group assignment and out-of-fold prediction. Public results contain aggregates and the learning-curve figure only. The protocol records input, code and software provenance before fitting. No new API calls or human labels were used.
