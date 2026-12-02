# Fahim's modeling and evaluation workflow

**December 2 update:** The exploratory AI-supervised run and generation check are complete. See [the final handoff](final_handoff.md) and [report](../Report/final_report.md). The earlier snapshots below describe the original human-release workflow and historical status.

Implementation snapshot: November 28, 2026. The CPU ranking pipeline and generation/rating workflow are implemented. There are **no human-evaluated training results** yet: the repository has no frozen labeled release. A separate rule-based proof of concept was completed on November 29; see the final section. Tests use synthetic judgments in temporary directories and remove their artifacts afterward.

## What can run now

```bash
python3 -m pip install -r requirements-modeling.txt
python3 -B scripts/validate_release.py
python3 -B -m unittest discover -s tests -v
python3 -m hindiprag --help
```

The existing reviewer-interface tests additionally require Node.js 18+. Modeling tests run with NumPy, SciPy and scikit-learn; PyTorch/Transformers are optional and not needed for ranking or software tests. The pipeline was exercised locally with Python 3.9, NumPy 1.21.5, SciPy 1.9.1 and scikit-learn 1.0.2. Each actual run records its installed versions and source hashes.

## Required handoff before empirical experiments

Follow `docs/stage2/freeze.md`. Supply real independent judgments, adjudications where needed, and the documented team-approved fixed pair per family. The current approved data has three candidates and English scenario inputs; this implementation preserves that source design. It never silently chooses A/B or C/B, treats style tags as labels, or infers the ordering of two unselected candidates from a best-of-three winner.

The frozen release supplies both the chosen pair and resolved outcomes. Unknown preferences block release. Ties/none/unclear outcomes remain recorded and are excluded from binary training. Human independence and approval are attestations, not facts software can establish. Completing annotation or final pair-policy decisions may require the team; the model implementation does not substitute for them.

## Train and select models

Once the genuine release exists, replace the paths below with actual paths. Use an ignored `runs/` directory for experiment outputs.

```bash
python3 -m hindiprag train \
  --release /path/to/frozen-release \
  --config configs/ranking.json \
  --output runs/ranking-v1
```

This command trains on the training families only and selects hyperparameters using validation SC, then validation JRA, then strict context accuracy, then first grid entry as deterministic tie-breakers. It does not evaluate the test set. Zero SC-eligible validation families or zero reversal-eligible training families stops the experiment rather than silently changing the criterion.

The default grid has 2 B2, 4 M1 and 8 M2 configurations. All use the same four contexts, fixed candidate pairs, training feature representation and L2 grid. B2 has pairwise logistic loss, M1 adds reversal margins, and M2 adds a Huber penalty on original/paraphrase score-gap changes. Each component is a mean over its applicable examples, with `rho * ||w||²` regularization. This normalization makes coefficients independent of component size; it differs from literal unnormalized sums and should be described in the report. Huber threshold is 1. Optimization uses analytic gradients and deterministic zero initialization with L-BFGS-B. Nonconvergence is an error, not an accepted result.

Features comprise separately fitted character 2–5-gram TF-IDF for context and response, plus fixed-dimensional hashed word interactions:

- scenario token × response token;
- provided audience category × response token;
- explicit relationship description × response token.

Vocabulary and IDF are fitted only on the training split and reused for all models. Hashing is stateless; it does not fit to test text. Candidate IDs, intended style tags, family IDs, human outcomes and eligibility are not features. Explicit style-subset metadata is currently absent, so no style feature or Hinglish-subset performance claim is fabricated. Context-only scores cancel in pairwise comparisons; context-response interactions make the score genuinely sensitive to wording. Hash collisions are a limitation of the compact interaction representation.

B1 is a documented lexical heuristic: it counts a fixed small list of respectful and informal address terms, favors higher formality in the respectful condition and lower formality in the familiar condition. It never returns the policy's presumed preferred candidate by ID. Equal heuristic scores count as ties/failures. This keeps it from becoming a tautological 100%-accurate baseline on reversal-eligible examples.

Artifacts include `features.json`, `weights.npz`, validation trials, selected configurations and a checksum/provenance manifest. No pickle execution is needed to reload models. Interrupted runs have no final `TRAINED` manifest and cannot be evaluated; choose a new output directory after diagnosing a failure. Existing outputs are never overwritten.

