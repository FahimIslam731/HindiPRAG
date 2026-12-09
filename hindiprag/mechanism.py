"""Factorial interaction controls, repeated objectives, and label sensitivity."""
import argparse
from pathlib import Path
import numpy as np
from .data import read_json,write_json,jsonl,sha,CONTEXTS
from .experiment import provenance
from .features import Features
from .human_followup import HumanSubset
from .robustness import Runner,grouped_folds,paired_group_interval
from .model import matrices,fit,predict
from .metrics import summary,outcomes,TIE_TOLERANCE
from .pilot import components


def mechanism(flags,a,b):
    a=np.asarray(a);b=np.asarray(b)
    signs=lambda x:np.where(x>TIE_TOLERANCE,1,np.where(x < -TIE_TOLERANCE,-1,0))
    sa,sb=signs(a),signs(b); strict=np.zeros_like(sa,dtype=bool); expected=np.zeros_like(sa)
    for i,f in enumerate(flags):
        for j,(aud,phr) in enumerate(CONTEXTS):
            value={'left':1,'right':-1}.get(f['resolved'][aud+'.'+phr])
            if value is not None: strict[i,j]=True;expected[i,j]=value
    ac,bc=sa==expected,sb==expected
    eligible=np.array([f['sc_eligible'] for f in flags]);oa=outcomes(flags,a)['sc'];ob=outcomes(flags,b)['sc']
    # Gap diagnostics use complete annotated audience pairs, including non-strict
    # outcomes but excluding missing/disputed contexts; counts explicitly reported.
    complete=np.array([[all(f['resolved'][aud+'.'+p]!='unclear' for p in ('scenario','paraphrase'))
                        for aud in ('familiar','respectful')] for f in flags])
    da=np.abs(a[:,[0,2]]-a[:,[1,3]]);db=np.abs(b[:,[0,2]]-b[:,[1,3]])
    return dict(contexts=int(a.size),strict_contexts=int(strict.sum()),choice_changes=int((sa!=sb).sum()),
        strict_choice_changes=int(((sa!=sb)&strict).sum()),
        strict_fixes=int((~ac&bc&strict).sum()),strict_regressions=int((ac&~bc&strict).sum()),
        sc_gains=int((~oa&ob&eligible).sum()),sc_losses=int((oa&~ob&eligible).sum()),
        complete_audience_pairs=int(complete.sum()),
        mean_absolute_gap_change_M1=float(da[complete].mean()),mean_absolute_gap_change_M2=float(db[complete].mean()),
        pairs_with_smaller_gap=int(((db<da)&complete).sum()),
        complete_pair_choice_flip_M1=int(((sa[:,0::2]!=sa[:,1::2])&complete).sum()),
        complete_pair_choice_flip_M2=int(((sb[:,0::2]!=sb[:,1::2])&complete).sum()))


def condition_run(dataset,groups,config,plan,output,seed,condition,base_folds):
    ids=sorted(dataset.families); flags=[dataset.flags[f] for f in ids]
    runner=Runner(dataset,groups,config,plan,output); positions={f:i for i,f in enumerate(ids)}
    variants=plan['models'] if condition=='primary' else plan['sensitivity_models']
    predictions={v+'/'+m:np.zeros((len(ids),4)) for v,ms in variants.items() for m in ms}
    predictions['full/M2_matched']=np.zeros((len(ids),4)); records=[]
    for i,original_test in enumerate(base_folds):
        test=[f for f in original_test if f in positions];train=sorted(set(ids)-set(test))
        for variant,models in variants.items():
            target=output/f'fold-{i}'/variant
            found=runner.train_selected(train,test,variant,models,seed+i+100,target)
            if variant=='full':
                selection=read_json(target/'selection.json')['selected']
                parameters=dict(selection['M1']['parameters'],mu_inv=selection['M2']['parameters']['mu_inv'])
                features=Features.from_state(read_json(target/'features.json'))
                w,opt=fit(matrices(features,runner.rows(train),runner.flags(train)),parameters,**config['optimization']);runner.fits+=1
                found['full/M2_matched']=predict(features,runner.rows(test),w)
                np.savez_compressed(target/'matched_weights.npz',M2_matched=w)
                write_json(target/'matched.json',dict(parameters=parameters,optimization=opt))
            for key,gaps in found.items():predictions[key][[positions[f] for f in test]]=gaps
        records.append(dict(train=train,test=test))
        print(condition,seed,'fold',i+1,'fits',runner.fits,flush=True)
    result=dict(seed=seed,condition=condition,families=len(ids),fits=runner.fits,
        models={k:summary(flags,g) for k,g in predictions.items()},
        M2_vs_M1=mechanism(flags,predictions['full/M1'],predictions['full/M2']),
        matched_M2_vs_M1=mechanism(flags,predictions['full/M1'],predictions['full/M2_matched']))
    contrasts={'audience_minus_full':('response_audience/B2','full/B2'),
               'M2_minus_M1':('full/M2','full/M1'),'matched_M2_minus_M1':('full/M2_matched','full/M1')}
    if condition=='primary':
        contrasts.update(shared_normalization=('factor_shared_block/B2','factor_shared_global/B2'),
            split_normalization=('factor_split_block/B2','factor_split_global/B2'),
            global_hash_allocation=('factor_split_global/B2','factor_shared_global/B2'),
            block_hash_allocation=('factor_split_block/B2','factor_shared_block/B2'))
    result['contrasts']={k:paired_group_interval(flags,predictions[a],predictions[b],groups,plan['bootstrap_samples'],seed) for k,(a,b) in contrasts.items()}
    write_json(output/'summary.json',result);write_json(output/'folds.json',dict(ids=ids,groups=groups,folds=records))
    np.savez_compressed(output/'oof_predictions.npz',**predictions)
    return result


def run(export,output,protocol='configs/mechanism.json'):
    output=Path(output)
    if output.exists():raise FileExistsError('Use a fresh run directory.')
    plan=read_json(protocol);config=read_json(plan['base_config']);data=HumanSubset(export)
    families={f['family_id']:f for f in jsonl('data/draft/families.jsonl')}
    groups=components(families,read_json('data/splits.json').get('conservative_links',[]))
    output.mkdir(parents=True)
    write_json(output/'protocol.json',dict(plan=plan,plan_sha256=sha(protocol),base_config=config,
        human_manifest=data.manifest,provenance=provenance(data)))
    results={};total=0
    for condition in ['primary']+plan['sensitivities']:
        dataset=HumanSubset(export,include_conflict=condition=='include_disputed')
        if condition=='complete_only':
            # HumanSubset marks missing annotations unclear; this fixed export's
            # only incomplete family is F107. Do not treat excluded F069 as missing.
            del dataset.families['F107'];del dataset.flags['F107']
        for seed in plan['seeds']:
            folds=grouped_folds(sorted(data.families),groups,plan['outer_folds'],seed)
            key=condition+'-'+str(seed)
            results[key]=condition_run(dataset,groups,config,plan,output/key,seed,condition,folds)
            total+=results[key]['fits']
    report=dict(status='COMPLETED_RETROSPECTIVE',fits=total,protocol_sha256=sha(output/'protocol.json'),runs=results,
        limitations=[plan['interpretation'],'Single reviewer account; no independent human validation.',
          'Factorial hash allocation changes collision structure and bin allocation together; normalization comparisons preserve the chosen hashing scheme.',
          'Matched M2 is a diagnostic using inner-selected mu, not a newly tuned primary model.'])
    write_json(output/'summary.json',report)
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--export',required=True);p.add_argument('--output',required=True)
    a=p.parse_args();run(a.export,a.output)
