# Review of Varun's 200-family draft

Reviewed: 2026-11-16. Workbook: `HindiPRAG_200_Families_Intent_Diverse_GenZ.xlsx`, sheet `Scenario Pilot`.

**Verdict: keep the spreadsheet format, but revise the content before formal annotation or train/validation/test splitting.** The draft has the right overall layout and a useful range of situations. Several issues would otherwise make the experiment measure topic matching, extra information, or repeated templates instead of sensitivity to social relationships and stability under paraphrasing.

This review inspected all 200 rows and checked structure programmatically against the proposal and `work_split.md`. It is not independent Hindi-speaker validation, and the examples below are an actionable issue list rather than a complete linguistic adjudication. The workbook has not been edited.

## What already works

- One row per family is a suitable authoring format; JSONL conversion can happen later.
- Exactly 200 families, with unique, sequential IDs `F001`–`F200`.
- All 14 existing columns are populated for every family; no formula cells.
- The four context fields and candidate fields are explicitly linked within each row.
- All rows correctly say `pending_human_review`; intended register is not being presented as a validated preference.
- Responses are Romanized Hindi/Hinglish. No Devanagari appears, which is allowed by the proposal; both scripts need not occur unless the team wants to claim coverage of both.

Excel row numbers below include the header: **F031 is row 32**, for example.

## Fix before annotation

### 1. Replace the copied contexts/paraphrases in F175–F200

**Rows 176–201, columns F/G/I/J:** in each of these 26 families, all four context strings are identical. Thus 52 of the 400 supposed paraphrases are exact copies of their originals.

Different relationship metadata can still distinguish the familiar and respectful inputs if the loader includes it. However, identical original/paraphrase inputs make the invariance penalty trivially zero for these pairs and provide no meaningful paraphrase robustness test.

Write distinct paraphrases preserving every relevant fact, and make each relationship explicit or consistently supplied by metadata. Check for contradictions: F192's respectful-context text still says “Ask a friend,” while its respectful relationship is “party coordinator.”

### 2. Repair the wrong response in F031

**Row 32, M32 (`candidate_C_genz_hinglish`):** the family asks someone not to forward a group photo, but C says:

> Tu 6 bol raha hai, main 4. Chalo 5 baje lock karte hain?

That belongs to a meeting-time compromise such as F032. Replace it with a photo-privacy response. A draft for human review is: “Yaar, meri group photo aage forward mat karna, please.” Slang is not required to make an informal response valid.

### 3. Keep the situation and response meaning fixed across relationships

Both candidates must make sense as answers in **both** relationship contexts; only register should drive the preference change. These are concrete cases needing revision:

| Family / Excel row | Problem | Repair |
| --- | --- | --- |
| F072 / 73 | Familiar context asks whether a shared package arrived; respectful context introduces a delayed package. B explicitly mentions delay. | Keep ownership, delivery status, and the requested update the same. |
| F152 / 153 | Movie plans become an event schedule. A explicitly refers to a movie. | Use the same event and change only the addressee relationship. |
| F153 / 154 | Shared grocery list becomes an inventory process; A and B refer to different things. | Use one shared list and one trial duration throughout. |
| F159 / 160 | Board game becomes a workshop; B specifically asks to join the workshop. | Choose one activity for both contexts and candidates. |
| F166 / 167 | Closed café becomes an unavailable meeting room; A and B answer different situations. | Use either the café or the room consistently. |
| F168 / 169 | A asks someone to stand in your place; B asks permission to step away while keeping your place. | Make both candidates request the same action. |
| F169 / 170 | Trip plan becomes a project plan, and one addressee becomes a group. | Preserve the plan and audience size. |

Also review smaller candidate differences:

- **F025 / row 26:** B adds a request to update the location; A only corrects the room number.
- **F030 / row 31:** C promises to send the correct file immediately; A/B only acknowledge the wrong attachment.
- **F061 / row 62:** C adds an immediate recovery action after deletion.
- **F143 / row 144:** C introduces “every 5 minutes,” absent from the context and A/B.
- **F176 / row 177:** the context says the speaker prefers not to run; B says they cannot attend. Preserve willingness versus inability.

Politeness markers can vary. New commitments, causes, quantities, and tasks should not appear in only one candidate. Review all candidate pairs using this rule, including C if it will be used.

### 4. Make paraphrases preserve facts and relationship information

Some earlier paraphrases are summaries that remove necessary information:

- **F025 / row 26:** paraphrases omit the actual correction, Room 104 → Room 204.
- **F160 / row 161:** paraphrases omit the corrected opening time, 8 → 9.
- **F146 / row 147:** paraphrases omit “this afternoon.”

