# Automated judging experiment

This is an alternative supervision experiment, not a completed human-validated benchmark. AI answers never enter the human annotation files or the `FROZEN` release workflow. The existing single-reviewer pilot is used to screen the judge, not shown in its prompts.

## Protocol

`configs/judge.json` records the endpoint, model identity, local weight hash, runtime, seed, decoding settings, and screening thresholds. The current local model is Qwen3-4B-Instruct-2507, bartowski Q4_K_M, served by llama.cpp b12921. Sources: [model distribution](https://huggingface.co/bartowski/Qwen_Qwen3-4B-Instruct-2507-GGUF), [runtime releases](https://github.com/ggml-org/llama.cpp/releases).

The judge sees the relationship, English scenario, and three Romanized Hindi/Hinglish responses. Candidate identifiers are replaced with randomly ordered X1/X2/X3; style tags and human answers are withheld. The rubric prioritizes meaning and factual correctness, then social appropriateness and naturalness. It permits ties, no suitable response, and uncertainty; it does not require a register reversal.

The pilot uses all 96 contexts from F001–F024. A balanced subset of 24 contexts is also judged with reversed candidate order. Thresholds were fixed before this run:

| Check | Minimum |
| --- | --- |
| Exact preferred-set agreement with the human reviewer | 60% |
| Exact preferred-set agreement on the 36 non-all-three-tie contexts | 60% |
| Recall of the 60 human all-three ties | 50% |
| Preferred-set consistency after reversing candidate order | 80% |

All four checks must pass before the workflow expands labeling. These are operational screening rules, not validated certification thresholds. Failure establishes disagreement with this reference under this rubric, not that either the model or the sole reviewer is objectively wrong. A stronger judge would require its own recorded pilot; thresholds should not be lowered after seeing results.

## Running

From the repository root, start a compatible local chat-completions endpoint and use:

```bash
python3 -m hindiprag judge-pilot --config configs/judge.json --output runs/judge-new/pilot
python3 -m hindiprag judge-expand --pilot runs/judge-new/pilot --output runs/judge-new/labels
python3 -m hindiprag judge-experiment --labels runs/judge-new/labels --output runs/judge-new/experiment
```

The second command refuses a failed pilot. Pilot and expansion requests are checkpointed individually and can resume with the same arguments and protocol. Raw responses, normalized judgments, hashes, timing and model configuration are saved. Invalid/truncated responses stop the run rather than becoming labels. Experiment training refuses to overwrite an existing run.

A hosted chat-completions-compatible endpoint can instead be configured with `base_url`, `model`, `model_identity`, and `api_key_env`. The last field names a local environment variable; never put a credential value in the configuration or commit it. Hosted execution incurs provider charges and sends the included dataset texts to that provider. Remove local-only weight/runtime metadata when describing a hosted model. Compatibility must be checked because endpoints vary in support for JSON response format and seed parameters.

## Downstream analysis

Expansion produces 800 AI judgments (200 families × four contexts), reusing the 96 pilot judgments and adding 704. The existing 120/30/50 grouped train/validation/test split is preserved; all human pilot families remain in training. The experiment fixes A versus B in its configuration before judging. This is a policy for this exploratory experiment, not approval of the project's final human pair policy.

Preferred sets imply pairwise outcomes only where logically justified. A sole C winner does not order A against B, so that pair remains unknown. Ties are retained and are not treated as strict training preferences. JRA/SC eligibility is derived from AI judgments and explicitly labeled as such. If there are no reversal-eligible training families or no SC-eligible validation families, the matched B2/M1/M2 run stops with an explicit insufficiency result.

For eligible data, the pipeline fits B2, M1 and M2, selects settings on validation only, and evaluates against the same judge's test labels alongside B1. Reports describe **agreement with the automated judge**, not human preference accuracy. Both supervision and evaluation use this judge, so the experiment measures imitation of its preferences. The 24-family convenience pilot, one reviewer, limited order audit, and possible shared model-family biases limit generalization. No automated score replaces the proposed human evaluation of generated responses.

## Current execution

The December 2 run is stored under `runs/automated-judge-2026-12-02/pilot/`. All 120 requests completed. The judge failed all four screening checks, so expansion was blocked. See [the results and decision](automated_judge_progress.md). Raw responses, `summary.md`, and `pilot_results.json` stay in ignored `runs/`.

The subsequent hosted GPT-4.1 pilot also completed all 120 requests. It passed non-all-three-tie agreement and order consistency, but failed overall agreement and three-way tie recall. See [the hosted comparison and decision](hosted_judge_progress.md).

A subsequent user-directed reinterpretation treats ties as acceptable alternatives. See [the separate post-hoc acceptability analysis](acceptability_progress.md); it does not overwrite this original screening result.
