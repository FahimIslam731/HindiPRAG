# HindiPRAG — progress and historical snapshots

This file preserves the previous README as a record of project development. Entries describe different stages of the work: statements such as “not yet run” or “labeling blocked” may have been superseded by later experiments. Use the [current README](README.md) for the project overview and present conclusions. The dated entries below are retained in their original order.

## Human-label follow-up (December 8)

New direct human A/B judgments now support a separate exploratory follow-up. Saved AI-trained M1/M2 each score 5/11 SC on the human subset; human-only primary fits score 0/11, and the lexical baseline scores 7/11. No robust invariance benefit was observed. All 70 tests pass. See [the human experiment report](Report/human_followup.pdf), [editable results and limitations](Report/human_followup.md), and [aggregate outputs](results/human_followup/summary.json). The course report source/PDF incorporates this update. Raw reviewer exports and per-context human outputs remain private and Git-ignored. The original December 2 results below remain historical.


## Completed exploratory study (December 2)

The full AI-supervised study is complete: 800 weak-target judgments, B1/B2/M1/M2 evaluation, 180 Qwen candidates, shared-pool reranking, and separate AI-only quality ratings. **M2 did not improve over M1:** both scored 9/13 SC and 16/21 JRA. This is not a frozen human benchmark.

Read [the final report](Report/final_report.pdf), [editable report](Report/final_report.md), and [reproduction/presenter handoff](docs/final_handoff.md). Portable results are in `results/exploratory/`; the local reproducibility archive is `artifacts/hindiprag-exploratory.zip`. All 68 tests passed. Earlier screening reports below remain historical records; the expansion proceeded under a separately declared exploratory scope after the acceptability reinterpretation.


**Status:** **Annotation infrastructure ready; partial human pilot labels available; dataset not frozen.** This repository contains **one reviewer’s completed 24-family pilot**, but no fully annotated/frozen benchmark or final held-out human evaluation. A separately labeled rule-based proof of concept is documented below. Files here are usable for annotation preparation and structural quality assurance, **not** a claimed validated benchmark.

## What's included

```
data/draft/families.json       # 200 ordered scenario family objects
data/draft/families.jsonl      # same records, one JSON object per line
docs/data_schema.md            # source schema and interpretation
docs/annotation_guide.md       # detailed reviewer instructions and rubric
pilot/issues_log.csv           # 10 issue flags, editable and evidence-backed
pilot/issues_log.md            # readable register and 24-family pilot overview
pilot/pilot_status.csv         # 24 pilot families awaiting second review
pilot/candidate_ratings_template.csv # 288 blank candidate-rating rows per annotator
pilot/preferences_template.csv       # 96 blank prompt-level choices per annotator
pilot/targeted_review_template.csv   # 6 flagged family reviews, unfilled
scripts/validate_release.py    # standard-library checker
validation_report.md           # automated checks and research limitations
.github/workflows/validate-draft.yml # optional GitHub Actions automated check
```

## Scope and design

- **200 families**, with two English relationship contexts (`familiar`, `respectful`), each with one original English scenario and one English paraphrase.
- **600 candidate response texts** in Romanized Hindi/Hinglish (A informal, B respectful, C Gen Z Hinglish), reused across four presentations per family.
- **192 distinct template-group IDs.** These groups are provisional and require semantic review despite the existing grouped split manifests.
- `preference_labels` are `null` in **all 200 families**; this is deliberate and must not be mistaken for preference annotation.
- **No additional Hindi dialogue input field** is part of the current English-scenario-conditioned protocol.

## Run validation

From the repository root, with Python 3.9+:

```bash
python scripts/validate_release.py
```

The script checks record shape, ordering, completeness, candidate tags, JSON/JSONL parity, issue references, blank pilot instruments, and consistency between files. It cannot judge semantics or replace human annotation.

## Pilot workflow

1. Read `docs/annotation_guide.md` and `docs/data_schema.md`.
2. Assign two independent annotators. Make one copy of each blank pilot template per annotator; do not overwrite votes.
3. Annotate F001–F024 (24 baseline families; 96 prompt-level choices + 288 candidate ratings per annotator).
4. Separately inspect six flagged families (F031, F056, F072, F159, F166, F175) using `pilot/targeted_review_template.csv`.
5. Log issues in `pilot/issues_log.csv`; adjudicate and version any changes.
6. Only after real annotation and semantic grouping should you report preferences, agreement, or split-based results.

