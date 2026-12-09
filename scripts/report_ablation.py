"""Publish aggregate ablation findings without exporting private human judgments."""
from pathlib import Path
import sys,csv,collections,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from hindiprag.data import read_json,write_json,sha

root=Path('runs/feature-ablation-2026-12-09')
r=read_json(root/'summary.json')
public=Path('results/feature_ablation');public.mkdir(exist_ok=True)
write_json(public/'summary.json',r)
selections={v:read_json(root/v/'models/selection.json') for v in r['variants']}
labels={'response_only':'Response only','response_audience':'Response + audience','full':'Full features'}
lines=['# Feature ablation: what information helps HindiPRAG?','',
'Exploratory follow-up — December 9, 2026. No new API calls or human-label collection.','',
'## Question and fixed protocol','',
'Does scenario and relationship wording help the learned ranker, or does a simpler representation of response wording and audience generalize better on the small human-labeled sample? We recorded configs/feature_ablation.json before fitting these variants, after earlier test inspection. This is a post-hoc diagnostic, not a confirmatory superiority test.',
'', 'All variants use the same direct-human dataset, F069 disputed-context exclusion, original split assignments and hyperparameter grid. There are 27 training families (102 strict training pairs after exclusion), seven validation families, and 19 touched test families (18 complete plus partial F107). Test scoring uses 65 observed strict contexts and 11 eligible families for JRA/SC. Validation has only three SC-eligible families. Each variant fits 2 B2, 4 M1 and 8 M2 grid entries: 42 fits total. Each model is selected by validation SC/JRA/strict accuracy, not test performance. All nine selected models are reported.',
'', '| Variant | Features retained | Built-in limitation |','| --- | --- | --- |',
'| Response only | Response character TF-IDF | Same candidate pair has the same score gap in every context; strict reversal is impossible |',
'| Response + audience | Response TF-IDF plus audience-token × response-token interactions | Ignores scenario/relationship wording; paraphrase loss is exactly zero |',
'| Full features | Existing context/response TF-IDF plus scenario, audience and relationship interactions | Original representation; reproduces the primary human run exactly |',
'', 'The full variant’s standalone context TF-IDF block cancels in pairwise score differences. Its extra context-sensitive ranking information comes from scenario/relationship interactions, not that additive block. Both interaction variants use 8,192 hashing bins; their active features, hash collisions and block normalization differ. This ablation does not isolate information content from those representational effects.',
'', '## Results on the same human test subset','',
'| Features | Model | JRA | SC | Strict-context agreement |','| --- | --- | --- | --- | --- |']
def cell(m):return f"{m['correct']}/{m['eligible']} ({m['accuracy']:.1%})"
for v,data in r['variants'].items():
 for model in ('B2','M1','M2'):
  m=data['models'][model];lines.append(f"| {labels[v]} | {model} | {cell(m['jra'])} | {cell(m['sc'])} | {cell(m['all_strict_preferences'])} |")
for model in ('B1','always_A','always_B'):
 m=r['variants']['full']['models'][model];lines.append(f"| Fixed baseline | {model} | {cell(m['jra'])} | {cell(m['sc'])} | {cell(m['all_strict_preferences'])} |")
lines+=['', 'Response-plus-audience improves the observed result over the full representation: all three models reach 7/11 SC, and B2 matches 49/65 strict choices. This equals B1’s SC count while improving on B1’s 35/65 strict-context agreement. It is the highest strict-context count among these reported learned variants; it was not adopted as a new test-selected primary system.',
'', 'For each objective, the exploratory audience-minus-full SC contrast is +7/11 (+63.6 percentage points), with a family-bootstrap 95% interval [36.4,90.9] percentage points and raw exact McNemar p=0.015625. These unadjusted contrasts are post-hoc and correlated across models, not three independent confirmations. Small selected populations, prior test inspection and multiple comparisons prevent a broad superiority claim.',
'', 'Validation SC is 2/3 for both response-plus-audience and full features, for every selected objective. Their validation strict counts are 22/24 and 21/24 respectively. The tiny validation set provides little resolution; the test gap may reflect sample-specific generalization and representation effects. This is consistent with the richer interaction design being poorly supported here, but it does not prove that scenario wording is generally harmful.',
'', '## What this says about the original negative result','',
'1. Audience information matters for the reversal task. Response-only models necessarily score zero JRA/SC because their A/B ordering cannot change with the relationship. Their 35/65 strict matches do not demonstrate context sensitivity.',
'', '2. Paraphrase stability can be obtained by ignoring paraphrases. In the reduced variants, every invariance-matrix entry is zero; selected M1 and M2 weights are exactly identical. Their equality is a property of the representation, not evidence that the regularizer successfully learned invariance. Correctness must be checked alongside stability.',
'', '3. In the full representation the regularizer does change the learned weights. For M1, mean absolute original/paraphrase gap change on the 19 test families is 0.1396; M2 reduces it to 0.1274 (about 8.8%). Yet all 76 candidate-choice signs remain unchanged, and SC remains 0/11. Reducing a continuous instability measure did not correct the preference directions or produce a discrete SC gain.',
'', '4. The experiment strengthens the interpretation, not the original hypothesis. A simpler audience-interaction representation works better on this observed human subset, while there is still no evidence that M2 improves over M1. More representative labels and an untouched evaluation set are needed before generalizing.',
'', '## Diagnostics and selected settings','',
'| Features | Total feature columns | Nonzero invariance entries | M1/M2 weights identical |','| --- | --- | --- | --- |']
for v,d in r['diagnostics'].items():lines.append(f"| {labels[v]} | {d['feature_dimensions']} | {d['nonzero_invariance_values']} | {d['M1_M2_weights_identical']} |")
lines+=['', 'Total columns are not a direct measure of useful capacity: the full variant includes context-only coordinates that cancel in pairwise learning. Loss component normalization, L2 settings, optimizer and training examples are held fixed. Interaction normalization changes when scenario and relationship features are removed.',
'', '| Features | Model | rho | Reversal weight | Invariance weight |','| --- | --- | --- | --- | --- |']
for v,data in r['variants'].items():
 for m,p in data['selected_parameters'].items():lines.append(f"| {labels[v]} | {m} | {p['rho']} | {p['lambda_rev']} | {p['mu_inv']} |")
