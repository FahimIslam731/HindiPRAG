# Combined human annotation coverage (December 9, 2026)

This is a **collection-history reconciliation**, not a claim that all labels were used in the reported direct A/B experiments. The original authored dataset has 200 families (800 contexts).

| Collection batch | Complete families | Partial families | Reviewed contexts | Annotation format |
|---|---:|---:|---:|---|
| F001–F024, pilot | 24 | 0 | 96 | Three-way preferred/acceptable choices and ratings |
| F025–F054 | 30 | 0 | 120 | Best-of-three choice and rationale |
| F055–F106 | 52 | 0 | 208 | Three-way selection, direct A/B judgment, candidate ratings |
| F107 | 0 | 1 | 1 | Later format; one context only |
| **Combined** | **106** | **1** | **425** | **Not a single homogeneous label set** |

**Validation:** The prior F025–F054 CSV, `HindiPRAG_preferences_F025-F100_devarchith_120contexts.csv`, is available in an earlier project upload, notwithstanding the broader filename. Its 120 rows cover each family/audience/phrasing once, with **no duplicate context keys**, and every prompt, relationship, topic and template group matches the original 200-family source. Of those records, **24** select one candidate but give `Equally preferred` as a rationale; they require review before being treated as strict preference targets. The pilot provides 96 separate top-set judgments in `pilot/varun/preferences.csv`.

The later export described in `Report/human_followup.md` contains 209 direct A/B judgments over F055–F107, with 52 complete families and one partial. Its source is held privately. The older 110-context export is a subset of **this later batch** and must not be added again. The 209 rows were checked against the published aggregate report but not independently reloaded from the private original in this reconciliation.

**Experimental boundary:** The published direct-human evaluations, 27 training families, seven validation families, 65 strict test contexts and 11 SC-eligible test families, rely on the later direct A/B export and are unchanged. Neither pilot ties nor the 120 older best-choice answers are silently converted into direct A/B targets. A new unified training experiment would require documented harmonization, adjudication and rerunning held-out evaluation.

Raw personal reviewer files are not committed here.