Keep those facts in each paraphrase, or store them in a shared facts field included identically in every model input. Do not rely on the original context being visible when evaluating its paraphrase.

Some response facts also need grounding: F055 supplies a left turn absent from the scenario; F102 introduces the name Aarav; F186 introduces an allergy when the scenario only says the speaker cannot eat peanuts. Add intended facts to all corresponding inputs, or remove unsupported specifics from the candidates.

### 5. Replace one-ID-per-row template grouping with actual groups

There are **200 distinct `template_group_id` values for 200 families**. That currently duplicates the family ID rather than grouping repeated scenarios.

- **F130 and F158** are near-duplicates: scholarship applications close tonight, with friend/advisor contexts.
- **F006 and F049** share a missed call and 7 PM callback; assess them together even though promise versus offer differs.
- **F001 and F011** share the structure of sending course materials by a specified evening deadline.
- Review **F139/F157/F181** together for demonstration-request template overlap, and **F155/F190** for itemized billing.

At minimum, put clear near-duplicates such as F130/F158 in the same group or replace one. Similar broad speech acts alone do not require one enormous group; the concern is reused scenarios/templates that make held-out examples predictable. Devarchitch should finalize these groups before splitting.

### 6. Define how the third candidate and Hinglish subset will be used

The proposal specifies **two candidates per family** and informal Hinglish in approximately **one-third of families**. The workbook currently supplies a Gen Z candidate C for all 200 rows, without a style/subset field.

Keep C as an optional authoring alternative. Before labeling, select a fixed familiar candidate (A or C) and pair it with B for each family; use that same pair for both relationships, both paraphrases, and all matched rankers. Record the selection explicitly. Do not select A/C separately based on which context makes it win, or silently turn the study into a three-way ranking task.

Mark roughly 65–70 families as the intended informal Hinglish subset, with a clear definition distinguishing ordinary borrowed words from the targeted style. Romanized Hindi is not automatically Gen Z Hinglish. If the team instead wants a broader Hinglish or three-candidate study, document the proposal change before running experiments.

## Input format and metadata to settle at the handoff

The contexts are English scenario instructions, and there is no explicit current Hindi/Hinglish utterance. The proposal describes dialogue history plus a Hindi/Hinglish utterance and relationship/style information. For fidelity to that design, add the actual utterance and any necessary short history, linked to each context variant. Alternatively, explicitly revise the task description to English scenario-conditioned Hindi response selection. These are different input settings and should not be reported interchangeably.

Add or document these authoring fields:

| Field | Purpose |
| --- | --- |
| `style_subset` | Neutral Hindi vs. permitted informal Hinglish; do not infer it from candidate C's existence. |
| `script` | Record Romanized Hindi/Hinglish for this version. |
| `author` / `provenance` | Record actual authorship and any generation/editing assistance; this review cannot establish origin. |
| `pilot_member` | Identify the 24 training-only pilot families; the sheet title alone does not identify them. |
| `selected_familiar_candidate` | Fix A or C for the primary pair before annotation. |
| `revision_notes` | Track repairs and unresolved questions. |

There are **177 topic values, 166 used only once**. Preserve the useful detailed intents, but consolidate topics into a manageable set for coverage checks. Also reconcile relationship metadata with prose: F148 is tagged `friend` but describes a former project mentor. A mentor can be close, but that closeness must be stated rather than assumed. Colleague, roommate, or junior status likewise does not guarantee a preferred register reversal.

Final splits, raw reviewer judgments, adjudicated preferences, and eligibility flags properly belong to Devarchitch's next stage; their absence is **not** a failure of Varun's draft. Keep reviewer records in a separate table keyed by family, context variant, candidate pair, and reviewer. Hide register labels and randomize A/B display order in the review form. Allow ties and ambiguity rather than requiring the informal/formal design intent to win.

## Recommended next handoff

1. Varun repairs copied/mismatched content, confirms a fixed primary candidate pair, and adds authoring metadata.
2. Choose and flag 24 pilot families spanning the main situations and styles. Do not assume the first 24 were already piloted.
3. Devarchitch checks the revised pilot with a second independent Hindi-proficient reviewer; Fahim checks that the complete model inputs are well-defined and loadable.
4. Apply pilot lessons to the remaining rows, finalize near-duplicate grouping, then split and annotate under the agreed protocol.

**Message to Varun:** “The one-row-per-family Excel format works, and the 200-row draft is a useful starting point. Before labeling, please fix the identical context/paraphrase fields in F175–F200, the unrelated C response in F031, and cases where the familiar/respectful versions change the underlying situation. We also need real shared template groups and an explicit choice of which two responses form each evaluation pair. You can revise this file rather than rebuilding the dataset.”
