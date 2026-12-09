"""Recorded, exploratory feature ablation on the available direct human labels."""
import argparse
import copy
from pathlib import Path
import numpy as np
from .data import read_json,write_json,sha
from .features import Features
from .human_followup import HumanSubset,evaluate
from .experiment import train_dataset,load_run
from .model import matrices,predict
from .metrics import comparison


def run(export,output,protocol='configs/feature_ablation.json'):
    output=Path(output)
    if output.exists():raise FileExistsError('Use a fresh ablation directory.')
    plan=read_json(protocol);config=read_json(plan['base_config'])
    if plan['variants']!=['response_only','response_audience','full']:raise ValueError('Unexpected ablation variants.')
    dataset=HumanSubset(export,include_conflict=False)
    output.mkdir(parents=True)
    write_json(output/'protocol.json',dict(plan=plan,human_manifest=dataset.manifest,
        plan_sha256=sha(protocol),base_config_sha256=sha(plan['base_config']),
        sources_sha256={p.name:sha(p) for p in Path(__file__).parent.glob('*.py')},
        previous_human_results_sha256=sha('runs/human-followup-2026-12-08/human_primary/evaluation/results.json')))
    summaries={};gaps={};diagnostics={}
    trainrows=dataset.examples('train');testrows=dataset.examples('test')
    trainflags=[dataset.flags[f] for f in dataset.splits['train']]
    testflags=[dataset.flags[f] for f in dataset.splits['test']]
    for variant in plan['variants']:
        root=output/variant;root.mkdir()
        cfg=copy.deepcopy(config);cfg['features']['feature_set']=variant
        write_json(root/'config.json',cfg)
        train_dataset(dataset,root/'models',root/'config.json')
        features,weights,_=load_run(dataset,root/'models')
        result=evaluate(dataset,features,weights,root/'evaluation')
        selection=read_json(root/'models/selection.json')
        mats=matrices(features,trainrows,trainflags)
        summaries[variant]={k:result[k] for k in ('models','paired','coverage','supervision')}
        summaries[variant]['selected_parameters']={m:t['parameters'] for m,t in selection['selected'].items()}
        gaps[variant]={m:predict(features,testrows,w) for m,w in weights.items()}
        diagnostics[variant]=dict(feature_dimensions=int(mats[0].shape[1]),strict_training_pairs=int(mats[0].shape[0]),
            reversal_constraints=int(mats[1].shape[0]),invariance_rows=int(mats[2].shape[0]),
            nonzero_invariance_values=int(np.count_nonzero(mats[2].data)),
            M1_M2_weights_identical=bool(np.array_equal(weights['M1'],weights['M2'])),
            test_mean_absolute_paraphrase_gap_change={m:float(np.mean(np.abs(g[:,[0,2]]-g[:,[1,3]]))) for m,g in gaps[variant].items()})
        if variant!='full' and diagnostics[variant]['nonzero_invariance_values']!=0:
            raise ValueError('Reduced representation unexpectedly depends on paraphrase wording.')
        print(variant,{m:result['models'][m]['sc'] for m in ('B2','M1','M2')},flush=True)
    old=Path('runs/human-followup-2026-12-08/human_primary')
    previous=read_json(old/'evaluation/results.json')
    if summaries['full']['models']!=previous['models'] or summaries['full']['paired']!=previous['paired']:
        raise ValueError('Full-feature control did not reproduce the earlier human experiment.')
    with np.load(old/'models/weights.npz') as a,np.load(output/'full/models/weights.npz') as b:
        if any(not np.array_equal(a[m],b[m]) for m in ('B2','M1','M2')):raise ValueError('Full-feature control weights changed.')
    if sha(old/'models/features.json')!=sha(output/'full/models/features.json'):raise ValueError('Full-feature serialization changed.')
    contrasts={}
    for variant in ('response_only','response_audience'):
        contrasts[variant+'_minus_full']={}
        for model in ('B2','M1','M2'):
            c=comparison(testflags,{'M1':gaps['full'][model],'M2':gaps[variant][model]},bootstrap_samples=10000)
            contrasts[variant+'_minus_full'][model]=c['paired']
    summary=dict(status='COMPLETED',date=plan['date'],protocol_sha256=sha(output/'protocol.json'),
        coverage=dataset.coverage,variants=summaries,diagnostics=diagnostics,
        exploratory_feature_contrasts=contrasts,full_control_exact_reproduction=True,
        limitations=[plan['interpretation'],
            'Different numbers of features and interaction normalization can affect optimization as well as information access.',
            'Response-only reversal is impossible; reduced variants have identically zero paraphrase loss.',
            'Raw exploratory contrast p-values are not adjusted for multiple comparisons and are not confirmatory.',
            'Observed stability without correctness is not successful selective consistency.'])
    write_json(output/'summary.json',summary)
    return summary


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export',required=True);parser.add_argument('--output',required=True)
    parser.add_argument('--protocol',default='configs/feature_ablation.json')
    args=parser.parse_args();run(args.export,args.output,args.protocol)
