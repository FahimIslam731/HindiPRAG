# Final exploratory project handoff

Latest follow-up: [mechanism and sensitivity PDF](../Report/mechanism_findings.pdf) and [Markdown](../Report/mechanism_findings.md). This separate report isolates normalization from hash allocation, repeats all block/objective comparisons on three splits, diagnoses M2 score and choice changes, and checks both existing annotation decisions. Per-type normalization improves SC in all three splits; M2’s SC gain is small and split-dependent. The latest full software suite passes 86 tests. See [verification](../results/mechanism/verification.json) for saved-artifact checks.

Earlier code-only extension: [grouped robustness report](../Report/robustness.md). Completed 1,170 fits with five-fold outer/three-fold inner evaluation, three fixed split seeds, independent feature blocks and nested learning curves. Primary audience B2 SC is 15/24 versus original full B2 6/24; separate full blocks reach 15/24. All 84 tests pass. This uses existing direct human votes only and preserves the original negative held-out M2 comparison. Full current results are retrospective, not a new benchmark validation.

## December 9 feature ablation

The current course report also includes the feature ablation. Read `Report/feature_ablation.pdf` or its Markdown source and `results/feature_ablation/summary.json`. Response-plus-audience reaches 7/11 SC versus full features' 0/11 on the same human subset; this does not rescue the M2 hypothesis because reduced-feature M1 and M2 are identical by construction. All 77 tests passed, the full-feature control reproduced prior weights exactly, and all metrics were independently checked from saved predictions. The earlier reports/audit below are historical checkpoints. Reproduction commands are in the README and ablation report.


## December 8 human follow-up

Use `Report/ecs282_report.pdf` for the updated course report and `Report/human_followup.pdf` for the detailed late-label experiments. The original December 2 exploratory report below is preserved as a historical result.

Completed: saved-model evaluation on direct human labels, matched human-only training, and F069 conflict sensitivity. The existing split/grid is unchanged. Only the newer 209-context export is used; it supersedes the 110-context export. Raw reviewer files and per-context outputs remain ignored/private. Reproduce with `python3 -m hindiprag.human_followup --export HindiPRAG_completed_reviews_devarchith_209_contexts --output runs/human-followup-new`. Aggregate results and verification are in `results/human_followup/`. All 70 tests passed; the updated course PDF compiled successfully.

The late subset supplies human test evidence but does not complete independent double review, adjudication, or human generated-response ratings. F025–F054 are still absent from available files. The original public archive predates this follow-up and has not been repackaged with private human judgments.


Start with `Report/final_report.pdf` (or editable `Report/final_report.md`). `Report/final_report.tex` is a LaTeX version. `results/exploratory/summary.json` contains machine-readable metrics, denominators, uncertainty and generation diagnostics. All conclusions describe exploratory AI supervision.

## Reproduce ranking without more API calls

Install `requirements-modeling.txt`, extract the full artifact archive at the repository root, then:

```bash
python3 -m hindiprag judge-experiment --labels runs/exploratory-completion/labels --config configs/ranking-exploratory.json --output runs/reproduced-ranking
```

Use a new output directory. `configs/completion_protocol.json` records the explicitly changed scope. Both failed original judge screens and the post-hoc acceptability analysis remain preserved. The full study does not require treating those screens as passed.

The original, fully human-validated `train` command still requires a genuine FROZEN release. No AI snapshot is accepted as a human release.

## Artifacts and report generation

The archive `artifacts/hindiprag-exploratory.zip` contains the completed run, original pilot evidence, source/configuration snapshots and supporting inputs. It excludes `.env.local`, API secrets, model weights, runtime binaries and the PDF-tool dependency installation. The portable `results/exploratory/` directory contains summary metrics, all 800 model targets, strict-context predictions, selected generated responses and AI generation ratings.

```bash
python3 scripts/build_completion_report.py
python3 -m pip install --target runs/report-tools reportlab==4.2.5
python3 scripts/render_final_report.py
```

Report generation reads saved outputs; it does not make API calls or refit models. PDF rendering uses an isolated local dependency path. The Markdown and LaTeX sources remain usable without that dependency.

To rerun the hosted judging, load `OPENAI_API_KEY` into the process environment and call `hindiprag.exploratory.expand` with the original pilot directory, a new output directory, and the saved completion protocol. This is distinct from `judge-expand`, which correctly continues to reject the failed original pilot. Hosted inference incurs costs. Cached artifacts are sufficient to reproduce the reported fitting/evaluation without paying again.

For generation, the local adapter is `python3 -m hindiprag.local_generation --experiment runs/exploratory-completion/ranking --output runs/new-generation`. It requires the pinned GGUF weights and llama.cpp server at localhost:8766 with alias `qwen-generator`; metadata is in `runs/generator-setup/model.json` and the archived generation configuration. Q8_0 quantization and Metal execution are documented deviations from the proposed runtime. Never compare a different sampled pool as if it were the original one.

`hindiprag.generation_judge.run` accepts the reranked directory and a new output directory for separately labeled AI-only quality ratings. Its rubric and code hash are saved before inference. Identical texts in one context are rated once and mapped back to their systems.

## Presenter notes (slides excluded)

1. Explain the contrast: relationship changes should affect register; neutral paraphrases should not.
2. Explain B2, M1 and M2 as the same ranker/features with successively added losses.
3. State the data limitation before showing numbers: one human pilot reviewer; full labels and generation ratings come from GPT-4.1.
4. Lead with the primary negative finding: M2 did not improve SC over M1. Do not use an overall accuracy increase over B2 as evidence for invariance.
5. Show denominators. SC covers only 13 eligible test families, JRA 21. The lexical baseline is stronger on these conditional metrics.
6. Treat generation scores as AI opinions. Poor pools, script failures and truncation constrain reranking.
7. Explain the post-hoc all-acceptable interpretation honestly; it did not retroactively pass the original screen.

## What this completes, and what remains outside the completed scope

Completed: implementation, full exploratory weak-target labeling, fixed-split ranking, paired analysis, local Qwen generation/reranking, separate AI generation evaluation, report, saved results and reproducibility handoff.

Not completed from the original proposal: dual independent human validation/test review, adjudicated frozen human benchmark, human generation ratings, sentiment classifier/ablation, and final slides/live delivery. These cannot be represented as completed by substituting model outputs. They are explicitly omitted or deferred in the exploratory report. The team should review the submission wording and author details before submitting to the course.
