#!/usr/bin/env python3
"""Verify saved mechanism experiments without trusting exported aggregates."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from hindiprag.data import read_json,write_json,sha
from hindiprag.experiment import grid
from hindiprag.features import Features
from hindiprag.human_followup import HumanSubset
from hindiprag.robustness import Runner,grouped_folds,selection_key,paired_group_interval
from hindiprag.mechanism import mechanism
from hindiprag.metrics import summary
from hindiprag.model import predict


def verify(export,root):
    root=Path(root); protocol=read_json(root/'protocol.json');plan=protocol['plan'];config=protocol['base_config']
    final=read_json(root/'summary.json'); count=0;legacy=0;hashes={};control_differences={}
    for p,h in protocol['provenance']['source_sha256'].items():
        if sha(p)!=h:raise ValueError('Changed source: '+p)
    if sha('configs/mechanism.json')!=protocol['plan_sha256']:raise ValueError('Changed plan.')
    for name,result in final['runs'].items():
        path=root/name;split=read_json(path/'folds.json');ids=split['ids'];groups=split['groups'];condition=result['condition']
        data=HumanSubset(export,include_conflict=condition=='include_disputed')
        if condition=='primary' and data.manifest!=protocol['human_manifest']:raise ValueError('Changed human input.')
        base_ids=sorted(data.families)
        if condition=='complete_only':del data.families['F107'];del data.flags['F107']
        if sorted(data.families)!=ids:raise ValueError('Unexpected condition coverage.')
        expected=grouped_folds(base_ids,groups,plan['outer_folds'],result['seed'])
        runner=Runner(data,groups,config,plan,path);position={f:i for i,f in enumerate(ids)}
        with np.load(path/'oof_predictions.npz') as oof:
            seen=[]
            for i,fold in enumerate(split['folds']):
                train,test=fold['train'],fold['test'];seen.extend(test)
                if test!=[f for f in expected[i] if f in position]:raise ValueError('Outer folds changed.')
                if set(train)!=set(ids)-set(test):raise ValueError('Invalid training set.')
                if {groups[f] for f in train}&{groups[f] for f in test}:raise ValueError('Outer leakage.')
                for variant in (path/f'fold-{i}').iterdir():
                    selected=read_json(variant/'selection.json')
                    if selected['train']!=train or selected['test']!=test:raise ValueError('Model split differs.')
                    inner_seen=[]
                    for inner in selected['inner_folds']:
                        a,b=inner['train'],inner['validation'];inner_seen.extend(b)
                        if set(a)|set(b)!=set(train) or set(a)&set(b):raise ValueError('Inner partition invalid.')
                        if {groups[f] for f in a}&{groups[f] for f in b}:raise ValueError('Inner group leakage.')
                    if sorted(inner_seen)!=sorted(train):raise ValueError('Inner coverage invalid.')
                    for model,chosen in selected['selected'].items():
                        best=max(range(len(chosen['inner_scores'])),key=lambda j:selection_key(chosen['inner_scores'][j]))
                        if best!=chosen['selected_grid_index'] or list(grid(config,model))[best]!=chosen['parameters']:
                            raise ValueError('Model selection mismatch.')
                    state=read_json(variant/'features.json')
                    features=Features(**config['features'],feature_set=variant.name).fit(runner.rows(train))
                    if features.state()!=state:raise ValueError('Train-only feature refit mismatch.')
                    with np.load(variant/'weights.npz') as weights:
                        for model,w in weights.items():
                            gaps=predict(features,runner.rows(test),w)
                            np.testing.assert_allclose(gaps,oof[variant.name+'/'+model][[position[f] for f in test]],rtol=0,atol=1e-12)
                            count+=1
                    if variant.name=='full':
                        matched=read_json(variant/'matched.json')['parameters']
                        expected_params=dict(selected['selected']['M1']['parameters'],mu_inv=selected['selected']['M2']['parameters']['mu_inv'])
                        if matched!=expected_params:raise ValueError('Matched objective changed other parameters.')
                        with np.load(variant/'matched_weights.npz') as weights:
                            gaps=predict(features,runner.rows(test),weights['M2_matched'])
                            np.testing.assert_allclose(gaps,oof['full/M2_matched'][[position[f] for f in test]],rtol=0,atol=1e-12)
                            count+=1
            if sorted(seen)!=ids:raise ValueError('OOF coverage invalid.')
            flags=runner.flags(ids)
            for model,gaps in oof.items():
                if summary(flags,gaps)!=result['models'][model]:raise ValueError('Aggregate metric mismatch.')
            contrasts={'audience_minus_full':('response_audience/B2','full/B2'),
                'M2_minus_M1':('full/M2','full/M1'),'matched_M2_minus_M1':('full/M2_matched','full/M1')}
            if condition=='primary':
                contrasts.update(shared_normalization=('factor_shared_block/B2','factor_shared_global/B2'),
                    split_normalization=('factor_split_block/B2','factor_split_global/B2'),
                    global_hash_allocation=('factor_split_global/B2','factor_shared_global/B2'),
                    block_hash_allocation=('factor_split_block/B2','factor_shared_block/B2'))
            for label,(a,b) in contrasts.items():
                interval=paired_group_interval(flags,oof[a],oof[b],groups,plan['bootstrap_samples'],result['seed'])
                if interval!=result['contrasts'][label]:raise ValueError('Paired interval mismatch.')
            if mechanism(flags,oof['full/M1'],oof['full/M2'])!=result['M2_vs_M1']:raise ValueError('Mechanism mismatch.')
            if mechanism(flags,oof['full/M1'],oof['full/M2_matched'])!=result['matched_M2_vs_M1']:raise ValueError('Matched mechanism mismatch.')
            if condition=='primary':
                control_differences[str(result['seed'])]=float(np.max(np.abs(oof['factor_shared_global/B2']-oof['full/B2'])))
                if result['models']['factor_shared_global/B2']!=result['models']['full/B2']:raise ValueError('Equivalent full control metric mismatch.')
                old=Path('runs/robustness-2026-12-09')/('cv-'+str(result['seed']))/'oof_predictions.npz'
                if old.exists():
                    with np.load(old) as previous:
                        for model in previous.files:
                            if model in oof:
                                np.testing.assert_allclose(previous[model],oof[model],rtol=0,atol=1e-12);legacy+=1
        if read_json(path/'summary.json')!=result:raise ValueError('Export mismatch.')
    for p in root.rglob('*'):
        if p.is_file() and p.name!='verification.json':hashes[str(p.relative_to(root))]=sha(p)
    result=dict(status='PASS',verified_outer_models=count,legacy_prediction_arrays_reproduced=legacy,
        shared_global_vs_legacy_max_gap_difference=control_differences,
        checks=['Condition-specific input coverage','Fixed outer folds, filtered only for complete-only sensitivity',
                'No inner/outer group leakage','Train-only feature refit','Saved weights reproduce OOF predictions',
                'Inner-only hyperparameter selection','Matched objective holds rho/lambda fixed',
                'Metrics and gap/choice diagnostics recomputed','Original overlapping runs reproduce'],artifacts_sha256=hashes)
    write_json(root/'verification.json',result);print({k:v for k,v in result.items() if k!='artifacts_sha256'})


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--export',required=True);p.add_argument('--root',required=True)
    a=p.parse_args();verify(a.export,a.root)
