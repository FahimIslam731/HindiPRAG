"""Late single-reviewer direct A/B experiments; never a FROZEN human release."""
import argparse
import csv
from collections import Counter
from pathlib import Path
import numpy as np
from .data import Release,CONTEXTS,read_json,write_json,jsonl,sha
from .experiment import train_dataset,load_run
from .model_judged import ModelJudgedDataset
from .model import predict,heuristic
from .metrics import comparison
from .pilot import components
from scripts.annotations import analyze,load_csv


class HumanSubset:
    examples=Release.examples

    def __init__(self, export, include_conflict=False):
        export=Path(export)
        pref=export/'HindiPRAG_preferences_devarchith.csv'
        ratings=export/'HindiPRAG_candidate_ratings_devarchith.csv'
        pairs=export/'HindiPRAG_pairwise_devarchith.csv'
        validated=analyze([pref],[ratings])
        preferences={(r['family_id'],r['audience'],r['phrasing']):r for r in validated['preferences']}
        rows=load_csv(pairs);index={}
        for r in rows:
            key=tuple(r[k] for k in ('family_id','audience','phrasing'))
            if key in index or key not in preferences:raise ValueError('Duplicate or unmatched direct comparison.')
            if [r['left_id'],r['right_id']]!=['A','B'] or r['outcome'] not in ('left','right','tie','none','unclear'):
                raise ValueError('Invalid direct pair.')
            if r['annotator_id']!=preferences[key]['annotator_id'] or not r['rationale'].strip():raise ValueError('Reviewer/rationale mismatch.')
            index[key]=r
        if set(index)!=set(preferences):raise ValueError('Direct comparison coverage mismatch.')
        if len({r['annotator_id'] for r in rows}) != 1:
            raise ValueError('Expected one reviewer account for this single-reviewer experiment.')
        rated=Counter((r['family_id'],r['audience'],r['phrasing']) for r in validated['ratings'])
        if set(rated)!=set(index) or any(n!=3 for n in rated.values()):raise ValueError('Incomplete candidate ratings.')
        candidates={}
        for r in validated['ratings']:
            key=tuple(r[k] for k in ('family_id','audience','phrasing'))
            if r['annotator_id'] != index[key]['annotator_id']:
                raise ValueError('Candidate-rating reviewer differs from the direct comparison.')
            candidates.setdefault(key,set()).add(r['candidate_id'])
        if any(ids != {'A','B','C'} for ids in candidates.values()):
            raise ValueError('Each context requires one rating for each of A/B/C.')
        families={r['family_id']:r for r in jsonl('data/draft/families.jsonl')}
        split_manifest=read_json('data/splits.json')
        if split_manifest['dataset_sha256']!=sha('data/draft/families.jsonl'):raise ValueError('Split source changed.')
        full=split_manifest['splits']
        flat=[f for ids in full.values() for f in ids]
        if set(full) != {'train','validation','test'} or len(flat) != len(set(flat)) or set(flat) != set(families):
            raise ValueError('Invalid or duplicated split coverage.')
        if not {f'F{i:03}' for i in range(1,25)} <= set(full['train']):
            raise ValueError('Original human pilot must remain in training.')
        assignment={f:s for s,ids in full.items() for f in ids}
        linked=components(families,split_manifest.get('conservative_links',[]));groups={}
        for f,s in assignment.items():
            if groups.setdefault(linked[f],s)!=s:raise ValueError('Template leakage.')
        self.families={f:families[f] for f in sorted({k[0] for k in index})}
        self.splits={s:[f for f in ids if f in self.families] for s,ids in full.items()}
        self.flags={}
        conflict=('F069','familiar','scenario')
        for fid in self.families:
            resolved={f'{a}.{p}':index.get((fid,a,p),{}).get('outcome','unclear') for a,p in CONTEXTS}
            if fid==conflict[0] and not include_conflict:resolved['familiar.scenario']='unclear'
            jra=resolved['familiar.scenario']=='left' and resolved['respectful.scenario']=='right'
            sc=jra and resolved['familiar.paraphrase']=='left' and resolved['respectful.paraphrase']=='right'
            self.flags[fid]=dict(family_id=fid,split=assignment[fid],left_id='A',right_id='B',resolved=resolved,
                jra_eligible=jra,sc_eligible=sc,jra_exclusion_reasons=[] if jra else ['not_strict_human_reversal'],
                sc_exclusion_reasons=[] if sc else ['not_four_context_strict_human_reversal'])
        self.manifest=dict(status='SINGLE_REVIEWER_EXPLORATORY',supervision='human_direct_single_reviewer',
            dataset_version='late-direct-AB-2026-12-08',include_conflict=include_conflict,
            sources={p.name:sha(p) for p in (pref,ratings,pairs)},dataset_sha256=sha('data/draft/families.jsonl'),
            splits_sha256=sha('data/splits.json'),reviewer_ids=sorted({r['annotator_id'] for r in rows}),
            limitations=['Account ID is devarchith; actual paid reviewer identity/independence not established by these files.',
                        'One reviewer per context; no inter-rater agreement or adjudicated benchmark.',
                        'Test subset was inspected before this exploratory follow-up; grid/splits unchanged.',
                        'Varun top-set labels are not treated as direct pairwise votes.'])
        from .judge import digest
        self.digest=digest(self.manifest)
        self.coverage={s:dict(families=len(ids),complete_families=sum(all((f,a,p) in index for a,p in CONTEXTS) for f in ids),
            contexts=sum((f,a,p) in index for f in ids for a,p in CONTEXTS),
            outcomes=dict(Counter(v for f in ids for v in self.flags[f]['resolved'].values())),
            jra=sum(self.flags[f]['jra_eligible'] for f in ids),sc=sum(self.flags[f]['sc_eligible'] for f in ids)) for s,ids in self.splits.items()}


