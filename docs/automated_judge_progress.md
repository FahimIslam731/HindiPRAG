# Automated judge progress — December 2, 2026

Status: **PILOT_FAILED**

These are AI judgments compared with one human reviewer. They are not additional human labels.

| Check | Observed | Prespecified minimum | Passed |
| --- | --- | --- | --- |
| exact_top_set_agreement | 27/96 (28.1%) | 60% | False |
| informative_exact_agreement | 19/36 (52.8%) | 60% | False |
| all_three_tie_recall | 8/60 (13.3%) | 50% | False |
| order_consistency | 9/24 (37.5%) | 80% | False |

Broader labeling is permitted by this workflow only if all screening gates pass. Passing does not establish human validity.

## What ran

The local Qwen3-4B-Instruct-2507 judge (bartowski Q4_K_M, llama.cpp b12921) completed 120 real inference requests: 96 original contexts from Varun's 24-family pilot plus 24 reversed-order checks. Human labels and stable candidate identifiers were withheld from the prompts. No hosted API was used. Thresholds were recorded before scoring; no thresholds were lowered after seeing results.

## Findings and decision

The model reproduced only 27 of the human reviewer's 96 complete preferred sets. It matched 19 of 36 non-all-three-tie judgments, and only 8 of 60 all-three ties. On the order audit, 15 of 24 preferred sets changed when the candidate order was reversed. That instability is a separate concern even where human/model disagreement could reflect rubric interpretation.

**Do not use this local judge to replace the remaining human labels.** All four prespecified checks failed. The expansion command was run and refused to create broader labels. Consequently, no full AI-supervised B2/M1/M2 experiment was run, and no new human-validated project result is claimed. This failure is useful evidence about this judge/configuration, not proof that automated judging in general cannot work.

There is only one human reviewer and the pilot is a convenience sample. Exact preferred-set agreement is intentionally stricter than checking whether a model's single choice belongs to a human tie. These numbers do not establish which source is objectively correct.

## Implemented and tested

- Blinded candidate aliases, deterministic shuffling and reversed-order checks.
- Resumable raw-response caches, strict output validation, model/configuration provenance and checksums.
- Screening before broader labeling; ties, uncertainty and absent pairwise information are preserved.
- Separate AI-label snapshots and B1/B2/M1/M2 reporting as agreement with an AI judge. The downstream path was tested using temporary synthetic fixtures, not reported as an empirical result.
- All 61 repository tests passed. Dataset structural validation and `git diff --check` passed.

## Next option

A stronger hosted judge can be tried with a separate configuration and output directory. It needs a locally configured API credential, such as an environment variable named `OPENAI_API_KEY`; the secret should not be pasted into chat or committed. Repeat the pilot before considering expanded labeling. If the team cannot run another judge, use the existing rule-based proof of concept and limited human-pilot findings, explicitly retaining their limitations.

The automated judging experiment does not complete the proposal's human-rated generation study, supply a second human reviewer, or settle the final human candidate-pair policy.

## Artifacts

Raw responses and full provenance remain in ignored `runs/automated-judge-2026-12-02/pilot/`. Reproduction commands and protocol details are in [automated_judge.md](automated_judge.md).

- Protocol SHA-256: `e18f75888b53f8073f7ce8d9f94111d1e3ddb51425fc1ae22f50248d3fa0a1e6`
- Results SHA-256: `fd20dcc432a69625aa9eaf8618c1fa5608b2bebfd9a9c5fc27b0eb22bcbedd7e`
