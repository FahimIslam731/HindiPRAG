# Hosted judge pilot — December 2, 2026

**Completed: 120 real API requests. Result: PILOT_FAILED (two of four checks passed).**

GPT-4.1 (`gpt-4.1-2025-04-14`) was evaluated against the same 96 contexts from Varun’s 24-family, single-reviewer pilot, with 24 reversed-order checks. Human answers were withheld. The rubric, alias permutations, temperature, output limit, seed, audit subset and thresholds were unchanged from the local-model experiment. The endpoint and model identity changed.

| Check | Local Qwen 4B | Hosted GPT-4.1 | Minimum | Hosted passes? |
| --- | --- | --- | --- | --- |
| Exact preferred-set agreement | 28.1% | 37/96 (38.5%) | 60% | No |
| Agreement on non-all-three-tie contexts | 52.8% | 30/36 (83.3%) | 60% | Yes |
| Three-way tie recall | 13.3% | 7/60 (11.7%) | 50% | No |
| Consistency after reversing candidate order | 37.5% | 21/24 (87.5%) | 80% | Yes |

## Interpretation

The hosted judge agreed with 30 of the 36 human judgments that were not all-three ties, compared with 19/36 for the local model. It preserved its preferred set in 21/24 order checks, compared with 9/24 locally. These descriptive improvements are encouraging but do not establish general Hindi/Hinglish judgment validity.

The main remaining mismatch is ties: the human reviewer tied all three responses in 60/96 contexts, while GPT-4.1 returned seven three-way ties, 50 two-way ties and 39 singleton preferences. It matched only seven of those 60 human three-way ties. Thus a full preferred-set match is much rarer than agreement on the non-all-three-tie subset.

This could reflect different interpretations of “equally preferred” versus “all acceptable,” or substantive disagreement about the wording. The run alone cannot determine which interpretation or judgment is correct. There is only one reviewer and a small convenience pilot. The three remaining order inconsistencies also warrant attention.

## Decision and next step

All four checks were required, so broader labeling remains blocked. The expansion function was invoked and verified to reject this pilot without creating a labels directory. No additional 704-context labeling or full AI-supervised B2/M1/M2 training was run. No human annotation was modified.

Before another experiment, a small review of human three-way ties versus model rationales would help clarify the intended rubric. Any revised rubric or screening policy must be declared as a new exploratory protocol; this result should remain recorded as a failure under the original protocol. Treating model preferences as separate weak supervision is possible in principle, but would answer an AI-agreement question rather than validate human appropriateness.

## Reproducibility

- Configuration: `configs/judge-openai.json`.
- Raw responses and full reports: `runs/automated-judge-openai-2026-12-02/pilot/` (ignored by Git).
- The initial request was blocked by exhausted credits; after credits were added, all 120 judgments completed.
- All 120 response file hashes were checked, and the 37/96 exact-match count was independently recomputed from the human CSV and cached preferred sets.
- No implementation code changed for this retry; the prior 61-test suite result still applies to that code. No new full test-suite run is claimed.
- Credentials were read from the Git-ignored `.env.local` into the process environment and were not included in model requests, reports, or configuration files.
- Protocol SHA-256: `1f60fa73682aa33377696fa7650384600934ade5c4fe09ffc3b526f2af41e0da`.
- Results SHA-256: `ff696cba33f40674365ba8a856357c8def4cbc99aafbb1348b65f73b24e51503`.

A subsequent user-directed reinterpretation treats ties as acceptable alternatives. See [the separate post-hoc acceptability analysis](acceptability_progress.md); it does not overwrite this original screening result.
