# Annotation coverage — December 1, 2026

Validated with `scripts/annotations.py` and `scripts/annotation_coverage.py` against `pilot/varun/preferences.csv` and `pilot/varun/candidate_ratings.csv` from commit `1136fbf`.

| Split | Contexts | Required judgments | Present toward minimum | Missing |
| --- | ---: | ---: | ---: | ---: |
| Train | 480 | 576 | 96 | 480 |
| Validation | 120 | 240 | 0 | 240 |
| Test | 200 | 400 | 0 | 400 |
| **Total** | **800** | **1,216** | **96** | **1,120** |

The 96 judgments and 288 candidate ratings cover all four contexts and all three candidates of F001–F024, with annotator ID `varun`. There is one reviewer and no adjudications. Candidate-rating coverage is 288/3,648 required records. All 24 pilot families still need a second independent review; no pilot context currently meets the two-reviewer requirement. No validation/test labels have been supplied.

Inter-rater agreement is unavailable, not zero or perfect. The actual annotation timestamps are blank. The upload establishes recorded choices attributed to one reviewer; independent blinding and proficiency are not established by CSV structure.

The six targeted reviews are qualitative findings outside the pilot, not extra preference judgments. F056 has a proposed ownership correction; the others have first-pass no-change findings. None is adjudicated.

Pairwise coverage remains a separate question: the best-of-three records entail some comparisons but not the ordering of two unselected candidates. The final fixed-pair policy is still undocumented. See [human pilot analysis](../human_pilot_progress.md).
