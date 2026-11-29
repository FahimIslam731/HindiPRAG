# HindiPRAG — progress presentation text

**12 slides · target speaking time: 11 minutes · progress snapshot: November 18, 2026**

Planned presentation: December 4, 2026. Sign-up deadline: November 20. Slide-link submission deadline: November 22, EOD, regardless of presentation date. December 4 is the team's intended date; this document does not confirm a sign-up.

Paste only **On-slide text** onto each slide. **Speaker notes** are talking points for delivery, not additional slide content. Suggested presenters: Varun for slides 1–5 and Devarchitch for slides 6–12; Fahim supports preparation remotely. Rehearse the examples and transitions to meet the timing below.

The reference deck, `282 Slides.pptx`, informed the example → question → method → evidence → takeaway structure. It has 14 slides; this draft follows the course's stricter 10–12-slide limit without separate section-divider or thank-you slides.

---

## Slide 1 — HindiPRAG

**Time: 0:25 · Presenter: Varun**

### On-slide text

**HindiPRAG**

**Choosing socially appropriate Hindi–Hinglish responses**

Varun · Devarchitch · Fahim

Project progress presentation · December 4, 2026

Progress snapshot: November 18 — dataset draft and audit completed; modeling planned.

### Speaker notes

Our project asks how a system should choose a Hindi or Hinglish response when the facts stay the same but the social relationship changes. We have drafted 200 scenario families and reviewed their structure and experimental controls. Today we explain the proposed comparison, what the dataset audit revealed, and what remains before we can report model performance.

---

## Slide 2 — The same answer can require a different register

**Time: 0:55 · Presenter: Varun**

### On-slide text

**Same intention:** promise to send the notes tomorrow.

| Addressee | Illustrative response |
| --- | --- |
| Close friend | “Haan yaar, kal notes bhej dunga.” |
| Instructor | “Ji, main kal aapko notes bhej dunga.” |

Both communicate: **“I will send the notes tomorrow.”**

- Register means the level and style of formality appropriate to a situation.
- Preserve meaning while adapting to the relationship.
- Extra slang does not automatically make a response more natural.

*Illustrative preferences; human reviewers determine the actual labels.*

### Speaker notes

Someone who does not speak Hindi can still see the distinction: both sentences make the same commitment, but the forms of address and tone differ. A response can be factually correct while sounding awkward for its recipient. We are studying that choice at the full-sentence level. We also avoid assuming that every friend wants slang or every instructor wants highly formal language. Those are judgments for Hindi-proficient reviewers, and some examples may legitimately be ties.

---

## Slide 3 — Change with the relationship; stay stable under paraphrasing

**Time: 0:50 · Presenter: Varun**

### On-slide text

**Research question**

Does explicitly linking relationship changes and meaning-preserving paraphrases improve response selection?

| Input change | Desired behavior |
| --- | --- |
| Friend → instructor; facts fixed | Change the preferred register when reviewers support it |
| Same relationship and facts; different wording | Keep the preferred response stable |

**Hypothesis:** adding paraphrase consistency improves performance beyond reversal-margin training alone.

### Speaker notes

There are two different demands here. A meaningful change in the relationship may require a different answer style. An irrelevant rewrite should not change the preference. We want to test both together. A model that always picks the same response may be stable but socially insensitive; a model that changes with every rewrite may be sensitive but unreliable. Our hypothesis concerns whether explicit paraphrase consistency helps balance these demands. It remains untested in our current progress snapshot.

---

## Slide 4 — One family connects four contexts to the same response pair

**Time: 1:00 · Presenter: Varun**

### On-slide text

**Example: sending today's notes by 8 PM**

| Context | Meaning-preserving paraphrase |
| --- | --- |
| Your close friend asks for today's notes by 8 PM. | A close friend requests that you send today's notes no later than 8 PM. |
| Your instructor asks for today's notes by 8 PM. | Your instructor requests that you send today's notes no later than 8 PM. |

**Same two candidates in all four conditions:**

- Familiar: “Haan yaar, aaj 8 baje tak notes bhej dunga.”
- Respectful: “Ji, main aaj 8 baje tak notes bhej dunga.”

**Control:** hold intent, facts, and candidates fixed.

*Illustration of the intended design, not a validated workbook row.*

### Speaker notes

We call this linked set a scenario family. It has two relationship conditions and one paraphrase of each. Notice that the deadline and the commitment are unchanged in all four conditions. We also reuse the exact same two responses throughout the family. This lets us attribute a preference change to the relationship rather than a changed deadline or topic. The examples on this slide illustrate the target structure; they do not claim that the corresponding human preferences have already been established.

---

## Slide 5 — Current progress: 200 draft families, not yet a validated benchmark

**Time: 0:55 · Presenter: Varun**

### On-slide text

**Completed**

- 200 draft scenario families with unique IDs.
- 14 populated fields per family; no missing cells.
- English scenario descriptions and Romanized Hindi/Hinglish candidates.
- Structural checks and a content audit across all 200 families.

**Still pending**

