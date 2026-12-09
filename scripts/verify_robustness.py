#!/usr/bin/env python3
"""Recompute nested-CV predictions and metrics from saved portable artifacts."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from hindiprag.data import read_json, write_json, sha
from hindiprag.features import Features
from hindiprag.human_followup import HumanSubset
from hindiprag.robustness import Runner, grouped_folds, paired_group_interval
from hindiprag.model import predict, heuristic
from hindiprag.metrics import summary


def verify(export,root):
    root=Path(root); protocol=read_json(root/'protocol.json'); plan=protocol['plan']
    dataset=HumanSubset(export); final=read_json(root/'summary.json')
    if dataset.manifest!=protocol['human_manifest']: raise ValueError('Human inputs changed.')
    for p,h in protocol['provenance']['source_sha256'].items():
        if sha(p)!=h: raise ValueError('Source changed: '+p)
    if sha('configs/robustness.json')!=protocol['plan_sha256']: raise ValueError('Protocol changed.')
    runs=sorted(p for p in root.iterdir() if p.is_dir() and (p/'folds.json').exists())
    model_count=metric_count=0; hashes={}
    for directory in runs:
        splits=read_json(directory/'folds.json'); ids=splits['ids']; groups=splits['groups']
        result=read_json(directory/'summary.json')
        expected=grouped_folds(ids,groups,plan['outer_folds'],result['seed'])
        if splits['test_folds']!=expected: raise ValueError('Outer folds changed.')
        runner=Runner(dataset,groups,protocol['base_config'],plan,root)
        flags=runner.flags(ids); positions={f:i for i,f in enumerate(ids)}
        with np.load(directory/'oof_predictions.npz') as archived:
            for fold,test in enumerate(expected):
                for variant in (directory/f'fold-{fold}').iterdir():
                    selected=read_json(variant/'selection.json'); train=selected['train']
                    if selected['test']!=test or set(train)&set(test): raise ValueError('Invalid fold assignment.')
                    if {groups[f] for f in train}&{groups[f] for f in test}: raise ValueError('Outer group leakage.')
                    inner_seen=[]
                    for inner in selected['inner_folds']:
                        a,b=inner['train'],inner['validation']; inner_seen.extend(b)
                        if set(a)&set(b) or set(a)|set(b)!=set(train): raise ValueError('Invalid inner partition.')
                        if {groups[f] for f in a}&{groups[f] for f in b}: raise ValueError('Inner group leakage.')
                    if sorted(inner_seen)!=sorted(train): raise ValueError('Inner coverage duplicated/missing.')
                    # Refit only the feature transformer to verify train-only IDF/vocabulary.
                    state=read_json(variant/'features.json')
                    refit=Features(**protocol['base_config']['features'],feature_set=variant.name).fit(runner.rows(train))
                    if refit.state()!=state: raise ValueError('Feature fitting provenance mismatch.')
                    features=Features.from_state(state)
                    with np.load(variant/'weights.npz') as weights,np.load(variant/'predictions.npz') as stored:
                        for model,w in weights.items():
                            key=variant.name+'/'+model
                            gaps=predict(features,runner.rows(test),w)
                            np.testing.assert_allclose(gaps,stored[key],rtol=0,atol=1e-12)
                            np.testing.assert_allclose(gaps,archived[key][[positions[f] for f in test]],rtol=0,atol=1e-12)
                            if summary(runner.flags(test),gaps)!=result['fold_scores'][fold][key]: raise ValueError('Fold metric mismatch.')
                            model_count+=1
            baselines=dict(B1=heuristic(runner.rows(ids)),always_A=np.ones((len(ids),4)),always_B=-np.ones((len(ids),4)))
            for key,gaps in archived.items():
                if key in baselines: np.testing.assert_array_equal(gaps,baselines[key])
                if summary(flags,gaps)!=result['models'][key]: raise ValueError('Pooled metric mismatch.')
                metric_count+=1
            paired=paired_group_interval(flags,archived['response_audience/B2'],archived['full/B2'],groups,plan['bootstrap_samples'],result['seed'])
            if paired!=result['primary_contrast']: raise ValueError('Interval mismatch.')
        if directory.name.startswith('cv-'):
            if final['nested_cv'][directory.name[3:]]!=result: raise ValueError('Final CV export mismatch.')
        else:
            _,fraction,seed=directory.name.split('-')
            entry=next(x for x in final['learning_curves'] if x['fraction']==float(fraction) and x['subset_seed']==int(seed))
            if entry['result']!=result: raise ValueError('Final curve export mismatch.')
    for p in sorted(root.rglob('*')):
        if p.is_file() and p.name!='verification.json': hashes[str(p.relative_to(root))]=sha(p)
    record=dict(status='PASS',runs=len(runs),recomputed_outer_models=model_count,recomputed_pooled_metrics=metric_count,
        checks=['Outer and inner connected-group isolation','Unique exhaustive out-of-fold coverage',
                'Train-only feature vocabulary and IDF refit','Saved weights reproduce predictions',
                'Fold and pooled metrics recomputed','Baselines recomputed','Paired group intervals recomputed',
                'Aggregate exports match run-level results','Input and source hashes unchanged'],
        artifacts_sha256=hashes)
    write_json(root/'verification.json',record)
    print({k:v for k,v in record.items() if k!='artifacts_sha256'})
    return record


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--export',required=True);p.add_argument('--root',required=True)
    a=p.parse_args();verify(a.export,a.root)
