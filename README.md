# HindiPRAG: Context-Selective Register Ranking for Hindi and Hinglish

## Human annotation progress (December 4)

Varun completed 96 preference judgments and 288 candidate ratings across F001–F024. Devarchith supplied 120 preference judgments across F025–F054. Together, 54 of 200 families and 216 of 800 contexts have one attributed reviewer; 24 Devarchith records need clarification because their single choice conflicts with the reason “Equally preferred.” His ratings and direct A/B exports have not been found. No independent second review or adjudication is claimed; the original freeze gate remains in force. See [human integration and limitations](docs/human_integration_2026-12-04.md).

## Supplemental human test evaluation (December 4)

A **post-hoc transfer diagnostic** compared the *existing* B1/B2/M1/M2 predictions with newly collected **single-reviewer human choices** on the original held-out test split. Nine test families had 36 human judgments; 8 ambiguous records and 10 C-only winners were excluded because they do not establish a verified strict A/B comparison. On the remaining **18 human-implied A/B comparisons, all four models agreed with the reviewer on 9/18 (50%)** (family-bootstrap 95% interval 25–75%). This is **not** JRA or SC, and cannot be compared directly to the original AI-target metrics. No new models were trained. Human candidate ratings and explicit A/B exports remain missing, and the 24 conflicting single-winner rationales remain unresolved.

Read the [evaluation method and limitations](docs/human_transfer_eval_2026-12-04.md), [aggregate results](results/human-integration/transfer-eval-2026-12-04.json), and [reproduction script](scripts/evaluate_human_transfer.py). Raw Devarchith preferences remain private.

## Completed exploratory study (December 2)

**The central finding is negative:** adding paraphrase-invariance regularization did not improve the primary selective-consistency outcome over reversal-margin training in either the original AI-supervised experiment or the primary human-label follow-up. The repository includes the implementation, authored dataset, protocols, saved results, and reports supporting that conclusion.

A later exploratory feature ablation found a useful improvement: response-plus-audience features reached **7/11 human SC**, compared with **0/11 for full features**, while B2 strict agreement rose from **37/65 to 49/65**. This supports investigating a simpler representation; it does not establish an M2 invariance benefit. See [the ablation report](Report/feature_ablation.md).

A subsequent **grouped nested cross-validation study** uses all 53 families with direct human A/B judgments (191 usable strict labels). Audience B2 reaches **15/24 SC and 138/191 strict agreement**, versus **6/24 and 125/191** for original full B2. The audience advantage persists across three fixed outer splits; independently normalized full interaction blocks recover 15/24 SC in the primary split. This provides stronger retrospective evidence about representation design, not a new independently validated benchmark. [Methods, learning curves and complete results](Report/robustness.md).

**Status:** **Annotation infrastructure ready; partial human pilot labels available; dataset not frozen.** The verified private snapshot contains first-pass reviews of 54 families by two reviewers on disjoint contexts, but no fully annotated/frozen benchmark or final held-out human evaluation. A separately labeled rule-based proof of concept is documented below. Files here are usable for annotation preparation and structural quality assurance, **not** a claimed validated benchmark.

This is an **exploratory study with limited human evaluation**, not a fully human-validated benchmark or a production dialogue system.

