# HindiPRAG: continuity of human annotation batches
December 9, 2026. This file reconciles annotation **coverage** across sequential family IDs; it does not change, recompute or pool the already published ranking experiments.

| Batch | Source and task | Complete families | Partial families | Reviewed contexts | Direct A/B records | Candidate rating rows |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| F001–F024 | Varun pilot: three-way acceptable sets | 24 | 0 | 96 | 0 | 288 |
| F025–F054 | Devarchith first-pass CSV: best-choice preferences | 30 | 0 | 120 | 0 documented | 0 documented |
| F055–F107 | New private export: three-way preferences, direct A/B and ratings | 52 | 1 (F107, one context) | 209 | 209 | 627 |
| **Combined, nonoverlapping** | **Continuous original family IDs F001–F107** | **106** | **1** | **425** | **209 documented** | **915 documented** |

The original source corpus remains 200 families, 800 contexts, and 600 authored response entries. The 425 reviewed contexts describe progress toward that original corpus. The separate 300-family draft extension is not included in these counts.

## First-pass F025–F054 file validation

The original CSV named `HindiPRAG_preferences_F025-F100_devarchith_120contexts.csv` was checked directly. It contains exactly 120 rows covering every one of F025–F054, with one familiar original, one familiar paraphrase, one respectful original, and one respectful paraphrase per family. No family/context duplicates were found. Its source SHA-256 is `09414a49eb8b6984fe684c7b145ee75843b2` (also recorded in the December 4 integration evidence on `main`). The filename's F025-F100 range is not the actual completed coverage: the rows end at F054.

Of those 120 rows, 24 select one preferred candidate while giving the rationale "Equally preferred". They are retained as recorded but marked ambiguous for preference interpretation. This first-pass CSV does not contain the later direct A/B answers or the three separate candidate ratings for each context. No missing votes or ratings are inferred.

## Later 209-context batch

The later export covers F055–F106 in full (208 contexts) and F107 familiar/scenario only (one context). The GitHub `report` branch records 209 separately elicited direct A/B judgments and 627 candidate ratings. Its earlier 110-context export is a subset, **not** 110 extra judgments. F069 familiar/scenario contains a discrepancy between the acceptable set and the direct vote; the primary human-only fit excludes that vote and a sensitivity check retains it.

These are sequential, disjoint family ranges, so their annotation **coverage** can be combined without double-counting contexts. Their outcome **formats** differ and cannot be combined as if all 425 contexts had elicited strict A/B votes. The reported direct-human test, feature ablations, nested grouped analysis and mechanism studies continue to use only the 209-context later export, with 191 usable strict pairwise labels in the retrospective analysis after excluding the disputed context. Varun's 96 acceptable-set judgments and the earlier 120 best-choice rows are not part of that direct A/B training population.

## Reporting rule

The final report should say: "Human annotation progressed consecutively through F107, with 106 fully reviewed families and F107 partially reviewed (425 distinct contexts). The controlled human A/B experiments use the 209 direct judgments available in the last batch; earlier annotations are documented as historical coverage and were not treated as equivalent pairwise labels."

This records the work actually completed without inflating experimental denominators or implying independent adjudication. Raw reviewer files remain private; this public note reports only aggregate coverage and a source hash.
