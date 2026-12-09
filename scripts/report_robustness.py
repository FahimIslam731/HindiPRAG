#!/usr/bin/env python3
"""Export aggregate robustness results, a learning-curve figure, and report text."""
import argparse
import os
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from hindiprag.data import read_json, write_json

LABELS={'response_audience/B2':'Audience B2','full/B2':'Original full B2','full/M1':'Original full M1',
        'full/M2':'Original full M2','blocked_audience/B2':'Separate audience B2',
        'blocked_relationship/B2':'Separate audience + relationship B2',
        'blocked_scenario/B2':'Separate audience + scenario B2','blocked_full/B2':'Separate full B2',
        'B1':'Lexical B1','always_A':'Always A','always_B':'Always B'}


def count(metric):
    return f"{metric['correct']}/{metric['eligible']}"


def export(root):
    root=Path(root); result=read_json(root/'summary.json'); primary=result['nested_cv']['731']
    public=Path('results/robustness'); public.mkdir(exist_ok=True)
    write_json(public/'summary.json',result)
    os.environ.setdefault('MPLCONFIGDIR','/tmp/hindiprag-matplotlib')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fractions=sorted({x['fraction'] for x in result['learning_curves']})
    fig,axes=plt.subplots(1,2,figsize=(9,3.7),constrained_layout=True)
    for ax,metric,title in zip(axes,['sc','all_strict_preferences'],['Selective consistency (24 eligible families)','Strict agreement (191 labeled contexts)']):
        for key,color in [('response_audience/B2','#166c9c'),('full/B2','#bd5827')]:
            means=[]; lows=[]; highs=[]
            for fraction in fractions:
                values=[x['result']['models'][key][metric]['accuracy']*100 for x in result['learning_curves'] if x['fraction']==fraction]
                means.append(np.mean(values)); lows.append(min(values)); highs.append(max(values))
            ax.plot(np.array(fractions)*100,means,'o-',color=color,label=LABELS[key])
            ax.fill_between(np.array(fractions)*100,lows,highs,color=color,alpha=.15)
        ax.set(xlabel='Outer-training groups retained (%)',ylabel='Out-of-fold accuracy (%)',title=title,ylim=(0,100),xticks=[25,50,75,100])
        ax.grid(alpha=.2); ax.legend(fontsize=8,loc='lower right')
    fig.savefig(public/'learning_curves.pdf'); fig.savefig(public/'learning_curves.png',dpi=180); plt.close(fig)
    lines=['# Retrospective grouped evaluation and learning curves','',
        'This code-only extension uses existing labels. It strengthens the experimental analysis without claiming a new independent benchmark or replacing the original held-out results.','',
        '## Fixed protocol and data','',
        f"We use {result['families']} touched families (52 complete and one partial), {result['groups']} connected template groups, 209 directly annotated contexts, and 191 strict A/B labels after excluding the disputed F069 familiar/scenario vote. There are 28 JRA-eligible and 24 SC-eligible families. Varun’s acceptability sets are not converted into direct preferences. Unlabeled, neither, tie and excluded outcomes are not treated as strict labels.",'',
        'The original train/validation/test data are pooled only for this separately labeled retrospective analysis. Five outer folds hold out entire connected groups. Three inner folds select hyperparameters using pooled inner SC, then JRA, then strict accuracy, then the first grid entry. Vocabulary and IDF are refitted on each inner training partition and again on each outer training partition; outer outcomes never select a model. Group assignment is label-blind and balances family counts. Template components are constructed on all 200 families before intersecting the labeled subset. All 53 selected families happen to occupy distinct components.','',
        'The original hyperparameter grid and optimizer are unchanged. Seed 731 evaluates all eight learned variants and three baselines; seeds 732 and 733 repeat only the declared audience-B2 versus original-full-B2 comparison. Seeds were recorded before these runs. Repeated predictions are not pooled as independent data.','',
        'For the new block controls, the 8,192 interaction columns are partitioned into 2,048 audience, 2,048 relationship and 4,096 scenario columns. Each block is normalized independently; omitted blocks are zero. Thus adding scenario or relationship information cannot dilute or collide with the audience block. These controls isolate block inclusion within this design; they do not separately isolate normalization from hash allocation relative to the legacy representation. Adding blocks also changes total vector norm.','',
        '## Primary-seed out-of-fold results','',
        '| Representation / objective | JRA | SC | Strict agreement | Familiar strict | Respectful strict |',
        '| --- | --- | --- | --- | --- | --- |']
    for key,m in primary['models'].items():
        lines.append('| '+LABELS[key]+' | '+' | '.join(count(m[k]) for k in ['jra','sc','all_strict_preferences','familiar_strict_preferences','respectful_strict_preferences'])+' |')
    interval=primary['primary_contrast']; m2=primary['M2_minus_M1']
    lines+=['','The audience B2 improvement is reproduced across held-out folds rather than relying on the original seven-family validation set. Separate full blocks recover the same primary-seed aggregate SC and strict counts as audience B2. This weakens the interpretation that scenario wording is intrinsically harmful: the original shared hashing/normalization design is a plausible contributor. The block variants are diagnostic comparisons evaluated on one fixed outer partition, not independently confirmed winners.','',
        f"Audience B2 minus original full B2 has a pooled SC difference of {interval['difference']:.1%}; the paired component-bootstrap 95% interval is [{interval['ci95'][0]:.1%}, {interval['ci95'][1]:.1%}]. It is conditional on these out-of-fold models and does not capture training-set/model-selection uncertainty or remove prior data-inspection bias.",'',
        f"Original full M2 minus M1 changes SC by {m2['difference']:.1%}, with conditional interval [{m2['ci95'][0]:.1%}, {m2['ci95'][1]:.1%}]. This small descriptive difference does not overturn the unchanged original held-out negative result.",'',
        '## Split sensitivity','',
        '| Outer seed | Audience B2 SC | Original full B2 SC | Audience strict | Original full strict |',
        '| --- | --- | --- | --- | --- |']
    for seed,r in result['nested_cv'].items():
        a=r['models']['response_audience/B2']; b=r['models']['full/B2']
        lines.append(f"| {seed} | {count(a['sc'])} | {count(b['sc'])} | {count(a['all_strict_preferences'])} | {count(b['all_strict_preferences'])} |")
    lines+=['','These are three overlapping resamplings of the same families, not three independent studies. The primary comparison and all settings are reported without selecting the best outer seed.','',
        '## Learning curves','',
        'At 25%, 50% and 75%, three fixed subset seeds choose nested prefixes of shuffled outer-training groups. Each subset gets its own inner tuning and feature fit. At 100%, the primary run is reused once. Every point evaluates the same outer-held-out families. The figure shows means and min–max across subset choices; the band is not a confidence interval.','',
        '![Learning curves](../results/robustness/learning_curves.png)','',
        '| Training groups retained | Mean training families | Audience SC mean (range) | Original full SC mean (range) | Audience strict mean | Original full strict mean |',
        '| --- | --- | --- | --- | --- | --- |']
    for fraction in fractions:
        entries=[x['result'] for x in result['learning_curves'] if x['fraction']==fraction]
        cells=[]
        for key in ('response_audience/B2','full/B2'):
            vals=[x['models'][key]['sc']['accuracy'] for x in entries]
            cells.append(f'{np.mean(vals):.1%} ({min(vals):.1%}–{max(vals):.1%})')
        strict=[np.mean([x['models'][key]['all_strict_preferences']['accuracy'] for x in entries]) for key in ('response_audience/B2','full/B2')]
        n=np.mean([c['families'] for x in entries for c in x['training_counts']])
        lines.append(f'| {fraction:.0%} | {n:.1f} | {cells[0]} | {cells[1]} | {strict[0]:.1%} | {strict[1]:.1%} |')
    lines+=['','The curves describe sensitivity to the available training sample and selection rule; they do not justify extrapolating performance beyond this labeled pool. Non-monotonic points can arise from subset composition and discrete SC-based tuning.','',
        '## Scope, verification and reproduction','',
        f"The run completed {result['fits']} optimizer fits. The repository test suite and an independent artifact verification check software correctness and reproduction; they cannot establish annotation correctness. There is still one reviewer account, non-random labeled coverage, no inter-rater agreement, and no new human validation of generated responses. The code-based extension is a more thorough retrospective study, not a fully validated benchmark.",'',
        'Run from the repository root using the private direct-label export and a fresh output directory:','',
        '```sh','OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m hindiprag.robustness \\',
        '  --export HindiPRAG_completed_reviews_devarchith_209_contexts \\',
        '  --output runs/robustness-reproduced',
        'python3 scripts/verify_robustness.py \\',
        '  --export HindiPRAG_completed_reviews_devarchith_209_contexts \\',
        '  --root runs/robustness-reproduced','```','',
        'The protocol is `configs/robustness.json`. Saved private artifacts include every outer model, transformer, inner grid score, optimizer outcome, group assignment and out-of-fold prediction. Public results contain aggregates and the learning-curve figure only. The protocol records input, code and software provenance before fitting. No new API calls or human labels were used.','']
    Path('Report/robustness.md').write_text('\n'.join(lines))
    # Generate a compact course-report section from the same aggregate counts.
    table=[]
    for key,m in primary['models'].items():
        table.append(LABELS[key]+' & '+' & '.join(count(m[k]) for k in ['jra','sc','all_strict_preferences'])+r' \\')
    section=r'''
\section{Retrospective Grouped Robustness}
\label{sec:robustness}
With no further annotation available, we conducted a separately recorded resampling study on all 53 families with direct human A/B votes: 52 complete families and one partial family, 191 strict labels after the disputed-context exclusion, 28 JRA-eligible families and 24 SC-eligible families. Varun's acceptability labels remain a different task. The original held-out experiments are unchanged; pooling their partitions here does not create a fresh confirmation set.

Five outer folds hold out connected template groups. Three inner folds select hyperparameters by pooled SC, then JRA, then strict accuracy, with first-grid-entry tie breaking. All feature fitting is confined to the relevant training fold. Components are constructed on all 200 families before intersecting with direct-label coverage; these 53 families occupy distinct components. Fold assignment uses group sizes, not outcomes. The original grid and optimizer are retained. Seed 731 evaluates all variants; seeds 732/733 repeat only the declared audience-B2 versus full-B2 contrast.

\begin{table*}[t]
\centering\small
\begin{tabular}{lrrr}
\toprule
Representation / objective & JRA & SC & Strict agreement \\
\midrule
'''+ '\n'.join(table)+r'''
\bottomrule
\end{tabular}
\caption{Primary-seed nested out-of-fold results. Each available family is held out once. These are retrospective diagnostics, not an independently validated benchmark.}
\label{tab:robustness}
\end{table*}

The block controls reserve 2,048 audience, 2,048 relationship and 4,096 scenario columns, normalizing each block independently and zeroing omitted blocks. Adding a block cannot change the audience representation. This controls dilution and cross-block collisions together; it does not isolate normalization from hash allocation relative to the original design, and total vector norms change with block inclusion.

'''
    a=primary['models']['response_audience/B2']; b=primary['models']['full/B2']; full=primary['models']['blocked_full/B2']
    section+=f"Audience B2 reaches {count(a['sc'])} SC versus {count(b['sc'])} for original full B2 (Table~\\ref{{tab:robustness}}). Separate full blocks also reach {count(full['sc'])} SC and {count(full['all_strict_preferences'])} strict agreement. Context information therefore need not be removed to recover performance in this run; the shared interaction design is a plausible contributor to the earlier weakness. "
    section+=f"The audience-minus-full SC difference is {interval['difference']*100:.1f} percentage points, with paired component-bootstrap interval [{interval['ci95'][0]*100:.1f},{interval['ci95'][1]*100:.1f}]. This interval is conditional on fitted out-of-fold models and does not include training or model-selection uncertainty. "
    section+='Across seeds 731/732/733, audience B2 SC is '+', '.join(count(r['models']['response_audience/B2']['sc']) for r in result['nested_cv'].values())+'; original full B2 SC is '+', '.join(count(r['models']['full/B2']['sc']) for r in result['nested_cv'].values())+'. Repeated seeds reuse the same families and are not independent replications.\n\n'
    section+=f"Full M2 minus M1 has a small SC difference of {m2['difference']*100:.1f} percentage points, interval [{m2['ci95'][0]*100:.1f},{m2['ci95'][1]*100:.1f}]. This does not establish an invariance benefit or replace the original negative held-out result.\n\n"
    section+=r'''
\begin{figure*}[t]
\centering
\includegraphics[width=0.96\textwidth]{../results/robustness/learning_curves.pdf}
\caption{Learning curves using the primary outer folds. Each smaller training subset gets fresh inner tuning and feature fitting. Lines are means over three nested group-subset seeds; shading is the min--max range, not a confidence interval. The full-data point reuses the primary fit.}
\label{fig:learningcurves}
\end{figure*}

Learning curves retain 25/50/75/100\% of each outer training pool. Three fixed subset seeds define nested group prefixes at the smaller fractions; hyperparameters are reselected inside every subset. Figure~\ref{fig:learningcurves} reports every setting. These curves describe sample sensitivity without extrapolating beyond observed data. Together, nested tuning, split repeats and block controls strengthen the methodological analysis, while prior inspection, limited coverage and single-reviewer supervision remain unresolved limitations.

'''
    p=Path('Report/ecs282_report.tex'); text=p.read_text()
    if '\\label{sec:robustness}' in text:
        start=text.index('\\section{Retrospective Grouped Robustness}')
        end=text.index('\\section{Conclusion and Future Work}',start)
        text=text[:start]+section+'\n'+text[end:]
    else: text=text.replace('\\section{Conclusion and Future Work}',section+'\\section{Conclusion and Future Work}')
    p.write_text(text)
    print('Exported robustness aggregates, figure, and report sections.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True)
    export(p.parse_args().root)
