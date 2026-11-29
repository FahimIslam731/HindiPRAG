"""Explicitly synthetic proof of concept, independent of the human release gate."""
from pathlib import Path
import shutil
import json
from .data import Release, jsonl, read_json, write_json, sha
from .experiment import train_dataset, evaluate_dataset


class WeakDraft:
    # Reuse the fixed-pair input construction, not the human-release constructor.
    examples = Release.examples

    def __init__(self, directory):
        self.path = Path(directory)
        self.manifest = read_json(self.path/'manifest.json')
        if self.manifest.get('status') != 'WEAK_SUPERVISION_POC' or self.manifest.get('supervision') != 'synthetic_rule_based':
            raise ValueError('Expected an explicitly synthetic snapshot.')
        for name in ('families.jsonl','splits.json','synthetic_targets.jsonl'):
            if sha(self.path/name) != self.manifest['files_sha256'][name]:
                raise ValueError('Synthetic snapshot hash mismatch.')
        self.digest = sha(self.path/'manifest.json')
        records = jsonl(self.path/'families.jsonl')
        self.families = {r['family_id']:r for r in records}
        split_manifest = read_json(self.path/'splits.json')
        self.splits = split_manifest['splits']
        flags = jsonl(self.path/'synthetic_targets.jsonl')
        self.flags = {r['family_id']:r for r in flags}
        ids = [fid for members in self.splits.values() for fid in members]
        if set(self.splits) != {'train','validation','test'} or len(ids) != len(set(ids)) or set(ids) != set(self.families) or set(ids) != set(self.flags):
            raise ValueError('Invalid synthetic split coverage.')
        if len(records) != len(self.families) or len(flags) != len(self.flags):
            raise ValueError('Duplicate synthetic family records.')
        groups = {}; assignment = {fid:s for s, members in self.splits.items() for fid in members}
        for f in records:
            split = assignment[f['family_id']]
            if groups.setdefault(f['template_group_id'],split) != split:
                raise ValueError('Template leakage.')
        for a,b in split_manifest.get('conservative_links',[]):
            if assignment[a] != assignment[b]:
                raise ValueError('Overlap-link leakage.')


def run(output, config='configs/ranking.json', draft='data/draft/families.jsonl', splits='data/splits.json'):
    output = Path(output)
    if output.exists():
        raise FileExistsError('Use a new proof-of-concept directory.')
    split_manifest = read_json(splits)
    if sha(draft) != split_manifest['dataset_sha256']:
        raise ValueError('Draft does not match split manifest.')
    records = jsonl(draft)
    flags = []
    assignment = {fid:s for s, members in split_manifest['splits'].items() for fid in members}
    for family in records:
        if not {'A','B'} <= {c['id'] for c in family['candidates']}:
            raise ValueError('A/B candidates missing.')
        fid = family['family_id']
        flags.append({'family_id':fid,'split':assignment[fid],'left_id':'A','right_id':'B',
            'resolved':{f'{a}.{p}':'left' if a=='familiar' else 'right'
                        for a in ('familiar','respectful') for p in ('scenario','paraphrase')},
            'jra_eligible':True,'sc_eligible':True,'jra_exclusion_reasons':[], 'sc_exclusion_reasons':[],
            'label_source':'synthetic_rule_based'})
    snapshot = output/'synthetic-input'; snapshot.mkdir(parents=True,exist_ok=False)
    shutil.copyfile(draft,snapshot/'families.jsonl'); shutil.copyfile(splits,snapshot/'splits.json')
    (snapshot/'synthetic_targets.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in flags),encoding='utf-8')
    write_json(snapshot/'manifest.json',{'status':'WEAK_SUPERVISION_POC','supervision':'synthetic_rule_based',
        'dataset_version':'rule-ab-poc-v1','rule':'A for familiar; B for respectful; same target on paraphrases',
        'candidate_pair':['A','B'],'excluded_candidate':'C','human_judgments_used':0,
        'eligibility':'All families included by construction, not human-validated reversals.',
        'files_sha256':{p.name:sha(p) for p in snapshot.iterdir() if p.is_file()}})
    dataset = WeakDraft(snapshot)
    trained = train_dataset(dataset,output/'models',config)
    evaluated = evaluate_dataset(dataset,output/'models',output/'evaluation')
    report = read_json(output/'evaluation/results.json')
    report['rule_oracle'] = {'description':'Direct application of the labeling rule; tautological reference, not a learned model.',
                           'jra':1.,'sc':1.,'strict_context_accuracy':1.}
    report['limitations'] += ['All targets and eligibility are imposed by one rule; annotation ambiguity is unmeasured.',
        'Candidate C is excluded; this is not the final three-candidate protocol.',
        'Statistical comparisons concern synthetic targets only, not human social appropriateness.']
    write_json(output/'evaluation/results.json',report)
    lines=['# Rule-based proof of concept — synthetic targets only','',
        'No human judgments were used. This run tests pipeline execution and learning of an imposed A/B register rule.', '',
        '**Rule:** choose A for familiar contexts and B for respectful contexts; keep that choice on paraphrases. Candidate C is excluded.', '',
        '**Split:** 120 training / 30 validation / 50 test families. Vocabulary is fitted on training only; hyperparameters are selected on validation only.', '',
        '| Model | Joint reversal agreement | Selective consistency agreement | Context agreement |',
        '| --- | --- | --- | --- |']
    for name in ('B1','B2','M1','M2'):
        m=report['models'][name]
        values=[m['jra'],m['sc'],m['all_strict_preferences']]
        lines.append('| '+name+' | '+' | '.join(f"{v['correct']}/{v['eligible']} ({v['accuracy']:.1%})" for v in values)+' |')
    lines+=['| Labeling-rule oracle (by construction) | 100% | 100% | 100% |','',
        'B1 is the text-based lexical heuristic, distinct from the labeling-rule oracle.', '',
        f"M2 minus M1 on synthetic SC: {report['paired']['sc']['difference']:+.1%}; paired family-bootstrap 95% interval: {report['paired']['sc']['ci95']}; exact McNemar p={report['paired']['sc']['mcnemar_exact_p']:.4g}.", '',
        'These numbers do not establish social appropriateness, naturalness, or human preference accuracy. The rule oracle is perfect because it defines the targets.', '',
        'The complete metrics, per-context predictions, selected configurations, fitted features and weights are saved alongside this summary.', '']
    (output/'summary.md').write_text('\n'.join(lines),encoding='utf-8')
    return {'status':'SYNTHETIC_POC_COMPLETE','output':str(output),'training':trained,'evaluation':evaluated,
            'human_judgments_used':0}