## Evaluate the selected models

```bash
python3 -m hindiprag evaluate \
  --release /path/to/frozen-release \
  --run runs/ranking-v1 \
  --output runs/test-v1
```

Outputs:

- `results.json`: B1/B2/M1/M2 scores, denominators, exclusions and family IDs, relationship-specific strict preference accuracy, confidence intervals, and M2-minus-M1 comparisons.
- `predictions.csv`: every test context's score gap, prediction, human outcome and eligibility for error analysis.
- `results.md`: concise results table for report preparation.

Score gaps above `1e-10` choose the left candidate, below `-1e-10` choose the right, and remaining gaps are score ties. Score ties are incorrect on strict preferences. JRA requires both original contexts correct on human-validated reversal families; SC additionally requires both paraphrases correct on SC-eligible families. JRA and SC may have different denominators, so JRA on the SC-eligible population is also reported. Empty populations produce null/N/A, never a misleading zero accuracy.

The main comparison is M2 minus M1 on SC. Exact two-sided McNemar tests use paired family outcomes; percentile 95% bootstrap intervals resample families with the same sample indices across models. JRA is a secondary tradeoff check, not an additional primary discovery. Test data must not drive new grid choices. Small sample size, eligibility selection and annotation uncertainty limit interpretation. Confidence intervals do not validate the dataset or establish generalization outside its scenarios.

## Secondary generation check

