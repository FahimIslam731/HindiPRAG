# Completion plan: exploratory project scope

The user authorized finishing the project after interpreting human tie sets as acceptable alternatives. The original proposal remains preserved. The completed deliverable will be an exploratory weak-supervision study, not the originally planned fully human-validated benchmark.

1. Finish 800 GPT-4.1 context judgments, reusing the 96 pilot contexts. Retain the failed original screening and the subsequent acceptability analysis.
2. Preserve A/B, the existing 120/30/50 family splits, and the original ranking grid. Fit B2/M1/M2; select on validation only. The recorded completion protocol permits strict-context validation selection if SC or reversal support is absent. Report that fallback and zero denominators explicitly.
3. Run the training-only Qwen3-0.6B feasibility check, then the existing 30-family held-out generation subset (180 candidates). Use identical pools for B0/M1/M2. Quantized local inference is a documented runtime deviation.
4. Report actual held-out metrics, eligibility, paired uncertainty, error analysis, constant-B comparisons, and generation diagnostics. Preserve incomplete/bad generated outputs. Do not turn diagnostics or AI preferences into human quality ratings.
5. Deliver a final report, portable results, reproducibility instructions, and presenter handoff. Slides remain outside scope at the user's earlier direction.
6. Verify software and artifact integrity. Leave genuine second-reviewer judgments and human generation ratings as uncompleted original-proposal work, not fabricated achievements. Omit the supporting sentiment experiment because no sentiment labels exist.

The expansion is an explicitly declared new exploratory scope. It does not retroactively make either original pilot pass. Human acceptable sets do not establish strict rankings within those sets. All full-data preferences and reversal eligibility are model-generated.

## Execution status

Completed all six steps within the declared exploratory scope. All 800 AI preference targets, matched ranking results, 180 held-out Qwen candidates, 180 system-level AI quality ratings, final report and reproducibility package are available. Original human-study omissions remain explicit. See `docs/final_handoff.md`. All 68 tests passed.
