"""Explicitly authorized weak-target expansion, separate from original pilot gate."""
from pathlib import Path
import json
from .data import read_json, write_json, jsonl, sha
from .judge import execute, requests_for


def expand(pilot_dir, output, plan='configs/completion_protocol.json', backend=None):
    pilot_dir, output = Path(pilot_dir), Path(output)
    decision = read_json(plan)
    if decision['status'] != 'EXPLORATORY_WEAK_SUPERVISION_PROTOCOL':
        raise ValueError('An explicit exploratory protocol is required.')
    report = read_json(pilot_dir/'pilot_results.json')
    original = read_json(pilot_dir/'protocol.json')
    if report['protocol_sha256'] != sha(pilot_dir/'protocol.json'):
        raise ValueError('Pilot protocol changed.')
    for name, expected in report['response_sha256'].items():
        if Path(name).name != name or sha(pilot_dir/'responses'/name) != expected:
            raise ValueError('Pilot evidence changed.')
    if original['dataset_sha256'] != sha('data/draft/families.jsonl'):
        raise ValueError('Dataset changed.')
    if decision['pair'] != original['config']['experiment_pair']:
        raise ValueError('Do not switch pairs after inspecting labels.')
    protocol = {**original, 'status':'EXPLORATORY_WEAK_SUPERVISION_PROTOCOL',
        'scope_decision':decision, 'scope_decision_sha256':sha(plan),
        'original_pilot_status':report['status'], 'original_pilot_results_sha256':sha(pilot_dir/'pilot_results.json'),
        'expansion_source_sha256':sha(__file__)}
    if output.exists():
        if read_json(output/'protocol.json') != protocol:
            raise ValueError('Expansion protocol changed; use a new directory.')
    else:
        output.mkdir(parents=True); write_json(output/'protocol.json',protocol)
    families={r['family_id']:r for r in jsonl('data/draft/families.jsonl')}
    pilot_ids=[f'F{i:03}' for i in range(1,25)]
    # Reparse existing pilot responses through the same cache-validation path.
    rows=execute([(*k,False) for k in requests_for(families,pilot_ids)],families,original['config'],pilot_dir/'responses',backend)
    rows+=execute([(*k,False) for k in requests_for(families,sorted(set(families)-set(pilot_ids)))],families,original['config'],output/'responses',backend)
    if len(rows)!=800:raise ValueError('Incomplete labels.')
    labels=[]
    for row in rows:
        i,j=row['identity'],row['judgment']
        labels.append({**{k:i[k] for k in ('family_id','audience','phrasing')},
            'preferred_candidate_id':j['preferred'][0] if len(j['preferred'])==1 else ('tie' if j['preferred'] else j['decision']),
            'tied_candidate_ids':'|'.join(j['preferred']) if len(j['preferred'])>1 else '',
            'decision_rationale':j['rationale'],'label_source':'model_judgment',
            'model_identity':original['config']['model_identity']})
    (output/'model_judgments.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in labels))
    write_json(output/'manifest.json',dict(status='MODEL_JUDGED',supervision='model_judged',
        exploratory=True,original_pilot_status=report['status'],human_judgments_used_as_training_labels=0,
        source_sha256=sha('data/draft/families.jsonl'),labels_sha256=sha(output/'model_judgments.jsonl'),
        protocol_sha256=sha(output/'protocol.json'),contexts=len(labels),
        pilot_results_sha256=sha(pilot_dir/'pilot_results.json'),
        response_sha256={p.name:sha(p) for p in sorted((output/'responses').glob('*.json'))}))
    return {'status':'MODEL_JUDGED','contexts':len(labels),'exploratory':True}