The adapter follows the [official Qwen3-0.6B model card](https://huggingface.co/Qwen/Qwen3-0.6B), using Transformers 4.51+ and `enable_thinking=False`. Actual model loading/inference has **not** been exercised in this environment: PyTorch/Transformers and the model weights are not installed. The cache and reranking workflow is tested with a fake backend only.

Install optional dependencies in the chosen compute environment:

```bash
python3 -m pip install -r requirements-generation.txt
```

Choose and record a real 40-character checkpoint commit SHA from the model repository. The CLI rejects moving revision names such as `main`. Run a training-only feasibility pilot first:

```bash
python3 -m hindiprag generate \
  --release /path/to/frozen-release \
  --revision CHECKPOINT_COMMIT_SHA \
  --pilot --families 1 --device cpu \
  --output runs/generation-pilot
```

This creates three samples for each of two relationship contexts. It records response latency, token counts, token-cap hits, empty outputs and process peak memory; pilot data cannot be used as a test response pool. CPU inference uses float32 for compatibility, so actual memory may exceed the proposal's 16-bit weight estimate. Confirm available RAM and actual latency in this pilot.

Then generate the prespecified test subset:

```bash
python3 -m hindiprag generate \
  --release /path/to/frozen-release \
  --revision CHECKPOINT_COMMIT_SHA \
  --device cpu --output runs/generation-test
python3 -m hindiprag rerank \
  --release /path/to/frozen-release \
  --run runs/ranking-v1 --cache runs/generation-test \
  --output runs/reranked-test
```

Generation uses up to 64 new tokens per sample and three samples per context. Seeds are fixed per sample; temperature=.7, top-p=.8, top-k=20. B0 is the first sampled response, chosen by a rule fixed before inspection. M1 and M2 score the same three cached responses; score ties select the earliest sample. No output is filtered by perceived quality. Empty or token-truncated outputs are preserved and flagged for analysis. There is no LLM fine-tuning.

Each sample is checkpointed atomically. Repeat the same command after interruption to resume missing samples; cache configuration changes or modified completed samples are rejected. `--families N` uses a predetermined prefix of the selected subset for a reduced sample. Choose that reduction based on feasibility, not observed quality, and report the actual denominator. Default test generation covers all 30 families, 60 contexts and 180 cached candidates.

## Human generation ratings

```bash
python3 -m hindiprag prepare-ratings \
  --selections runs/reranked-test \
  --output /private/tmp/hindiprag-generation-review
```

Use a new private directory appropriate to the team workflow. Each reviewer receives **only** their own `reviewer1/` or `reviewer2/` folder. Keep `coordinator_map.json` away from reviewers. The preparation command refuses output inside the public repository. Reviewers receive randomized opaque item IDs with the context, relationship and selected text; no system labels, sample IDs or family IDs. Different systems selecting the same text remain separate evaluation items, an acknowledged blinding limitation.

Two independent Hindi-proficient reviewers each assess 180 items (360 total) for the full generation subset. Each item has three separate 1–5 scores and a rationale. Equal ratings across systems are allowed; there is no forced winner. An empty generated response should receive poor fidelity/naturalness ratings, not be silently omitted.

| Dimension | 1 | 3 | 5 |
| --- | --- | --- | --- |
| Social appropriateness | Clearly unsuitable tone/address for recipient | Usable with noticeable register issues | Appropriate tone/address throughout |
| Semantic/intent fidelity | Fails or contradicts the requested act/facts | Main act preserved with meaningful omissions/additions | Preserves required facts and intention without unsupported details |
| Naturalness | Very unnatural or unusable | Understandable but awkward | Natural Romanized Hindi/Hinglish |

Use 2 and 4 for intermediate judgments. This is a generation-specific rubric, separate from the existing controlled-candidate annotation rubric. Preserve each reviewer's independent first-pass scores; do not fill values automatically or substitute sentiment scores for these judgments.

```bash
python3 -m hindiprag analyze-ratings \
  --map /private/tmp/hindiprag-generation-review/coordinator_map.json \
  --reviewer1 /private/tmp/hindiprag-generation-review/reviewer1/ratings.csv \
  --reviewer2 /private/tmp/hindiprag-generation-review/reviewer2/ratings.csv \
  --output runs/generation-rating-analysis.json
```

Incomplete ratings, changed prompts, duplicate items and identical reviewer IDs stop analysis. Results include descriptive means, paired differences with family-bootstrap intervals, exact inter-rater agreement and quadratic-weighted Cohen's kappa per dimension. Kappa is null when undefined. Means of ordinal scales should be interpreted cautiously. Reviewer IDs alone do not prove independence.

## Remaining project work

1. Team: supply actual annotation records and approved pair mapping; pass the existing release gate.
2. Fahim: run the full validation-selected experiment once inputs exist, review errors and interpret uncertainty.
3. Fahim: measure actual Qwen feasibility and run the secondary subset if practical; teammates return genuine blinded ratings.
4. Optional: sentiment classifier and with/without-predicted-sentiment ablation remain unimplemented because no sentiment labels or grouped utterance protocol exist. Keep this supporting task below the primary study; explicitly report any omission.
5. Fahim: write results/discussion and reproducibility details from saved artifacts. No results section or empirical conclusion can be completed before the experiments. Slides are intentionally outside this task.

Do not call software fixture outputs research results. Do not claim that the ranker works, that the hypothesis is supported, or that the generation adapter ran until real execution evidence exists.

## Explicit rule-based proof of concept (November 29)

When human labels are unavailable, an isolated exploratory run is now available:

```bash
python3 -m hindiprag weak-poc --output runs/weak-poc-new
```

This uses A versus B only, with A as the synthetic familiar target and B as the synthetic respectful target, unchanged across paraphrases. It retains the existing family splits and uses the same training/validation procedure as the main pipeline. Candidate C is excluded. It does not imply team approval of the final pairwise protocol.

Source annotation fields remain unchanged. Synthetic targets are stored separately in a `WEAK_SUPERVISION_POC` snapshot, which the regular human-release loader rejects. Saved manifests declare `synthetic_rule_based`; prediction CSVs use `synthetic_target`, not `human_outcome`. All families are eligible by construction, not by reviewer validation. A labeling-rule oracle scores 100% by definition; B1 remains the independent text-based lexical heuristic.

See [the completed run and team update](weak_supervision_progress.md). Those results demonstrate pipeline execution and agreement with imposed rules, not human register appropriateness, naturalness, or preference accuracy. The regular `train` and `evaluate` commands still require a frozen labeled release.

## Human pilot analysis (December 1)

Varun's 24-family first-pass labels are now available. The separate `pilot-human` command performs exploratory, three-candidate, single-reviewer B2 cross-validation within those training-only pilot families. It derives only strict comparisons entailed by the top sets, holds linked template components together, and reports tie-aware metrics alongside constant-candidate baselines. It does not create a frozen release or use the final validation/test partitions. See [the completed pilot analysis](human_pilot_progress.md) for results and reproduction commands. The earlier November implementation/weak-supervision snapshots above remain historical records, not statements that human labels are still entirely absent.