def evaluate(dataset, features, weights, output):
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    flags=[dataset.flags[f] for f in dataset.splits['test']]
    rows=dataset.examples('test')
    preds={m:predict(features,rows,w) for m,w in weights.items()}
    preds['B1']=heuristic(rows)
    preds['always_A']=np.ones((len(flags),4));preds['always_B']=-np.ones((len(flags),4))
    result=comparison(flags,preds,bootstrap_samples=10000)
    result.update(supervision='human_direct_single_reviewer',coverage=dataset.coverage,
        human_manifest=dataset.manifest,test_family_ids=dataset.splits['test'],
        eligibility={m:[f['family_id'] for f in flags if f[m+'_eligible']] for m in ('jra','sc')})
    write_json(output/'results.json',result)
    # Predictions and actual votes stay in ignored runs/, not public aggregate exports.
    with (output/'predictions.csv').open('w',newline='') as file:
        writer=csv.writer(file);writer.writerow(['family_id','audience','phrasing','model','score_gap','human_direct_outcome'])
        for i,f in enumerate(flags):
            for j,(a,p) in enumerate(CONTEXTS):
                for m,gaps in preds.items():writer.writerow([f['family_id'],a,p,m,gaps[i,j],f['resolved'][a+'.'+p]])
    return result


def run(export, output):
    output=Path(output)
    if output.exists():raise FileExistsError('Use a fresh follow-up directory.')
    output.mkdir(parents=True)
    dataset=HumanSubset(export)
    # Record choices before any new fitting or follow-up scoring.
    write_json(output/'protocol.json',dict(status='EXPLORATORY_HUMAN_FOLLOWUP',human=dataset.manifest,
        config_sha256=sha('configs/ranking.json'),code_sha256=sha(__file__),
        comparisons=['Saved AI-trained models: no refit/reselection','Human-only training, F069 disputed context excluded','Sensitivity: direct F069 vote retained'],
        human_data_policy='No source edits, no votes inferred from acceptability sets, incomplete contexts remain unknown.'))
    original=ModelJudgedDataset('runs/exploratory-completion/ranking/model-input')
    features,weights,_=load_run(original,'runs/exploratory-completion/ranking/models')
    evaluate(dataset,features,weights,output/'saved_ai_on_human')
    for name,include in [('human_primary',False),('human_sensitivity',True)]:
        data=HumanSubset(export,include)
        root=output/name;root.mkdir()
        write_json(root/'human_manifest.json',data.manifest)
        train_dataset(data,root/'models','configs/ranking.json')
        features,weights,_=load_run(data,root/'models')
        result=evaluate(data,features,weights,root/'evaluation')
        print(name,{m:result['models'][m] for m in ('M1','M2')},flush=True)
    write_json(output/'status.json',dict(status='COMPLETED',coverage=dataset.coverage,tests='Separate software test log'))
    return output


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--export',required=True);p.add_argument('--output',required=True)
    a=p.parse_args();print(run(a.export,a.output))
