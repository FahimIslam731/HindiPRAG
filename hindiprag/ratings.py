"""Prepare two blinded generation-rating packets and summarize genuine ratings."""
import csv
from pathlib import Path

import numpy as np
from sklearn.metrics import cohen_kappa_score

from .data import read_json, write_json, sha

DIMENSIONS = ['appropriateness_1_to_5', 'fidelity_1_to_5', 'naturalness_1_to_5']
FIELDS = ['item_id', 'relationship', 'context', 'response', 'reviewer_id', *DIMENSIONS, 'rationale']


def prepare(selections_dir, output):
    source = Path(selections_dir); manifest = read_json(source/'manifest.json')
    if manifest.get('status') != 'RERANKED' or manifest.get('selections_sha256') != sha(source/'selections.json'):
        raise ValueError('Expected intact reranked outputs.')
    selections = read_json(source/'selections.json')
    keys = {(r['family_id'], r['audience'], r['system']) for r in selections}
    contexts = {(r['family_id'], r['audience']) for r in selections}
    if len(keys) != len(selections) or keys != {(f,a,s) for f,a in contexts for s in ('B0','M1','M2')}:
        raise ValueError('Expected B0/M1/M2 output for every context.')
    output = Path(output).resolve()
    root = Path(__file__).resolve().parents[1]
    if output == root or root in output.parents:
        raise ValueError('Reviewer packets/crosswalks must be outside the public repository.')
    output.mkdir(parents=True, exist_ok=False)
    rng = np.random.default_rng(731)
    maps = {}; files = {}
    for slot in (1,2):
        mapping = {}; folder = output/f'reviewer{slot}'; folder.mkdir()
        path = folder/'ratings.csv'
        with path.open('w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS); writer.writeheader()
            for position, index in enumerate(rng.permutation(len(selections))):
                row = selections[int(index)]; alias = f'R{slot}-{position+1:04}'
                mapping[alias] = row
                writer.writerow(dict(item_id=alias, relationship=row['relationship'], context=row['context'],
                                     response=row['response'], reviewer_id='', rationale='', **{d:'' for d in DIMENSIONS}))
        files[str(path.relative_to(output))] = sha(path); maps[f'reviewer{slot}'] = mapping
    write_json(output/'coordinator_map.json', {'selections_sha256':sha(source/'selections.json'),
        'maps':maps, 'assignment_files_sha256':files, 'seed':731})
    return {'status':'PREPARED', 'items_per_reviewer':len(selections), 'total_ratings':2*len(selections),
            'output':str(output), 'note':'Distribute only each reviewer folder; keep coordinator_map.json private.'}


def analyze(map_path, reviewer1, reviewer2, output, bootstrap_samples=10000, seed=731):
    mapping = read_json(map_path)['maps']
    by_slot = {}; identities = []
    for slot, path in [('reviewer1',reviewer1), ('reviewer2',reviewer2)]:
        expected = mapping[slot]; rows = {}
        with Path(path).open(encoding='utf-8-sig', newline='') as f:
            reader = csv.DictReader(f)
            if reader.fieldnames != FIELDS:
                raise ValueError('Rating columns differ from the prepared assignment.')
            for row in reader:
                alias = row['item_id']
                if alias not in expected or alias in rows:
                    raise ValueError('Unknown or duplicate rating item.')
                original = expected[alias]
                if any(row[k] != original[k] for k in ('relationship','context','response')):
                    raise ValueError('Rated prompt/response was changed.')
                if not row['reviewer_id'].strip() or not row['rationale'].strip():
                    raise ValueError('Reviewer ID and rationale required for every actual rating.')
                if any(row[d] not in {'1','2','3','4','5'} for d in DIMENSIONS):
                    raise ValueError('Incomplete/invalid ratings; all dimensions require integers 1–5.')
                rows[alias] = row
        if set(rows) != set(expected):
            raise ValueError('Missing genuine generation ratings; no aggregate results written.')
        ids = {r['reviewer_id'].strip() for r in rows.values()}
        if len(ids) != 1:
            raise ValueError('Each packet must contain one genuine reviewer ID.')
        identities.append(next(iter(ids)))
        by_slot[slot] = {(expected[k]['family_id'],expected[k]['audience'],expected[k]['system']):r for k,r in rows.items()}
    if identities[0] == identities[1]:
        raise ValueError('Two distinct reviewers required; identity alone does not establish independence.')
    if set(by_slot['reviewer1']) != set(by_slot['reviewer2']):
        raise ValueError('Reviewers did not rate the same outputs.')
    family_ids = sorted({k[0] for k in by_slot['reviewer1']})
    if not family_ids or bootstrap_samples < 1:
        raise ValueError('Empty rating population or invalid resampling count.')
    rng = np.random.default_rng(seed); sample = rng.integers(0,len(family_ids),(bootstrap_samples,len(family_ids)))
    result = {'families':len(family_ids), 'ratings':sum(len(v) for v in by_slot.values()),
        'bootstrap_unit':'family, averaging both relationships and both raters within each family',
        'seed':seed, 'bootstrap_samples':bootstrap_samples, 'dimensions':{}, 'agreement':{},
        'source_sha256':{'coordinator_map':sha(map_path),'reviewer1':sha(reviewer1),'reviewer2':sha(reviewer2)},
        'limitations':['1–5 scales are ordinal; means are descriptive.',
                       'Blinding cannot hide recognizable wording; identical selected responses may appear multiple times.',
                       'Reviewer independence and proficiency require separate human verification.']}
    keys = sorted(by_slot['reviewer1'])
    for dimension in DIMENSIONS:
        system_values = {}
        for system in ('B0','M1','M2'):
            system_values[system] = np.array([np.mean([int(by_slot[slot][(fid,a,system)][dimension])
                for slot in ('reviewer1','reviewer2') for a in ('familiar','respectful')]) for fid in family_ids])
        result['dimensions'][dimension] = {s:{'mean':float(v.mean()),
            'ci95':np.quantile(v[sample].mean(axis=1),[.025,.975]).tolist()} for s,v in system_values.items()}
        for left,right in [('M2','M1'),('M1','B0'),('M2','B0')]:
            v = system_values[left]-system_values[right]
            result['dimensions'][dimension][left+'_minus_'+right] = {'mean':float(v.mean()),
                'ci95':np.quantile(v[sample].mean(axis=1),[.025,.975]).tolist()}
        x = [int(by_slot['reviewer1'][k][dimension]) for k in keys]
        y = [int(by_slot['reviewer2'][k][dimension]) for k in keys]
        kappa = None if len(set(x+y)) == 1 else float(cohen_kappa_score(x,y,labels=[1,2,3,4,5],weights='quadratic'))
        result['agreement'][dimension] = {'exact_agreement':float(np.mean(np.array(x)==np.array(y))),
            'quadratic_weighted_kappa':kappa if kappa is None or np.isfinite(kappa) else None,
            'items':len(keys), 'note':'Kappa undefined when there is no variation.'}
    output = Path(output)
    if output.exists():
        raise FileExistsError('Refusing to overwrite rating analysis.')
    output.parent.mkdir(parents=True,exist_ok=True); write_json(output,result)
    return {'status':'ANALYZED','output':str(output),'families':len(family_ids),'ratings':result['ratings']}