**Start here:** [Course report PDF](Report/ecs282_report.pdf) · [Human follow-up](Report/human_followup.md) · [Results](#results-and-interpretation) · [Quick start](#quick-start) · [Reproduction](#reproducing-the-experiments) · [Progress history](PROGRESS.md)

## Purpose and motivation

A reply can convey the right facts but sound inappropriate for its recipient. A familiar form of address may fit a friend while a more respectful form fits an instructor. Conversely, paraphrasing a request without changing its meaning should not arbitrarily change the preferred reply.

HindiPRAG separates these two requirements:

- **Sensitivity to relationship changes:** can the model change its choice when the addressee changes?
- **Stability under neutral paraphrases:** can it preserve an appropriate choice when only the wording changes?

The research question is whether explicitly linking these contexts improves selection beyond learning each preference independently. We do not assume that informal language is always best for friends, that respectful language is always best for everyone else, or that adding slang improves Hinglish. Reversals must be supported by the available judgments; they are not automatically inferred from candidate tags.

## Dataset and task

The original authored dataset contains **200 scenario families**, **800 contextualized prompts**, and **600 candidate response strings**. Each family contains:

| Component | Contents |
| --- | --- |
| Familiar context | An English scenario involving a familiar recipient, plus a paraphrase |
| Respectful context | A related English scenario involving a respectful recipient, plus a paraphrase |
| Candidate A | An intended informal response |
| Candidate B | An intended respectful response |
| Candidate C | An intended Gen Z/Hinglish response |

The candidates are complete Romanized Hindi/Hinglish responses, reused across the four contexts within their family. Their register tags describe author intent, not validated labels. The implemented task uses English scenarios and explicit relationships; it does not contain the separate Hindi dialogue-history input envisioned in the proposal.

The controlled experiments fix **A versus B**. All three candidates remain visible to the automated preference judge. A sole C winner does not establish an A/B ordering; such a pair remains unknown. Later human exports contain direct A/B judgments, which provide information that a three-way winner alone cannot supply.

The fixed family split is **120 train / 30 validation / 50 test**. Template groups and recorded overlap links remain within a split. The 24 original human-pilot families are reserved for training. Semantic near-duplicate grouping has not been exhaustively validated.

Dataset structure and annotation conventions are documented in [the schema](docs/data_schema.md), [annotation guide](docs/annotation_guide.md), and [split manifest](data/splits.json). Source `preference_labels` remain null: judgments are stored separately with their provenance.

## Study process and evidence sources

The project proceeded through several distinct experiments. Their labels and conclusions must not be combined as if they came from one validated benchmark.

| Stage | Supervision or evaluation source | What it establishes |
| --- | --- | --- |
| Rule-based proof of concept | Synthetic familiar→A, respectful→B targets | The training/evaluation pipeline runs; agreement with imposed rules |
| Original human pilot | Varun's 96 choices and 288 ratings on 24 training families | A small human-grounded diagnostic and annotation feasibility check |
| Automated-judge pilots | Local Qwen4B and hosted GPT-4.1, compared with the human pilot | Judge/reference disagreement and candidate-order sensitivity |
| Full exploratory experiment | 800 GPT-4.1 preference targets | Generalization to the same judge's preferences on held-out families |
| Generation check | Qwen3-0.6B pools, evaluated separately by GPT-4.1 | Operational diagnostics and AI-only quality ratings |
| Late human follow-up | 209 direct A/B judgments and 627 candidate ratings | Saved-model evaluation and human-only training on the available human subset |

### Why automated supervision was used

The full human annotation plan was not completed. Both automated judges failed the original screening protocol, which required exact preferred-set agreement, agreement on non-all-three-tie cases, three-way tie recall, and order consistency.

The team subsequently interpreted human tie sets as **acceptable alternatives**, rather than equally preferred alternatives. Under a separately documented post-hoc analysis, GPT-4.1's selected responses were all human-endorsed in **32/36 informative contexts (88.9%)**, versus **30/36 for always choosing B**. The other 60 contexts endorsed all three candidates and could not distinguish among valid nonempty choices.

Full labeling then proceeded under an explicitly revised exploratory weak-supervision protocol. This did **not** retroactively make either judge pass the original screen. See [judge screening](docs/hosted_judge_progress.md), [acceptability reanalysis](docs/acceptability_progress.md), and [the completion protocol](configs/completion_protocol.json).

### What human labels are available

Human annotation was completed in consecutive batches on the same original 200-family dataset: Varun's F001–F024 pilot (24 complete families; 96 contexts), the F025–F054 first-pass preference CSV (30 complete families; 120 contexts), and the later F055–F106 export plus one context of F107 (52 complete and one partial family; 209 contexts). **Combined coverage is 106 complete families and one partial family, totaling 425 distinct reviewed contexts across 107 family IDs.** The earlier F025–F054 CSV is verified (SHA-256 `09414a49eb8b6984fe684c7b145ee75843b2`) but contains best-of-three preferences, not directly recorded A/B votes or candidate ratings. It also has 24 single-winner rows whose reason says "Equally preferred"; those require clarification. The newer 209-context export supersedes an earlier 110-context subset, not the distinct F025–F054 batch. **Direct-human model training and evaluation still use only the 209 directly elicited A/B judgments**; totals from unlike label formats are not silently pooled. See [the annotation continuity note](docs/human_annotation_continuity.md).

For the direct A/B experiment, the new export contributes **27 complete training families**, **7 complete validation families**, and **18 complete test families plus one partially labeled test family**. Varun's three-way acceptable sets are not converted into additional direct pairwise training votes.

One F069 training context has an unresolved discrepancy between the three-way and direct A/B answers. The primary human run excludes that context; a sensitivity run retains the recorded direct answer. The export uses account ID `devarchith`; it does not independently establish the paid annotator's identity or independence. There is no overlapping double review from which to estimate inter-rater agreement.

## Methodology

### Matched models

All learned rankers score a context–response pair with a linear function. Within each matched B2/M1/M2 comparison, training examples and feature representation are shared. The original full representation uses:

- Separate character 2–5-gram TF-IDF features for contexts and responses.
- Hashed interactions between response tokens and scenario tokens, audience categories, and relationship descriptions.
- Vocabulary and IDF fitted on training data only. Candidate IDs, judgment values and intended register tags are not features.

| System | Definition |
| --- | --- |
| B0 | First sampled generated response; used only in the generation experiment |
| B1 | Fixed lexical heuristic based on observed address/formality terms and relationship |
| B2 | Pairwise logistic preference loss with L2 regularization |
| M1 | B2 plus a reversal-margin loss on eligible families |
| M2 | M1 plus a Huber penalty on original/paraphrase score-gap changes |

M2 is designed to separate useful sensitivity to relationship changes from unwanted sensitivity to paraphrasing. The comparison of interest is **M2 versus M1**, rather than attributing every improvement over B2 to invariance.

Loss components are averaged over their applicable examples. Optimization uses analytic gradients and L-BFGS, with nonconvergence treated as an error. The fixed grid contains 2 B2, 4 M1 and 8 M2 configurations: L2 weight in `{0.001, 0.01}`, reversal and invariance weights in `{0.1, 1}`, and margin `1` where applicable.

Selection uses validation SC, then JRA, then strict-context agreement, then the first grid entry. An explicitly configured fallback exists for exploratory AI-label runs with insufficient reversal support, but **was not needed in the reported full experiment**. Human follow-up experiments retain the original grid and splits; they are exploratory because preliminary human test scores had already been inspected.

### Evaluation

- **Joint reversal accuracy (JRA):** both original relationship contexts must be correct on a family whose labels support a strict A/B reversal.
- **Selective consistency (SC):** both original choices and both paraphrase choices must be correct on an SC-eligible family.
- **Strict-context agreement:** accuracy over all observed strict A/B labels, including contexts outside eligible reversal families.

Ties, `none`, and unknown pair orderings are excluded from binary preference supervision. Missing human contexts are not imputed. Score ties count as failures on strict targets.

JRA and SC can have different eligible populations, so every score includes its denominator. Paired comparisons use exact McNemar tests and 10,000 family-bootstrap resamples. Degenerate empirical intervals at zero do not establish population equivalence. Details are in [the modeling workflow](docs/modeling.md).

### Generation and reranking

The secondary experiment uses the official **Qwen3-0.6B Q8_0 GGUF**, with a pinned revision and recorded weight hash, through llama.cpp/Metal in non-thinking mode. This quantized runtime differs from the proposal's Transformers setup.

After a six-sample training-family feasibility check, the fixed 30-family test subset supplies **60 contexts and 180 candidates**: three seeded samples per context, capped at 64 new tokens. B0 takes the first sample; M1 and M2 select from the identical cached pools. Poor, empty, and truncated outputs are not filtered by perceived quality.

A separate GPT-4.1 prompt rates appropriateness, fidelity, and naturalness on 1–5 scales with system names hidden. Identical selected texts within a context share ratings. These are **AI opinions**, using the same checkpoint as the weak-target judge; they are not independent human validation.

## Results and interpretation

### Original AI-target test evaluation

These scores measure agreement with GPT-4.1 labels.

| Model | JRA | SC | Strict-context agreement |
| --- | --- | --- | --- |
| B1 | 18/21 (85.7%) | 12/13 (92.3%) | 101/129 (78.3%) |
| B2 | 15/21 (71.4%) | 9/13 (69.2%) | 108/129 (83.7%) |
| M1 | 16/21 (76.2%) | 9/13 (69.2%) | 113/129 (87.6%) |
| M2 | 16/21 (76.2%) | 9/13 (69.2%) | 113/129 (87.6%) |

M2 added no observed SC improvement over M1. The lexical baseline was stronger on both conditional family-level metrics, despite lower strict-context agreement. [Full aggregate results](results/exploratory/summary.json).

### Late direct-human test evaluation

All rows below use the same available human subset: 65 strict contexts and 11 families eligible for both JRA and SC.

| Training/source | Model | JRA | SC | Strict-context agreement |
| --- | --- | --- | --- | --- |
| Fixed lexical rule | B1 | 7/11 | 7/11 | 35/65 |
| Saved AI-trained | B2 | 4/11 | 4/11 | 43/65 |
| Saved AI-trained | M1 | 5/11 | 5/11 | 44/65 |
| Saved AI-trained | M2 | 5/11 | 5/11 | 43/65 |
| Human-only primary | B2 | 1/11 | 0/11 | 37/65 |
| Human-only primary | M1 | 1/11 | 0/11 | 37/65 |
| Human-only primary | M2 | 1/11 | 0/11 | 37/65 |

Retaining the disputed F069 vote changes human-trained M2 to **1/11 SC and 38/65 strict agreement**, while M1 remains at 0/11 SC. This annotation-sensitive difference does not establish an invariance benefit. Always selecting A matches 38/65 strict human targets; always selecting B matches 27/65.

The small human-only fits generalize poorly on this subset. Their training coverage differs substantially from the AI-trained models, so this is not a causal comparison of human versus AI label quality. Likewise, the AI-label and human-label tables have different targets and eligible populations; their percentages should not be subtracted as a controlled performance drop. [Detailed human analysis](Report/human_followup.md) · [Aggregate results](results/human_followup/summary.json).

### Exploratory feature ablation

All three feature sets were tested with the same direct human data, F069 exclusion, splits and validation grid. All nine selected models are reported after 42 fits; no variant was promoted to a new primary system based on test scores.

| Features | B2 strict agreement | M1/M2 strict agreement | SC for B2/M1/M2 |
| --- | --- | --- | --- |
| Response only | 35/65 | 35/65 each | 0/11 each |
| Response + audience interactions | **49/65** | **47/65 each** | **7/11 each** |
| Full original representation | 37/65 | 37/65 each | 0/11 each |

The import, blinded reviewer UI, coverage, grouped splits, backup/restore and fixed-pair freeze-gate software are implemented. Reviewer 1 covers 800 contexts; independent Reviewer 2 covers 416. Varun supplied 96 pilot preference judgments and 288 ratings; Devarchith supplied 120 additional first-pass preferences, including validation/test contexts. His ratings and direct pairs and a second review remain outstanding. The actual dataset remains unfrozen pending genuine annotations, independence evidence, required adjudications and documented fixed-pair mapping approval.

The full-feature control reproduced its earlier results and weights exactly. The observed gain is exploratory: test results were previously inspected, validation has only three SC-eligible families, and removing interactions changes normalization and hash collisions as well as information access. [Detailed ablation and diagnostics](Report/feature_ablation.md) · [Aggregate results](results/feature_ablation/summary.json).

### Generation result

**61/180 candidates hit the token cap.** AI quality means were approximately **1.2–1.4 out of 5**, and the paired intervals showed no clear improvement from reranking. Poor candidate pools limited the selection task. These results do not establish a human-rated quality benefit.

## Quick start

Ranking is CPU-capable. Use Python **3.9+** and, for the full test suite's annotation-interface checks, **Node.js 18+**. The commands below assume a Unix-style shell and run from the repository root.

```bash
git clone https://github.com/FahimIslam731/HindiPRAG.git
cd HindiPRAG
git checkout report
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements-modeling.txt

python3 scripts/validate_release.py
python3 -m hindiprag --help
python3 -B -m unittest discover -s tests -v
```

See [the modeling workflow](docs/modeling.md) for commands, assumptions, tests and remaining dependencies. The final training command requires a genuine frozen release; the available human labels remain single-reviewer and incomplete. Both a separately labeled rule-based proof of concept and an exploratory human-pilot cross-validation have run; neither is a final held-out human evaluation. Actual Qwen generation was subsequently completed and is described in the exploratory report. The optional sentiment ablation still needs labels and implementation.

This is a three-candidate analysis within the training-only pilot. It is different from the late direct-A/B follow-up.

### 4. Reproduce the late human experiments with authorized private data

First restore the cached AI artifacts as above: the follow-up evaluates the saved models as well as fitting new human-only models. Then, with the newer private export supplied locally:

```bash
python3 -m hindiprag.human_followup \
  --export HindiPRAG_completed_reviews_devarchith_209_contexts \
  --output runs/reproduced-human-followup
```

This runs saved-model evaluation, primary human-only training, and the F069 sensitivity experiment. The private export is **not in the repository or public archive**; without it, readers can inspect public aggregate results but cannot independently rerun this part. Individual votes and predictions remain in ignored `runs/` directories. The script does not merge the older overlapping export or infer missing labels.

To reproduce the feature ablation, first ensure `runs/human-followup-2026-12-08/human_primary` exists as the unchanged full-feature control. If necessary, run the human-follow-up command above with `--output runs/human-followup-2026-12-08` to create it, then:

```bash
python3 -m hindiprag.ablation \
  --export HindiPRAG_completed_reviews_devarchith_209_contexts \
  --output runs/reproduced-feature-ablation
```

The [ablation protocol](configs/feature_ablation.json) fixes the variants and selection policy. Per-context outputs remain private; only aggregates are published.

To reproduce grouped nested evaluation, block controls and learning curves (private direct-label export required; no API calls):

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m hindiprag.robustness \
  --export HindiPRAG_completed_reviews_devarchith_209_contexts \
  --output runs/robustness-reproduced
python3 scripts/verify_robustness.py \
  --export HindiPRAG_completed_reviews_devarchith_209_contexts \
  --root runs/robustness-reproduced
```

To regenerate the aggregate tables and learning-curve figure, install `requirements-analysis.txt`, then run `python3 scripts/report_robustness.py --root runs/robustness-reproduced`. The plotting dependency is optional for training and verification.

To reproduce the mechanism controls, repeated objectives and both annotation sensitivities:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m hindiprag.mechanism \
  --export HindiPRAG_completed_reviews_devarchith_209_contexts \
  --output runs/mechanism-reproduced
python3 scripts/verify_mechanism.py \
  --export HindiPRAG_completed_reviews_devarchith_209_contexts \
  --root runs/mechanism-reproduced
python3 scripts/report_mechanism.py --root runs/mechanism-reproduced
```

See [the mechanism protocol](configs/mechanism.json) and [aggregate results](results/mechanism/summary.json). The separate report includes PDF-rendering instructions. Original split assignments are preserved in sensitivity analyses; complete-only removes the partial family without redistributing other families. No new labeling or paid inference is required.


The [fixed robustness protocol](configs/robustness.json) records folds, seeds, model comparisons and selection rules. Original held-out results are preserved. [Aggregate results](results/robustness/summary.json) and [learning curves](results/robustness/learning_curves.png) are public; annotations and per-family predictions remain private. Without the private export, readers can inspect aggregates and run software tests but cannot independently retrain the human-supervised experiments.


### 5. Rerun inference or build reports

Fresh judge inference requires an authorized endpoint and API key; hosted execution incurs costs. The recorded hosted configuration is [judge-openai.json](configs/judge-openai.json). `OPENAI_API_KEY` must be in the process environment—CLI commands do not automatically load `.env.local`. Never commit credentials or private reviewer exports.

The ordinary `judge-expand` command still rejects the failed original screening. The full historical run used the explicitly declared exploratory expansion in `hindiprag/exploratory.py`. Similarly, ordinary `train`/`evaluate` require a genuine human `FROZEN` release; exploratory AI and partial-human datasets do not bypass that requirement.

Fresh generation requires the pinned model weights and the appropriate runtime. Cached generation is already sufficient to inspect the reported selections and ratings. See [the final handoff](docs/final_handoff.md) for generation setup, programmatic judging entry points and report-build commands; see [the modeling guide](docs/modeling.md) for the original human-release workflow. The current course-report source is [ecs282_report.tex](Report/ecs282_report.tex), with its bibliography and ACL template alongside it.

## Drawbacks and unfinished original-proposal work

- **Limited human validation:** 106 original families have four reviewed contexts and F107 has one, across consecutive batches, but only the later 209-context batch includes direct A/B votes usable in the reported human ranking experiments. The earlier 120-context batch has unresolved preference rationales; an independently double-reviewed benchmark was not completed.
- **Reviewer provenance and disagreement:** account identity does not prove who annotated or their independence. F069 remains unresolved. No inter-rater agreement is claimed from disjoint reviewer coverage.
- **Post-hoc decisions:** the acceptability reinterpretation followed failed judge screens, and the late training followed preliminary test inspection. Both are explicitly exploratory.
- **AI evaluator bias:** the same GPT-4.1 checkpoint supplied weak targets and generation ratings. Its pilot choices also changed in 3/24 order checks.
- **Small, selected denominators:** SC uses 13 AI-labeled or 11 human-labeled test families, not all 50 test families. Bootstrap intervals do not address label bias or incomplete semantic grouping.
- **Restricted task:** authored English scenarios and Romanized alternatives are narrower than real multilingual conversation. Explicit register markers may favor the lexical baseline. The hashed features can collide.
- **Generation quality:** quantized Qwen3-0.6B produced poor and often truncated responses. No independent human generation-rating study was completed.
- **Scope omissions:** the supporting sentiment classifier/ablation lacks labels and was omitted. Slides were excluded from this work at the team's request.

The implementation and available experiments are complete within this reduced scope. The findings do not show that invariance methods never help, that human supervision is inferior, or that the models achieve general Hindi social competence.

## Repository guide

| Path | Purpose |
| --- | --- |
| [Proposal/](Proposal/) | Original research proposal and references |
| [data/](data/) | Authored families, fixed grouped splits and generation subset |
| [pilot/](pilot/) | Original pilot material, available Varun labels and issue tracking |
| [hindiprag/](hindiprag/) | Features, objectives, evaluation, judge adapters and experiment entry points |
| [configs/](configs/) | Hyperparameters, model identities and exploratory protocols |
| [scripts/](scripts/) | Annotation validation, report generation and artifact tooling |
| [web/annotation/](web/annotation/) | Reviewer-interface source; not a source of completed human labels |
| [tests/](tests/) | Objective, metric, data, caching and workflow tests |
| [results/](results/) | Published experimental outputs and aggregate human results |
| [Report/](Report/) | Current course report, historical report and human follow-up |
| [artifacts/](artifacts/) | Original exploratory reproduction archive and checksum |
| [docs/](docs/) | Detailed methods, annotation protocols and handoff instructions |
| [PROGRESS.md](PROGRESS.md) | Previous README, preserved as development history |

Team: **Varun, Devarchith Parashara Batchu, and Fahim Abrar Islam**. The [work split](work_split.md) records planned responsibilities; it is not a claim that every proposed review or presentation task was completed.
