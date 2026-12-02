"""Train against separately stored AI judgments, never a human FROZEN release."""
from pathlib import Path
import json
import shutil
from .data import Release, read_json, write_json, jsonl, sha
from .pilot import pair_outcome, components
from .experiment import train_dataset, evaluate_dataset


class ModelJudgedDataset:
    examples = Release.examples

    def __init__(self, directory):
        self.path=Path(directory);self.manifest=read_json(self.path/'manifest.json')
        if self.manifest.get('status')!='MODEL_JUDGE_EXPERIMENT' or self.manifest.get('supervision')!='model_judged':
            raise ValueError('Expected an explicitly AI-judged input snapshot.')
        for name in ('families.jsonl','splits.json','model_pair_outcomes.jsonl'):
            if sha(self.path/name)!=self.manifest['files_sha256'][name]:raise ValueError('Input snapshot changed.')
        self.digest=sha(self.path/'manifest.json')
        records=jsonl(self.path/'families.jsonl')
        self.families={r['family_id']:r for r in records}
        sm=read_json(self.path/'splits.json');self.splits=sm['splits']
        flags=jsonl(self.path/'model_pair_outcomes.jsonl');self.flags={r['family_id']:r for r in flags}
        flat=[fid for ids in self.splits.values() for fid in ids]
        if set(self.splits)!={'train','validation','test'} or len(flat)!=len(set(flat)) or set(flat)!=set(self.families) or set(flat)!=set(self.flags):
            raise ValueError('Invalid split coverage.')
        if len(records)!=len(self.families) or len(flags)!=len(self.flags):raise ValueError('Duplicate family records.')
        linked=components(self.families,sm.get('conservative_links',[]));buckets={}
        for split,ids in self.splits.items():
            for fid in ids:
                if buckets.setdefault(linked[fid],split)!=split:raise ValueError('Template/overlap group leakage.')
        if not {f'F{i:03}' for i in range(1,25)}<=set(self.splits['train']):raise ValueError('Pilot split changed.')


def build_inputs(labels_dir,output):
    labels_dir=Path(labels_dir);output=Path(output)
    manifest=read_json(labels_dir/'manifest.json');protocol=read_json(labels_dir/'protocol.json')
    if manifest.get('status')!='MODEL_JUDGED' or manifest.get('supervision')!='model_judged':raise ValueError('Expected completed AI labels.')
    if sha(labels_dir/'model_judgments.jsonl')!=manifest['labels_sha256'] or sha(labels_dir/'protocol.json')!=manifest['protocol_sha256']:
        raise ValueError('AI labels/protocol changed.')
    data=Path('data/draft/families.jsonl');splits=Path('data/splits.json');split_manifest=read_json(splits)
    if sha(data)!=manifest['source_sha256'] or sha(data)!=split_manifest['dataset_sha256']:raise ValueError('Dataset version mismatch.')
    pair=protocol['config']['experiment_pair']
    if len(pair)!=2 or len(set(pair))!=2 or not set(pair)<={'A','B','C'}:raise ValueError('Invalid prespecified pair.')
    records=jsonl(data);ids={r['family_id'] for r in records};labels=jsonl(labels_dir/'model_judgments.jsonl')
    keyed={(r['family_id'],r['audience'],r['phrasing']):r for r in labels}
    expected={(fid,a,p) for fid in ids for a in ('familiar','respectful') for p in ('scenario','paraphrase')}
    if len(labels)!=len(keyed) or set(keyed)!=expected:raise ValueError('Missing or duplicate model judgments.')
    assignment={fid:s for s,members in split_manifest['splits'].items() for fid in members}
    flags=[]
    for fid in sorted(ids):
        resolved={};unknown=[]
        for a in ('familiar','respectful'):
            for p in ('scenario','paraphrase'):
                row=keyed[(fid,a,p)]
                if row.get('label_source')!='model_judgment':raise ValueError('Mixed human/synthetic/AI label sources.')
                choice=row['preferred_candidate_id']
                tied=row.get('tied_candidate_ids','')
                if choice not in ('A','B','C','tie','none','unclear'):raise ValueError('Invalid model choice.')
                if choice=='tie':
                    top=tied.split('|')
                    if len(top)<2 or top!=sorted(set(top)) or not set(top)<={'A','B','C'}:raise ValueError('Invalid model tie set.')
                elif tied:raise ValueError('Unexpected tie members.')
                outcome=pair_outcome(row,*pair)
                if outcome=='unknown':
                    unknown.append(f'{a}.{p}')
                    outcome=choice if choice in ('none','unclear') else 'unclear'
                resolved[f'{a}.{p}']=outcome
        jra=resolved['familiar.scenario']=='left' and resolved['respectful.scenario']=='right'
        sc=jra and resolved['familiar.paraphrase']=='left' and resolved['respectful.paraphrase']=='right'
        flags.append({'family_id':fid,'split':assignment[fid],'left_id':pair[0],'right_id':pair[1],
            'resolved':resolved,'jra_eligible':jra,'sc_eligible':sc,'label_source':'model_judgment',
            'unknown_pair_contexts':unknown,
            'jra_exclusion_reasons':[] if jra else ['judge_originals_not_strict_reversal'],
            'sc_exclusion_reasons':[] if sc else ['judge_four_contexts_not_strict_consistent_reversal']})
    output.mkdir(parents=True,exist_ok=False)
    shutil.copyfile(data,output/'families.jsonl');shutil.copyfile(splits,output/'splits.json')
    (output/'model_pair_outcomes.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in flags),encoding='utf-8')
    result={'status':'MODEL_JUDGE_EXPERIMENT','supervision':'model_judged','dataset_version':'automated-judge-v1',
        'human_judgments_used_as_training_labels':0,'experiment_pair':pair,
        'source_manifest_sha256':sha(labels_dir/'manifest.json'),'model_identity':protocol['config']['model_identity'],
        'files_sha256':{p.name:sha(p) for p in output.iterdir() if p.is_file()},
        'denominators':{s:{m:sum(r[m+'_eligible'] for r in flags if r['split']==s) for m in ('jra','sc')} for s in assignment.values()},
        'limitations':['AI preferences and eligibility, not human ground truth.',
                       'An unselected pair remains unordered when the third candidate wins.',
                       'Agreement with the same judge used for supervision measures judge imitation.']}
    write_json(output/'manifest.json',result)
    return ModelJudgedDataset(output)


def run(labels_dir,output,config='configs/ranking.json'):
    output=Path(output)
    if output.exists():raise FileExistsError('Use a new automated-label experiment directory.')
    dataset=build_inputs(labels_dir,output/'model-input')
    denominators=dataset.manifest['denominators']
    if (not denominators['validation']['sc'] or not denominators['train']['jra']) and read_json(config).get('exploratory_fallback') != 'strict_context_accuracy':
        result={'status':'INSUFFICIENT_JUDGE_REVERSALS','denominators':denominators,
                'reason':'The prespecified matched comparison cannot be selected/trained; no labels were forced.'}
        write_json(output/'status.json',result);return result
    trained=train_dataset(dataset,output/'models',config)
    evaluated=evaluate_dataset(dataset,output/'models',output/'evaluation')
    result={'status':'MODEL_JUDGED_EXPERIMENT_COMPLETE','training':trained,'evaluation':evaluated,
            'human_judgments_used_as_training_labels':0,'denominators':denominators}
    write_json(output/'status.json',result);return result