- Dataset repairs, a designated 24-family pilot, and independent preference labels.
- Grouped train/validation/test splits and model implementation.

**All 200 families remain marked `pending_human_review`.**

### Speaker notes

The completed artifact is an authoring workbook, not a finished benchmark. Its one-row-per-family layout is usable, and the required existing cells are populated. However, completeness alone does not establish semantic quality. We have reviewed all rows and documented repairs. The draft also currently has English instructions rather than the explicit Hindi or Hinglish dialogue utterance described in our proposal. We must resolve that input format before freezing the data. Devarchitch will now explain the model comparison and the audit findings that affect it.

---

## Slide 6 — Proposed contribution: a controlled comparison of three objectives

**Time: 1:00 · Presenter: Devarchitch**

### On-slide text

**Planned rankers — same data, features, and candidate pairs**

| Model | Training objective |
| --- | --- |
| B2: independent preference ranker | Learn each human preference separately |
| M1: reversal-margin ranker | B2 + enforce preference margins across relationship changes |
| M2: paraphrase-consistent ranker | M1 + penalize score-gap changes under paraphrases |

**Main comparison: M2 vs. M1 isolates the added invariance penalty.**

Additional baseline: B1, a simple relationship-to-register rule.

*Method design completed; implementation and experiments pending.*

### Speaker notes

Our contribution is the design of a controlled Hindi response-selection study. We are not claiming that Hinglish, preference learning, or cross-context learning is new. B2 treats preferences independently. M1 adds explicit pressure for a sufficiently strong reversal between relationship conditions. M2 adds consistency across irrelevant rewrites. Comparing M2 only against B2 would mix two changes together, so the main comparison is M2 against M1. All three will see the same training examples and features, with hyperparameters selected using validation data only.

---

## Slide 7 — A lightweight score makes the comparison CPU-feasible

**Time: 1:05 · Presenter: Devarchitch**

### On-slide text

**Planned scoring model**

\[
s_w(c,y)=w^\top\phi(c,y)
\]

- Features: character n-grams plus relationship/style × response-form interactions.
- Preference loss: score the human-preferred sentence above its alternative.

\[
L_{M2}=L_{preference}+\lambda L_{reversal}+\mu L_{invariance}+\rho\lVert w\rVert^2
\]

**Invariance:** keep the familiar-minus-respectful score gap similar before and after paraphrasing.

Linear ranker; no LLM fine-tuning required.

### Speaker notes

Here c is the context and y is a candidate response. The feature vector includes character patterns and interactions between relationship indicators and response features such as forms of address. These interactions matter because a context-only additive score would cancel when comparing two responses to the same context. The preference term uses pairwise logistic loss. The reversal term encourages margins in opposite directions for validated relationship changes. The invariance term uses a Huber penalty on changes in the candidate score gap. We aim for CPU-capable training, but we have not yet measured runtime or memory.

---

## Slide 8 — Audit result: complete rows can still contain invalid controls

**Time: 1:00 · Presenter: Devarchitch**

### On-slide text

**Observed in the current draft**

| Finding | Why it matters |
| --- | --- |
| 26/200 families repeat the same text in all four context fields | These families do not test paraphrase robustness |
| 52/400 paraphrase fields copy their original context exactly | The invariance penalty is trivially zero on these pairs |
| 200 distinct template-group IDs for 200 families | Near-duplicates are not yet grouped for splitting |
| F130/F158 repeat the scholarship-deadline scenario | They could leak across partitions without regrouping |

**Takeaway: filled cells are not evidence of a valid controlled dataset.**

*Dataset-audit findings, not model-performance results.*

### Speaker notes

The two copied-context counts describe the same issue, not two independent sets of errors. In the final 26 families, each original context and its paraphrase are identical, giving 52 copied paraphrase fields. Separate relationship metadata can still distinguish friend from instructor, but there is no actual wording variation to test. We also found a unique template-group ID for every row despite repeated scenarios. We have not created a split yet, so this is a leakage risk we can address before training rather than evidence of an already contaminated experiment.

---

## Slide 9 — Audit result: changing the topic can imitate register alignment

**Time: 1:00 · Presenter: Devarchitch**

### On-slide text

**F166: the underlying situation changes**

| Familiar condition | Respectful condition |
| --- | --- |
| Ask a friend for another café because the first is closed | Ask a receptionist for another meeting room because the reserved room is unavailable |
| Candidate A discusses a café | Candidate B discusses a room |

**Problem:** topic matching could produce the expected preference reversal.

**Repair:** use the same situation and meaning-matched candidates in both contexts.

Other concrete checks:

- F031: photo-privacy scenario has an unrelated meeting-time candidate C.
- F025: paraphrases omit the actual room-number correction.

### Speaker notes

This is the most important qualitative lesson from the review. If one response mentions a café and the other a meeting room, a system could choose correctly without learning anything about social register. The same concern applies when one candidate adds a new promise, fact, or task. We also found an apparently misplaced alternative response in F031 and paraphrases that omit essential facts. These findings justify revising the data before labeling. The audit identifies problems with the measurement setup; it does not yet tell us which ranker performs better.

