# Acceptability reinterpretation — December 2, 2026

At Fahim’s direction, this exploratory reanalysis treats human ties as “all listed responses are acceptable,” rather than “all listed responses are equally preferred.” Original annotations, model responses, and the original screening results are preserved. No additional API requests were made.

## What the new measure means

A context counts as compatible only if the model selects a nonempty set and **every selected response** belongs to the human-endorsed set. Selecting B when A and B were both endorsed is compatible; selecting B and C is not. Unlisted responses are not proven unacceptable—this measures support from the recorded endorsements. The model was still prompted for preferences, so this analysis does not measure its ability to enumerate all acceptable responses.

| Contexts | GPT-4.1 compatible choices | Always choose B |
| --- | --- | --- |
| All contexts | 92/96 (95.8%) | 90/96 (93.8%) |
| Informative: fewer than three endorsed | 32/36 (88.9%) | 30/36 (83.3%) |
| One endorsed | 22/24 (91.7%) | 22/24 (91.7%) |
| Two endorsed | 10/12 (83.3%) | 8/12 (66.7%) |
| All three endorsed | 60/60 (100.0%) | 60/60 (100.0%) |

The 60 all-three cases automatically support any nonempty valid selection. Therefore **32/36 (88.9%) on informative cases** is more useful than the inflated overall 95.8%. The always-B baseline reaches 30/36 (83.3%); the model adds only two net compatible contexts. This descriptive difference is not evidence of a statistically established improvement. Neither model nor baseline supports both C-only human judgments.

The original order audit remains 21/24 (87.5%) exact preferred-set consistency. Changing the interpretation of human ties does not eliminate the three order-sensitive model decisions.

## Implications

This supports considering GPT-4.1 as an exploratory source of weak supervision, with limited human acceptability checks. It does not establish that its rankings match human preference strength or validate the complete dataset. Two human-endorsed candidates must not become a strict human pairwise preference merely because the model favors one.

This interpretation was adopted after inspecting the previous results, so it is explicitly post hoc. The original pilot remains a failure under its original exact-set/tie-recall criteria. The expansion guard has not been silently bypassed: no full labeling or training was launched by this analysis. A future weak-supervision run should record a separate protocol, describe model-generated rankings as AI preferences, and retain the informative-context baseline comparison.

## Four contexts without full human endorsement

| Family | Audience | Phrasing | Human-endorsed set | Model-preferred set |
| --- | --- | --- | --- | --- |
| F001 | familiar | scenario | C | A,C |
| F001 | familiar | paraphrase | C | A,C |
| F010 | familiar | scenario | A,B | A,C |
| F010 | familiar | paraphrase | A,B | A,C |

## Reproduce

```bash
python3 -m hindiprag.acceptability --pilot runs/automated-judge-openai-2026-12-02/pilot --output runs/acceptability-new
python3 -m unittest tests.test_acceptability -v
```

All four focused metric tests passed. The analysis verified the saved response hashes, reparsed model outputs, and checked coverage against the unchanged human reference. Results and per-context decisions are saved under `runs/automated-judge-openai-2026-12-02/acceptability/`. No new full-suite test run is claimed.
