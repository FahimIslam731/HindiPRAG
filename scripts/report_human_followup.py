"""Export aggregate-only results from the private late-human experiment."""
from pathlib import Path
import json
from hindiprag.data import read_json,write_json,sha

root=Path('runs/human-followup-2026-12-08')
paths={'saved_ai':root/'saved_ai_on_human/results.json','human_primary':root/'human_primary/evaluation/results.json','human_sensitivity':root/'human_sensitivity/evaluation/results.json'}
results={k:read_json(p) for k,p in paths.items()}
out=Path('results/human_followup');out.mkdir(exist_ok=True)
aggregate={k:{name:r[name] for name in ('models','paired','coverage','supervision')} for k,r in results.items()}
aggregate['provenance']={'protocol_sha256':sha(root/'protocol.json'),'result_sha256':{k:sha(p) for k,p in paths.items()},'status':'EXPLORATORY_SINGLE_REVIEWER','date':'2026-12-08'}
write_json(out/'summary.json',aggregate)
lines=['# HindiPRAG: late human-label experiments','',
'December 8, 2026. Completed experiments; no new API requests.','',
'## Data and experimental boundaries','',
'The 209-context export supersedes the 110-context export. It supplies 209 direct A/B judgments, 209 three-way choices and 627 candidate ratings from reviewer account devarchith. The supplied records cover F055–F106 completely and one context of F107. Combined with the existing Varun pilot, 76 complete families and one partial family are verifiable. F025–F054 remain unavailable. The paid annotator’s actual identity and independence are not established by the export account name.',
'', 'The direct A/B judgments are the outcome for these experiments. Three-way acceptable sets are not converted into additional binary votes. Varun’s top-set pilot is excluded from new binary training because it lacks equivalent direct A/B questions. The private raw files are unchanged and Git-ignored. All train/validation/test assignments and the hyperparameter grid are preserved.',
'', 'The new export provides 27 complete training families (108 contexts), seven complete validation families (28 contexts), and 18 complete test families plus one partially labeled family (73 contexts). Missing contexts remain unknown, not imputed. All observed strict test judgments are evaluated: 65 strict contexts across 19 touched families. Eight observed test judgments are none; the three unobserved F107 contexts contribute to no denominator. JRA and SC each have 11 eligible, fully labeled test families.',
'', 'F069 familiar/scenario lists A/C in the three-way question but chooses B directly. Because the meanings of these responses are unresolved, the primary human-training run excludes that context. The sensitivity run retains the recorded direct B choice. Both preserve all other votes. The disagreement is in training, so test outcomes and eligibility do not change.',
'', 'The saved AI-trained models were loaded without changing their features, weights or selected settings. New human-only models use exactly the original shared features and grid, fitted on the 27 human training families and selected by SC/JRA/strict agreement on seven validation families. Test scores had already been inspected during the preceding audit, so this is an exploratory follow-up, not a pristine confirmatory test. No settings were adjusted after these results.',
'', '## Same human test subset: main comparison','',
'| Training/source | Model | JRA | SC | Strict context agreement |','| --- | --- | --- | --- | --- |']
def cell(m):return f"{m['correct']}/{m['eligible']} ({m['accuracy']:.1%})"
for condition,label in [('saved_ai','Saved AI targets'),('human_primary','Human direct, disputed context excluded')]:
 for name in ('B2','M1','M2'):
  m=results[condition]['models'][name]
  lines.append(f"| {label} | {name} | {cell(m['jra'])} | {cell(m['sc'])} | {cell(m['all_strict_preferences'])} |")
for name in ('B1','always_A','always_B'):
 m=results['saved_ai']['models'][name];lines.append(f"| Fixed baseline | {name} | {cell(m['jra'])} | {cell(m['sc'])} | {cell(m['all_strict_preferences'])} |")
lines+=['', 'The saved AI-trained M1/M2 models achieve 5/11 human SC, below the lexical baseline’s 7/11. Human-only training yields 0/11 SC for B2/M1/M2 in the primary analysis. M1 and M2 each match 37/65 strict test contexts, below the constant-A control’s 38/65. They match 29/33 familiar strict contexts but only 8/32 respectful ones. The result is weak generalization, particularly to respectful contexts; it is not evidence that human supervision is intrinsically worse. The AI and human training sets differ substantially in size and coverage.',
'', '## Sensitivity and uncertainty','',
'Retaining the disputed direct vote gives B2 1/11 SC, M1 0/11, and M2 1/11. M2’s strict agreement increases from 37/65 to 38/65; M1 stays at 37/65. This one-context result is sensitive to the unresolved annotation and does not establish an invariance benefit.',
'', '| Comparison | SC difference M2 minus M1 | Family bootstrap 95% interval | Exact McNemar p |','| --- | --- | --- | --- |']
for name,label in [('saved_ai','Saved models on human test'),('human_primary','Human primary'),('human_sensitivity','Human sensitivity')]:
 m=results[name]['paired']['sc'];lines.append(f"| {label} | {m['difference']:.1%} | [{m['ci95'][0]:.1%}, {m['ci95'][1]:.1%}] | {m['mcnemar_exact_p']:.3f} |")