---

## Slide 10 — Planned evaluation checks adaptation and stability together

**Time: 1:05 · Presenter: Devarchitch**

### On-slide text

**Target split: 120 train / 30 validation / 50 test families**

Group near-duplicate scenarios before splitting; keep the 24-family pilot in training.

| Metric | A family succeeds when… |
| --- | --- |
| Joint reversal accuracy (JRA) | Both original relationship contexts receive the human-preferred response |
| Selective consistency (SC) | Both originals and both paraphrases receive the human-preferred response |

- Two independent Hindi-proficient reviewers for validation/test preferences.
- Report ties, exclusions, agreement, and eligible-family counts.
- Primary test: **M2 vs. M1 on SC**, with JRA checked for tradeoffs.
- Paired exact McNemar test and family-bootstrap 95% confidence intervals.

*Planned protocol; no model accuracy or significance results yet.*

### Speaker notes

JRA requires a model to get both sides of the validated reversal right. SC is stricter: it also requires correct choices on the two paraphrases. On a shared eligible set, a family that succeeds on SC must also succeed on JRA. We will compare models on the same eligible families and report the denominators, because ambiguous examples may reduce the usable test size. Bootstrap resampling will keep each family's linked examples together. With only about 50 test families, small improvements may remain inconclusive even if the average score increases.

---

## Slide 11 — Next: repair and validate before testing the hypothesis

**Time: 1:00 · Presenter: Devarchitch**

### On-slide text

**Varun → Devarchitch → Fahim**

1. **Repair the draft:** distinct paraphrases, fixed facts, and meaningful template groups.
2. **Finalize the task:** dialogue inputs and one fixed candidate pair per family; designate the Hinglish subset.
3. **Pilot and validate:** 24 training families, independent review, then freeze grouped splits.
4. **Implement and evaluate:** B1/B2/M1/M2, validation-only tuning, and held-out error analysis.

**Then:** test direct Qwen3-0.6B output versus M1/M2 reranking on shared cached response pools.

*Generation evaluation is secondary to the controlled selection study.*

### Speaker notes

The workbook currently has three response alternatives per row, while our proposed primary experiment is pairwise. We will choose A or C as the familiar alternative and keep that choice fixed against B across all four contexts, before collecting preferences. We also need to identify the intended Hinglish subset and settle the dialogue input format. Once the validated dataset is ready, Fahim will implement the ranking experiments. The later generation check targets 30 test families, two relationships, three systems, and two raters: 360 response-level ratings covering appropriateness, fidelity, and naturalness. That work has not yet been run.

---

## Slide 12 — Current takeaway and longer-term questions

**Time: 0:45 · Presenter: Devarchitch**

### On-slide text

**What we have established so far**

- A 200-family draft and a matched B2/M1/M2 experiment design.
- Audit evidence that copied paraphrases and changed facts threaten the intended comparison.
- A concrete repair and validation plan; the model hypothesis remains open.

**With more time**

- Test more social relationships, speakers, scripts, and regional variation.
- Expand held-out families and repeat experiments across seeds.
- Study generated responses and optional sentiment-feature ablations.

**Goal: adapt to meaningful context changes while remaining stable under irrelevant rewrites.**

### Speaker notes

Our current takeaway is methodological: constructing the examples carefully is necessary to interpret any apparent improvement. We have not established that the proposed regularizer works. The next milestone is a validated dataset and the matched comparison. With more time, we would broaden coverage and test whether gains transfer to generated dialogue. A negative or uncertain result would still answer the research question if the controls and uncertainty estimates are sound.

---

## Preparation notes — not additional slides

- **Timing:** 25 + 55 + 50 + 60 + 55 + 60 + 65 + 60 + 60 + 65 + 60 + 45 = **660 seconds / 11 minutes**. These are rehearsal budgets, not measured delivery times. Practice with the examples and equations; keep the full delivery between 10 and 12 minutes.
- **Status language:** retain “planned” on method/evaluation slides until implementation and saved results exist. Do not describe the 200 rows as human-validated, the pilot as completed, or dataset repairs as finished.
- **Evidence:** slides 5, 8, and 9 use the local workbook and `dataset_review.md`; slides 3, 4, 6, 7, 10, and 11 describe the proposal's intended experiment, with illustrative examples explicitly labeled.
- **Presentation date versus evidence date:** December 4 is the planned delivery date; November 18 is the progress cutoff. If results become available before the November 22 slide submission, replace existing progress slides while preserving the 12-slide limit and update the snapshot date. Later results can be included in the final report as the course permits.
- **Names:** first names follow the supplied team list. Confirm full names and Devarchitch's preferred spelling before submission; the proposal uses “Devarchith.”
- **Visual layout:** use two-column comparisons on slides 2, 4, and 9; a three-row comparison on slide 6; large audit counts on slide 8; and a four-step timeline on slide 11. Avoid a fabricated model-results chart.
- **Sources and claims:** this deck makes no literature-priority claim. Add verified paper citations if expanding the related-work discussion; bibliography entries alone have not been independently checked here.