## Documented limitations

**One reviewer has completed the 24-family pilot; the second independent review is pending.** The issues log includes proposals and observable text discrepancies, **not** signed-off human corrections. This package does not claim inter-annotator agreement, model accuracy, a human-validated training set, or final semantic equivalence. The sample of F001–F024 is convenient rather than statistically representative.

## Stage 2 infrastructure

The import, blinded reviewer UI, coverage, grouped splits, backup/restore and fixed-pair freeze-gate software are implemented. Reviewer 1 covers 800 contexts; independent Reviewer 2 covers 416. Varun has supplied 96 pilot preference judgments and 288 ratings; validation/test judgments and the second pilot reviewer remain outstanding. The actual dataset remains unfrozen pending genuine annotations, independence evidence, required adjudications and documented fixed-pair mapping approval.

Run `python3 -B -m unittest discover -s tests -v` with Python 3.9+ and Node.js 18+. Tests generate synthetic answers only in temporary directories. See `docs/stage2/annotation_handoff.md` for private packet preparation and `docs/stage2/verification.md` for verification limits. Generated packets, answers, crosswalks and releases belong outside this public repository. Only packet-free interface source is published under `web/annotation/`.

## CPU modeling and evaluation

The ranking implementation is now available under `hindiprag/`: shared sparse features, B1/B2/M1/M2, validation-only model selection, held-out JRA/SC evaluation, paired statistics, and saved model artifacts. Optional commands support checkpointed Qwen generation, identical-pool reranking, and blinded human-rating preparation/analysis.

```bash
python3 -m pip install -r requirements-modeling.txt
python3 -m hindiprag --help
python3 -B -m unittest discover -s tests -v
```

See [the modeling workflow](docs/modeling.md) for commands, assumptions, tests and remaining dependencies. The final training command requires a genuine frozen release; the current labels cover only one reviewer’s pilot. Both a separately labeled rule-based proof of concept and an exploratory human-pilot cross-validation have run; neither is a final held-out human evaluation. Generation plumbing is tested with a fake backend; actual Qwen inference remains unverified. The optional sentiment ablation still needs labels and implementation.

A completed exploratory run and suggested team update are in [weak-supervision progress](docs/weak_supervision_progress.md). Reproduce with `python3 -m hindiprag weak-poc --output runs/weak-poc-new`. This mode keeps synthetic targets separate from human annotation and does not bypass the genuine-release gate.

## Human pilot update (December 1)

[Varun's pilot analysis and experiment results](docs/human_pilot_progress.md) cover 24 families, 96 judgments and 288 ratings from one reviewer. A separate exploratory B2 model was evaluated with 19 held-out template-component folds within the training-only pilot. Its informative-context accuracy was 30/36, equal to always choosing B and below the lexical baseline's 34/36. This is not the final JRA/SC experiment. No source labels or fixed family splits were modified.

```bash
python3 -m hindiprag pilot-human --preferences pilot/varun/preferences.csv --ratings pilot/varun/candidate_ratings.csv --output runs/human-pilot-new
```

## Automated judge experiment

An isolated AI-judging workflow now screens a model against the human pilot before allowing broader labeling. It preserves ties, audits candidate order, checkpoints raw responses, and labels downstream scores as AI-judge agreement. See [the automated judge protocol and commands](docs/automated_judge.md). This does not freeze the human benchmark or supply a second human reviewer.

The December 2 local-judge pilot completed 120 requests and failed all four screening checks; broader labeling was blocked. See [the measured results and next option](docs/automated_judge_progress.md).

The hosted GPT-4.1 pilot completed with 83.3% agreement on non-all-three-tie contexts and 87.5% order consistency, but failed the overall/tie agreement checks. Broader labeling remains blocked; see [hosted judge results](docs/hosted_judge_progress.md).

Under the subsequent “all acceptable” interpretation, GPT-4.1 selections are supported in 32/36 informative contexts (88.9%), versus 30/36 for always choosing B. See [the separate acceptability reanalysis](docs/acceptability_progress.md).