lines+=['', 'Bootstrap samples resample eligible families 10,000 times with seed 731. Degenerate empirical intervals at zero reflect the observed outcomes; they do not prove zero population error or equivalence. The same 11 families define JRA and SC here, unlike the earlier AI-defined populations. Scores against AI and human labels must not be subtracted as a controlled performance drop because both targets and eligible subsets change.',
'', '## Conclusions and remaining limitations','',
'The project now includes a late human-grounded test of saved models and a matched human-only training experiment. Neither primary comparison finds a gain from invariance regularization. A single annotation-sensitive success in the sensitivity analysis does not change that conclusion. The lexical rule remains the strongest SC baseline in these observed families.',
'', 'This is still a single-reviewer subset, not an adjudicated or double-reviewed benchmark. No inter-rater agreement is estimable here: Varun and the new reviewer cover different families. The labels may be non-representative, seven validation families provide only three SC-eligible selection cases, and the test subset was inspected before the new training run. Independent human generated-response evaluation and sentiment labels remain unavailable. The existing AI-only generation scores are not relabeled as human results.',
'', '## Reproduce','',
'Run from the repository root with the private export present and a fresh output directory:','',
'python3 -m hindiprag.human_followup --export HindiPRAG_completed_reviews_devarchith_209_contexts --output runs/human-followup-new','',
'Private outputs include source hashes, recorded protocol, all model artifacts, validation trials and per-context predictions. Public aggregates are in results/human_followup/summary.json. No private reviewer exports or individual raw votes are copied into that directory.','']
Path('Report/human_followup.md').write_text('\n'.join(lines))
# Add a self-contained section to the user's course-report source.
section=r'''
\section{Late Human-Label Follow-up}
\label{sec:latehuman}
After the AI-supervised study, a paid-review export supplied 209 direct A/B judgments and 627 candidate ratings under account \texttt{devarchith}. It covers 52 complete original families and one partial family. The 110-context export is an earlier subset, not additional data. With the original pilot, 76 complete families are verifiable; F025--F054 are unavailable. The export account does not independently verify annotator identity or independence.

The unchanged split provides 27 labeled training families, seven validation families, and 18 complete test families plus one observed context of F107. The test set has 65 strict direct judgments and 11 families eligible for both JRA and SC. Missing contexts are not imputed. We first evaluate the saved AI-trained models without refitting, then fit matched B2/M1/M2 models on only the new direct human training judgments, using the original grid and validation-selection rule. The earlier pilot's acceptable sets are not treated as equivalent binary votes. Because preliminary test scores had already been inspected, the new training is an exploratory follow-up, not an untouched confirmatory test.

\begin{table}[t]
\centering\small
\begin{tabular}{llrrr}
\toprule
Training & Model & JRA & SC & Strict \\
\midrule
AI targets & B2 & 4/11 & 4/11 & 43/65 \\
AI targets & M1 & 5/11 & 5/11 & 44/65 \\
AI targets & M2 & 5/11 & 5/11 & 43/65 \\
Human & B2 & 1/11 & 0/11 & 37/65 \\
Human & M1 & 1/11 & 0/11 & 37/65 \\
Human & M2 & 1/11 & 0/11 & 37/65 \\
\midrule
Rule & B1 & 7/11 & 7/11 & 35/65 \\
Constant & A & 0/11 & 0/11 & 38/65 \\
Constant & B & 0/11 & 0/11 & 27/65 \\
\bottomrule
\end{tabular}
\caption{Single-reviewer direct human evaluation on the same observed test subset. Human training excludes one disputed training context. These denominators differ from the original AI evaluation.}
\label{tab:latehuman}
\end{table}

F069's familiar original lists A/C in the three-way question but selects B in the direct comparison. We exclude that training context in the primary run. Retaining the direct vote as a sensitivity analysis changes M2 from 0/11 to 1/11 SC and from 37/65 to 38/65 strict agreement; M1 remains at 0/11 SC. The sensitivity SC difference is 9.1 percentage points with an empirical family-bootstrap interval of [0,27.3] and exact McNemar $p=1.0$. The primary and saved-model comparisons both have M2-minus-M1 SC difference zero ($p=1.0$). Degenerate empirical intervals do not establish population equivalence.

Table~\ref{tab:latehuman} provides no robust evidence for an invariance benefit. The saved AI-trained models generalize better than these small human-only fits on this subset, but the training conditions differ in size and coverage; this is not a causal comparison of label quality. Human-trained M1/M2 match 29/33 familiar strict cases but only 8/32 respectful cases. The baseline remains strongest on SC. One reviewer per context, non-random coverage, only three SC-eligible validation families, and prior test inspection limit the conclusions. These new labels do not supply independent human ratings of generated responses or inter-rater agreement.

'''
p=Path('Report/ecs282_report.tex');s=p.read_text()
if '\\label{sec:latehuman}' not in s:s=s.replace('\\section{Conclusion and Future Work}',section+'\\section{Conclusion and Future Work}')
s=s.replace('These results measure agreement with an AI judge on authored contrasts, not generalization to human register preferences.', 'A late single-reviewer follow-up evaluates the saved models on 65 strict human-labeled test contexts and fits additional rankers on 27 human-labeled training families. Neither primary comparison supports an invariance benefit; these limited human results remain exploratory.')
s=s.replace('the main test labels are GPT-4.1 judgments, not held-out human preferences.', 'the original main test labels are GPT-4.1 judgments. Section~\\ref{sec:latehuman} adds a separate late single-reviewer human evaluation.')
s=s.replace("The main limitation is the absence of independent held-out human labels: one annotator's pilot and a post-hoc compatibility check cannot validate the judge's rankings.","The main limitation is the absence of a representative, independently double-reviewed human benchmark: the late single-reviewer subset adds human evidence but cannot establish general judge validity.")
p.write_text(s)
print('Exported aggregate results and updated course-report source.')
