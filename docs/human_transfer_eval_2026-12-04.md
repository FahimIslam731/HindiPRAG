# Supplemental human-label transfer check — December 4, 2026

**Status:** Completed post-hoc diagnostic on *existing*, unchanged models. This is **not** a new B1/B2/M1/M2 training run and does not change the December 2 exploratory AI-target metrics.

## Question

How do the archived models, originally trained and selected against GPT-4.1 preference targets, agree with the new human preference choices recorded in December 4's F025–F054 annotation batch?

The current private human snapshot contains **54 families / 216 contexts**: Varun's F001–F024 (96) and Devarchith's F025–F054 (120). It does **not** constitute a frozen, independently adjudicated benchmark. Of these, **9 families / 36 contexts** occur in the original held-out test partition and have archived model predictions.

## Evaluation rule (fixed; no tuning)

- Use the original `results/exploratory/predictions.csv`, without fitting or modifying models or selecting a new test split.
- Compare the fixed A/B model choice to a *genuine human best-of-three choice* only when the human uniquely chose **A or B**. Such a winner implies that candidate outranks the other member of A/B.
- **Exclude** a human C-only winner: C being best does not establish the relative order of A and B.
- **Exclude** a nominal single winner whose written rationale says **“Equally preferred”**, pending clarification; do not silently turn the record into a strict ranking or tie.
- Avoid counting all 216 human records as test cases: 40 labeled families are in the original training split and 5 in validation.

## New human test-subset results

| Test-subset disposition | Contexts |
|---|---:|
| Human-labeled test contexts | 36, across 9 families |
| Contradictory single-winner / “Equally preferred” records withheld | 8 |
| C-only winners, which leave A vs B unordered | 10 |
| **Eligible strict, human-implied A/B comparisons** | **18** |

| Previously fitted model | Correct / eligible | Agreement | 95% family-bootstrap interval |
|---|---:|---:|---:|
| B1 lexical baseline | 9/18 | **50.0%** | 25–75% |
| B2 pairwise | 9/18 | **50.0%** | 25–75% |
| M1 reversal margin | 9/18 | **50.0%** | 25–75% |
| M2 reversal + invariance | 9/18 | **50.0%** | 25–75% |

All four models made **the same predictions** on the 18 eligible examples. M2 minus M1 is zero on these observations; the exact paired McNemar test yields **p = 1.0** because there are no discordant correctness pairs. This is **not** evidence that the models are equivalent or that the true agreement is 50%.

The family-clustered percentile intervals come from 10,000 bootstrap resamples of the **9 labeled test families**, with fixed seed 731 and shared resampled families across models.

### How this differs from the primary exploratory result

The original **AI-target** test metrics remain:
- **B1:** JRA 18/21; SC 12/13
- **B2:** JRA 15/21; SC 9/13
- **M1:** JRA 16/21; SC 9/13
- **M2:** JRA 16/21; SC 9/13

**Never compare these SC/JRA percentages directly with human 9/18:** the labels, eligibility criteria and metrics are different. The new 9/18 is simple strict A/B agreement on a small, selected single-reviewer test subset, **not** human JRA or SC. Human JRA/SC cannot be robustly estimated from the current completed records.

The difference between AI-target and human-label findings is a reason for *caution about generalization*, not evidence that a model improved or deteriorated in a controlled before/after experiment.

## Reproduce privately

Keep Devarchith's raw CSV and any reviewer crosswalks **outside this public repository**. From the repo root run:

```bash
python3 scripts/evaluate_human_transfer.py \
  --varun-preferences pilot/varun/preferences.csv \
  --dev-preferences /private/path/HindiPRAG_preferences_F025-F100_devarchith_120contexts.csv \
  --predictions results/exploratory/predictions.csv \
  --output /private/output/human-transfer-summary.json
```

The script requires only Python's standard library and exports aggregate results with source hashes. Re-run after genuine human corrections are recorded; do not overwrite the first-pass source. See `results/human-integration/transfer-eval-2026-12-04.json` for the current aggregate snapshot.

## Important limitations

- Eight test contexts contain contradictory single-choice and “Equally preferred” rationale; **24** such entries exist across the full 120-record Devarchith batch. Their underlying intent has not been resolved.
- Candidate-level meaning, tone and naturalness ratings and the direct A/B export from Devarchith are unavailable. No such responses are inferred from this preference-only file.
- Each context has only one human annotator; Varun and Devarchith reviewed *different* contexts, so no inter-rater agreement or adjudicated truth can be claimed.
- The A/B-eligible subset is small and selectively excludes C-only winners, which may bias agreement estimates. The 18 examples are clustered in just 9 families.
- Existing models were trained using GPT-4.1 targets; no new human-supervised B2/M1/M2 training, model selection or freeze has been performed.
- The original preregistered study is not fulfilled by this exploratory supplement, and the original human-release gate remains unchanged.

**Presentation takeaway:** The exploratory AI-target study is technically complete, but a small human-label transfer diagnostic shows just **9/18 agreement for every existing model**. Treat both results with their correct denominators and avoid claims of human-validated conversational competence.
