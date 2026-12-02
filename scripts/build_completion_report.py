"""Build the exploratory report from completed artifacts; no inference or fitting."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import json,shutil,csv,collections,hashlib
from hindiprag.data import read_json,jsonl,sha

ROOT=Path('runs/exploratory-completion')
OUT=Path('results/exploratory')
OUT.mkdir(parents=True,exist_ok=True)
r=read_json(ROOT/'ranking/evaluation/results.json')
s=read_json(ROOT/'ranking/models/selection.json')
d=read_json(ROOT/'ranking/model-input/manifest.json')
g=read_json(ROOT/'generation-test/manifest.json')
a=read_json(ROOT/'generation-ratings/results.json')
flags=jsonl(ROOT/'ranking/model-input/model_pair_outcomes.jsonl')
selections=read_json(ROOT/'generation-test-reranked/selections.json')
selected={(x['family_id'],x['audience'],x['system']):x for x in selections}
contexts=sorted({(x['family_id'],x['audience']) for x in selections})
changes={name:sum(selected[(*k,name)]['response']!=selected[(*k,'B0')]['response'] for k in contexts) for name in ('M1','M2')}
different=sum(selected[(*k,'M1')]['response']!=selected[(*k,'M2')]['response'] for k in contexts)
counts={split:dict(collections.Counter(v for f in flags if f['split']==split for v in f['resolved'].values())) for split in ('train','validation','test')}
strict=sum(counts['test'].get(x,0) for x in ('left','right'))
summary=dict(ranking=r,eligibility=d['denominators'],outcome_counts=counts,selection=s,
 generation=dict(manifest=g,selection_changes_from_B0=changes,M1_M2_different_contexts=different,AI_ratings=a),
 always_B_strict=dict(correct=counts['test'].get('right',0),total=strict),
 protocol='Explicit exploratory weak supervision; original human screening failure preserved.')
write=lambda p,obj:Path(p).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
write(OUT/'summary.json',summary)
for source,destination in [
 (ROOT/'ranking/evaluation/predictions.csv',OUT/'predictions.csv'),
 (ROOT/'labels/model_judgments.jsonl',OUT/'model_judgments.jsonl'),
 (ROOT/'labels/protocol.json',OUT/'labeling_protocol.json'),
 (ROOT/'generation-test-reranked/selections.json',OUT/'generation_selections.json'),
 (ROOT/'generation-ratings/ratings.json',OUT/'AI_generation_ratings.json')]:shutil.copyfile(source,destination)

lines=['# HindiPRAG: An Exploratory Study of Context-Selective Register Ranking','',
'Varun, Devarchitch, and Fahim — December 2, 2026','',
'## Abstract','',
'We study whether paraphrase-invariance regularization improves Hindi/Hinglish response selection beyond ordinary pairwise learning and reversal-margin supervision. The authored dataset contains 200 linked scenario families and 800 contexts. Limited human annotation motivated an explicitly exploratory study using GPT-4.1 preferences as weak targets. We compare matched linear rankers on fixed family-grouped splits and inspect reranking of Qwen3-0.6B response pools. M1 and M2 both achieve 9/13 selective consistency and 16/21 joint reversal accuracy on model-defined eligible test families. Thus this experiment finds no observed benefit from adding invariance regularization. These are agreements with an AI evaluator, not human preference accuracy or a validated Hindi benchmark.','',
'## 1. Problem and research question','',
'A factual reply can be suitable for a friend yet unsuitable for an instructor. A ranker should respond to a meaningful relationship change while remaining stable under a paraphrase that preserves intent. Our question is whether explicitly penalizing original/paraphrase score-gap changes improves selective consistency over a model with the same features and reversal supervision. A negative result is a valid outcome.','',
'## 2. Data and changes from the proposal','',
'The authored dataset has 200 families, 600 candidate response strings, and four contexts per family: familiar/respectful, each with an original and paraphrase. Actual inputs are English scenarios with relationship descriptions and Romanized Hindi/Hinglish candidates; there is no separate Hindi dialogue-history field. Three candidate alternatives A/B/C exist. For the controlled experiment, A/B was fixed before expanded labeling; C remained visible to the judge. The existing grouped split is 120 train, 30 validation and 50 test families. All 24 human-pilot families remain in training. Template groups and conservative overlap links are kept within partitions, although semantic near-duplicate grouping still has limited human validation.','',
'Varun supplied 96 preferences and 288 candidate ratings for 24 families. There is no second independent reviewer or completed human validation/test benchmark. The original pilot analysis treated preference sets literally. The later exploratory interpretation treats listed tie alternatives as acceptable, not necessarily equally preferred. It does not change the raw annotations or establish strict human rankings inside those sets.','',
'| Item | Proposed | Executed exploratory scope |','| --- | --- | --- |',
'| Labels | Human preferences, dual review on validation/test | Single-reviewer pilot plus 800 model preference targets |',
'| Main outcomes | Human-validated reversal/consistency | AI-defined reversal/consistency |',
'| Generator | Qwen3-0.6B, non-thinking | Official pinned Q8_0 GGUF, llama.cpp/Metal |',
'| Generation quality | Two blinded human raters | One blinded AI evaluator, explicitly diagnostic |',
'| Sentiment | Supporting optional classifier/ablation | Omitted: no grouped sentiment labels |',
'| Deliverables | Report, code, presentation | Report, code, portable results, presenter handoff; slides excluded by request |','',
'## 3. Judge screening and exploratory authorization','',
'The original rubric, candidate aliases and order permutations were fixed before each pilot. Stable IDs, style tags and human answers were withheld. The local Qwen4B judge failed all four screening checks. GPT-4.1 (gpt-4.1-2025-04-14) completed 96 original judgments and 24 reversed-order checks. It matched 37/96 complete human preferred sets, 30/36 non-all-three-tie sets, 7/60 three-way ties and 21/24 order audits. It therefore also failed the original all-four-check screening.','',
'After observing those results, the team adopted an all-acceptable interpretation. Under a separately documented post-hoc measure requiring every model-selected response to be human-endorsed, GPT-4.1 is compatible on 92/96 contexts, but 60 contexts endorse everything and are uninformative. On the remaining 36 it scores 32/36 (88.9%), versus 30/36 for always choosing B. This small descriptive advantage is limited validation, not a retroactive pass. Completion proceeded under a new authorized exploratory weak-supervision protocol, preserving both failed original screens.','',
'All 800 model judgments are saved separately from human records. Ties, abstentions and unknown pair orderings are retained. A C-only winner does not order A against B. No reversal was manufactured. The same judge supplies train, validation and test targets, so the resulting experiment measures learning its preferences.','',
'## 4. Methods','',
'All learned systems use the same training examples and train-fitted character 2–5-gram TF-IDF features, plus hashed context-token, audience and relationship interactions with response tokens. Candidate IDs, design style tags and judgment values are not features. B1 is a fixed lexical address/formality heuristic. B2 minimizes pairwise logistic loss plus L2 regularization. M1 adds softplus reversal margins on eligible families. M2 also adds a Huber penalty on original/paraphrase score-gap changes. Each loss component is averaged over its applicable examples. There is no LLM fine-tuning.','',
'The shared grid uses rho in {0.001, 0.01}, reversal weight in {0.1, 1}, invariance weight in {0.1, 1}, and margin 1. L-BFGS optimization must converge. Vocabulary and IDF use training only. Model selection maximizes validation SC, then JRA, then strict-context agreement, with first grid entry breaking exact ties. The documented strict-context fallback was not used because eligible train/validation populations existed. Test results were evaluated only after selection.','',
'| Selected model | rho | reversal weight | invariance weight |','| --- | --- | --- | --- |']
for name,item in s['selected'].items():
 p=item['parameters'];lines.append(f"| {name} | {p['rho']} | {p['lambda_rev']} | {p['mu_inv']} |")
lines+=['','JRA requires correct choices in both original relationship contexts on strict reversal families. SC additionally requires correct choices on both paraphrases, on its own eligible population. JRA and SC therefore have different denominators. The primary comparison is paired M2 minus M1 SC. We use exact McNemar tests and 10,000 family-bootstrap samples.','',
'## 5. Controlled selection results','',
'| Split | Families | Strict contexts | Ties | Unknown | JRA eligible | SC eligible |','| --- | --- | --- | --- | --- | --- | --- |']
for split,n in [('train',120),('validation',30),('test',50)]:
 c=counts[split];den=d['denominators'][split]
 lines.append(f"| {split} | {n} | {c.get('left',0)+c.get('right',0)} | {c.get('tie',0)} | {c.get('unclear',0)} | {den['jra']} | {den['sc']} |")
lines+=['','All metrics below are AI-target agreement, not human accuracy.','',
'| Model | JRA | SC | Strict-context agreement |','| --- | --- | --- | --- |']
def cell(m):return f"{m['correct']}/{m['eligible']} ({m['accuracy']:.1%})" if m['accuracy'] is not None else 'N/A'
for name in ('B1','B2','M1','M2'):
 m=r['models'][name];lines.append(f"| {name} | {cell(m['jra'])} | {cell(m['sc'])} | {cell(m['all_strict_preferences'])} |")
lines+=['',f"Always selecting B matches {counts['test']['right']}/{strict} strict test targets ({counts['test']['right']/strict:.1%}); always selecting A matches {counts['test']['left']}/{strict} ({counts['test']['left']/strict:.1%}). These are fixed descriptive controls, not tuned competitors.",
'', 'M1 improves strict-context agreement over B2 by five contexts, but M2 adds no observed improvement over M1. Both have identical family-level successes on JRA and SC: difference 0 percentage points, exact McNemar p=1.0, paired empirical bootstrap interval [0,0]. That degenerate empirical interval reflects identical observed paired outcomes; it is not proof of population equivalence. M2’s marginal JRA interval is 57.1–90.5%, and SC interval is 46.2–92.3%, illustrating the small eligible sample.',
'', 'B1 exceeds the learned models on JRA and SC, despite lower overall strict-context agreement. The conditional reversal populations favor explicit relationship/formality changes; success there does not establish general social judgment. Only 21/50 test families are JRA-eligible and 13/50 are SC-eligible. These results do not support the hypothesized invariance benefit.',
'', 'M2 matches 74/77 familiar strict contexts (96.1%) and 39/52 respectful strict contexts (75.0%). Respectful cases account for 13 of its 16 strict-context errors. This is an error-description result, not a reason to retune on test. Family IDs, exclusions and every model prediction are exported for inspection.',
'', '## 6. Generated-response check','',
'The official Qwen/Qwen3-0.6B-GGUF checkpoint is pinned to revision 23749fefcc72300e3a2ad315e1317431b06b590a and a recorded weight SHA-256. The Q8_0 quantization and llama.cpp/Metal backend differ from the proposed Transformers execution. Non-thinking mode, temperature 0.7, top-p 0.8, top-k 20, three seeded samples per context and a 64-token cap are fixed. A six-sample F001 training-only feasibility check preceded the test run. Its scenario texts came from the existing synthetic-input snapshot; synthetic preference targets are never used by the generator.',
'',f"The fixed 30-family test subset produced {g['sample_count']} samples across 60 contexts. {g['token_cap_count']} hit the token cap and {g['empty_output_count']} were empty. Summed request latency was {g['elapsed_generation_seconds']:.1f} seconds. Client-process peak RSS is not total model memory: the server runs separately, so no full-device peak-memory claim is made. All outputs, including truncations and poor responses, were preserved.",
'',f"B0 uses the first sample. M1 changed B0's selected text in {changes['M1']}/60 contexts and M2 in {changes['M2']}/60. M1 and M2 selected different texts in {different}/60 contexts. These changes alone do not establish quality gains.",
'', 'A separate GPT-4.1 evaluator rated unique selected texts with hidden system names on 1–5 appropriateness, fidelity and naturalness scales. Identical texts within a context share ratings. The 180 system-context ratings are AI opinions, not human ratings, and use the same checkpoint as the weak-target judge. This is not independent validation.','',
'| System | Appropriateness | Fidelity | Naturalness |','| --- | --- | --- | --- |']
for name in ('B0','M1','M2'):
 m=a['means'][name];lines.append(f"| {name} | {m['appropriateness']:.2f} | {m['fidelity']:.2f} | {m['naturalness']:.2f} |")
lines+=['','Paired differences use family-level averages over the two audiences, with descriptive 95% family-bootstrap intervals:','',
'| Comparison | Dimension | Mean difference | 95% interval |','| --- | --- | --- | --- |']
for pair,dimensions in a['paired'].items():
 for dimension,m in dimensions.items():lines.append(f"| {pair} | {dimension} | {m['difference']:.3f} | [{m['ci95'][0]:.3f}, {m['ci95'][1]:.3f}] |")
lines+=['','AI mean scores are near the bottom of the 1–5 scale (about 1.2–1.4), and all reported paired difference intervals include zero. There is no clear AI-rated quality improvement from reranking in this run. The feasibility outputs already showed script noncompliance, incoherence and unsupported content. Selection is limited by pool quality, and the learned rankers are trained on authored candidates rather than these generated outputs. No human-rated transfer benefit is established. The generation results are secondary, exploratory and not grounds for a new hyperparameter search.','',
'## 7. Limitations and conclusion','',
'The small single-reviewer convenience pilot and post-hoc acceptability reinterpretation limit external validity. All broad preferences are AI-generated, and 3/24 audited choices changed with order. Model-defined eligibility excludes many test families; confidence intervals do not fix annotation bias. The dataset relies on short English scenarios, Romanized responses, and incomplete semantic duplicate review. Optional sentiment/style-subset claims, independent human generation ratings, and a fully frozen human benchmark were not completed. No inter-rater agreement is claimed from a single reviewer or an AI evaluator.','',
'The completed exploratory study shows that the software runs reproducibly on held-out families and that reversal-margin training improves strict AI-target agreement in this run. Adding paraphrase invariance does not improve the primary outcome. A useful next study would clarify acceptability versus ranking labels before collection, obtain independent human evaluation, improve candidate-pool quality, and test broader conversational conditions. The present evidence supports a negative or inconclusive finding on invariance, not a claim of human-level register alignment.','',
'## 8. Reproducibility and contributions','',
'Varun supplied authored examples and the available pilot judgments. The team allocation assigns dataset validation/coordination to Devarchitch and implementation, experiments and writing to Fahim; it is not evidence that unavailable review rounds occurred. Missing author details are not invented.','',
'Code, pinned configurations and the original proposal remain in the repository. Portable tables, labels, predictions and selected responses are in `results/exploratory/`. The full local experiment archive includes models, raw judge responses, all generation pools and protocol hashes. Follow `docs/final_handoff.md` for commands and artifact locations. Secrets, model weights and runtime binaries are excluded from the archive.','']
Path('Report/final_report.md').write_text('\n'.join(lines))
# Keep exact generated text in a separate UTF-8 artifact for convenient inspection.
examples=['# Deterministic generation examples','','First three contexts in sorted family/audience order; not selected for quality.','']
for k in contexts[:3]:
 examples += [f'## {k[0]} / {k[1]}','',selected[(*k,'B0')]['context'],'']
 for name in ('B0','M1','M2'):examples += [f'**{name}:** '+selected[(*k,name)]['response'],'']
Path('Report/generation_examples.md').write_text('\n'.join(examples))
write(OUT/'manifest.json',{'status':'EXPLORATORY_COMPLETED','files_sha256':{p.name:sha(p) for p in OUT.iterdir() if p.is_file() and p.name!='manifest.json'},'report_sha256':sha('Report/final_report.md')})
print('Built Report/final_report.md and results/exploratory/')