lines+=['','## Verification and reproduction','',
'The full-feature control reproduced the earlier human primary result, feature serialization and model weights exactly. Regression tests check that reduced variants cannot access omitted context/relationship fields, audience sensitivity behaves as intended, reduced invariance matrices are zero, and all feature modes round-trip through saved artifacts. All 77 repository tests passed, along with structural and Python/JavaScript syntax checks.',
'', 'Run from the repository root with the private export and original human-primary model artifacts available, using a fresh output directory:',
'', 'python3 -m hindiprag.ablation --export HindiPRAG_completed_reviews_devarchith_209_contexts --output runs/feature-ablation-new',
'', 'The comparison requires runs/human-followup-2026-12-08/human_primary as its reproduction control; rerun the human follow-up there first if it is unavailable. The source/configuration hashes, trained artifacts, validation trials and per-context predictions stay in ignored runs/feature-ablation-2026-12-09/. Published results/feature_ablation/summary.json contains aggregates only. No raw private annotations are published.',
'', 'The original AI-supervised and human-follow-up reports remain intact as historical evidence. The current course report includes this separately labeled ablation.','']
Path('Report/feature_ablation.md').write_text('\n'.join(lines))
# Course report: preserve existing text and append a clearly distinguished follow-up.
table=[]
for v,data in r['variants'].items():
 for model in ('B2','M1','M2'):
  m=data['models'][model]
  table.append(f"{labels[v]} & {model} & {m['jra']['correct']}/11 & {m['sc']['correct']}/11 & {m['all_strict_preferences']['correct']}/65 \\\\")
section=r'''
\section{Exploratory Feature Ablation}
\label{sec:featureablation}
To investigate the weak human-only result, we recorded a subsequent exploratory ablation before fitting three representations: response TF--IDF alone, response TF--IDF with audience--response interactions, and the original full representation. All use the same human training/validation/test assignments, exclusion of the disputed F069 context, and original grid and validation-selection rule. We report all nine selected models after 42 fits. Earlier test inspection makes this a post-hoc diagnostic.

\begin{table*}[t]
\centering\small
\begin{tabular}{llrrr}
\toprule
Features & Model & JRA & SC & Strict human agreement \\
\midrule
'''+ '\n'.join(table)+r'''
\bottomrule
\end{tabular}
\caption{Feature ablation on the same direct-human test subset. Response-only cannot reverse; response-plus-audience has an identically zero paraphrase penalty.}
\label{tab:featureablation}
\end{table*}

Response-plus-audience reaches 7/11 SC for B2, M1 and M2, compared with 0/11 for the full variants (Table~\ref{tab:featureablation}). B2 strict agreement increases from 37/65 to 49/65; the reduced model matches the lexical baseline's SC count and exceeds its 35/65 strict agreement. For each objective, the exploratory SC gain is 63.6 percentage points, with a family-bootstrap interval [36.4,90.9] and raw McNemar $p=0.015625$. These correlated, unadjusted post-hoc comparisons are not independent confirmations. Both audience-only and full representations achieve 2/3 validation SC, illustrating the limited resolution of seven validation families.

Two controls constrain interpretation. Response-only scores cannot change across relationships, so zero JRA/SC is inevitable. Audience-only interactions do not see paraphrase wording, so their invariance penalty is zero and selected M1/M2 weights are identical. This is stability by construction, not a learned invariance advantage. In the full representation M2 reduces mean absolute paraphrase gap change from 0.1396 to 0.1274 across 19 test families (about 8.8\%), but changes none of the 76 choice signs: SC stays at zero. Smoothing gaps did not correct preference direction.

The full context-only TF--IDF block cancels in pairwise score differences; the extra predictive context information is in the hashed scenario/relationship interactions. Both interaction variants use 8,192 bins, but active features, collisions and normalization differ. Thus the ablation is consistent with the richer representation generalizing poorly in this small sample, without proving that context information is intrinsically harmful. The full-feature control reproduces the earlier model weights and outcomes exactly. No test-based retuning or replacement of the original primary result was performed.

'''
p=Path('Report/ecs282_report.tex');text=p.read_text()
if '\\label{sec:featureablation}' not in text:text=text.replace('\\section{Conclusion and Future Work}',section+'\\section{Conclusion and Future Work}')
text=text.replace('A response-only baseline and an audience-only interaction ablation would help quantify how much information the learned ranker gains from scenario wording.', 'The exploratory feature ablation suggests a simpler audience-interaction representation deserves replication on an untouched test set; it does not validate the invariance hypothesis.')
addition=' An exploratory audience-interaction ablation improves human SC to 7/11, while the full representation remains at 0/11; this motivates further testing of representation complexity.'
if addition.strip() not in text:
 text=text.replace('\\end{abstract}',addition+'\n\\end{abstract}',1)
p.write_text(text)
print('Exported aggregate ablation results and report updates.')
