# Code, evaluation and reproducibility audit — December 9, 2026

Current follow-up: [mechanism report](../Report/mechanism_findings.md) and [verification](../results/mechanism/verification.json). The full suite passes 86 tests; the two mechanism tests were also rerun after adding the exact block-scale check. Earlier audit records below describe their historical revisions.

Earlier extension: [robustness report](../Report/robustness.md) and [verification](../results/robustness/verification.json) supersede this historical checkpoint for current code. The full suite passes 84 tests. Original audit evidence below remains a record of its earlier revision.

This checkpoint precedes the later feature ablation. See [the ablation report](../Report/feature_ablation.md) and [77-test verification](../results/feature_ablation/verification.json) for the subsequent changes and results.

**Status: ready to push within the documented exploratory scope.** This audit does not complete the missing original-proposal human annotation or certify linguistic validity. It checks the code, available inputs, saved inference evidence, evaluations and reported results. No changes were pushed during the audit.

## Fixes made

The late-human loader now explicitly rejects candidate ratings from a different reviewer account than the direct comparison, duplicate/incomplete family split assignments, and moving original pilot families outside training. It also requires the single-reviewer account and A/B/C rating coverage stated by the protocol. Three new regression tests exercise reviewer mismatch, cross-split duplication and pilot movement. Valid existing inputs are unaffected.

## Executed checks

| Check | Result |
| --- | --- |
| Full Python/annotation-interface regression suite | 73 passed, zero failures |
| Draft structural and cross-file validation | Passed |
| Python compilation and reviewer JavaScript syntax | Passed |
| Fresh full AI-target fitting and evaluation | Exact reproduction |
| Fresh human primary and sensitivity fitting/evaluation | Exact reproduction |
| Saved AI models evaluated against human labels | Exact reproduction |
| Published AI/human aggregate comparisons | Match saved and reproduced results |
| Model/input/generation manifest files | 222 hash entries verified |
| Preference request/response caches | 944 records verified, including both pilot order audits |
| Generation reranking | Same selections from the complete cached candidate pools |
| AI generation-rating analysis | 60 cached responses replayed; 180 mapped ratings, means and paired intervals identical |
| Public reproduction archive | SHA-256, ZIP integrity and all 1,338 indexed entries verified |
| Course report | Compiled with cached TeX resources; only non-fatal underfull-box warnings |
| Published report hashes and local documentation links | Verified |
| Publication check | Raw private exports and configured API credential excluded from Git-visible files and archives |

Exact reproduction means equality of reported model metrics and paired statistics, chosen hyperparameters, fitted feature files, model weight arrays and per-context prediction files in this local environment. The validation fixes do not change the research results. No additional API calls or fresh generation were needed.

## Evidence and reproduction commands

Machine-readable evidence: [results/readiness/2026-12-09.json](../results/readiness/2026-12-09.json). Detailed logs and reproduced models remain in ignored `runs/readiness-2026-12-09-*` directories. The public archive is the original historical archive; it was verified, not silently replaced with newer or private data.

Run from the repository root. Restore the cached exploratory artifacts as described in the [README](../README.md), and supply the authorized private review export for the human experiment. Choose new output directories when repeating these commands.

```bash
python3 -B -m unittest discover -s tests -v
python3 scripts/validate_release.py
node --check web/annotation/core.js
node --check web/annotation/interface.js
python3 -m compileall -q hindiprag scripts tests

python3 -m hindiprag judge-experiment \
  --labels runs/exploratory-completion/labels \
  --config configs/ranking-exploratory.json \
  --output runs/readiness-new-ai

python3 -m hindiprag.human_followup \
  --export HindiPRAG_completed_reviews_devarchith_209_contexts \
  --output runs/readiness-new-human

python3 scripts/audit_readiness.py \
  --ai-run runs/readiness-new-ai \
  --human-run runs/readiness-new-human \
  --output runs/readiness-new-audit
```

The artifact audit requires the original local `runs/human-followup-2026-12-08` results for comparison; they are private and not included in the public archive. Readers without the private export and original human runs can inspect the published aggregates and run the public regression suite, but cannot reproduce the full human audit independently.

## Limits of completion

The existing GitHub Actions workflow runs schema validation, the full regression suite and reviewer-interface syntax checks on Python 3.11/Node 22 after relevant pushes. This audit executed locally; a new remote CI result cannot be claimed before pushing. Exact cross-platform numerical reproduction is not guaranteed by the broad dependency ranges.

The remaining research limitations are unchanged: incomplete human family coverage, one reviewer per available context, unresolved F069 discrepancy, no independent human generation ratings, omitted sentiment work and post-hoc exploratory decisions. These are documented limits of the study, not hidden completed tasks. The result remains a negative or inconclusive finding on invariance benefits.
