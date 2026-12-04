"""Build a private, single-reviewer exploratory snapshot from original CSVs.

The output contains reviewer data and must remain outside the repository.
Existing annotation validators should also be run; this script does not alter
or relax the frozen-release gate. No direct A/B judgment is inferred.
"""
import argparse
import collections
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def top(row):
    choice = row['preferred_candidate_id']
    return frozenset(row['tied_candidate_ids'].split('|')) if choice == 'tie' else frozenset([choice])

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--dev-preferences', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True, help='new private output directory')
    args = p.parse_args()
    if args.output.exists():
        raise SystemExit('Output already exists; refusing to overwrite')
    vpath = ROOT / 'pilot/varun/preferences.csv'
    rpath = ROOT / 'pilot/varun/candidate_ratings.csv'
    families = {f['family_id']: f for f in json.loads((ROOT/'data/draft/families.json').read_text())}
    splits = json.loads((ROOT/'data/splits.json').read_text())['splits']
    split = {fid: name for name, ids in splits.items() for fid in ids}
    varun, dev, ratings = read_csv(vpath), read_csv(args.dev_preferences), read_csv(rpath)
    assert len(varun) == 96 and len(dev) == 120 and len(ratings) == 288
    rows = varun + dev
    assert {r['annotator_id'] for r in varun} == {'varun'} and {r['annotator_id'] for r in dev} == {'devarchith'}
    assert {r['family_id'] for r in varun} == {f'F{i:03}' for i in range(1,25)}
    assert {r['family_id'] for r in dev} == {f'F{i:03}' for i in range(25,55)}
    keys = [(r['family_id'],r['audience'],r['phrasing']) for r in rows]
    assert len(keys) == len(set(keys)) == 216
    for row in rows:
        f = families[row['family_id']]; context = f['contexts'][row['audience']]
        assert row['phrasing'] in ('scenario','paraphrase') and row['prompt_text'] == context[row['phrasing']]
        assert row['relationship'] == context['relationship'] and row['topic'] == f['topic'] and row['template_group_id'] == f['template_group_id']
        assert row['preferred_candidate_id'] in ('A','B','C','tie','none','unclear')
        if row['preferred_candidate_id'] == 'tie': assert top(row) <= {'A','B','C'} and len(top(row)) >= 2
        else: assert not row['tied_candidate_ids']
    flags = [r for r in dev if r['preferred_candidate_id'] in ('A','B','C') and r['decision_rationale'].split(';')[0].strip().lower() == 'equally preferred']
    assert len(flags) == 24
    flagged = {(r['family_id'],r['audience'],r['phrasing']) for r in flags}
    valid = [r for r in rows if (r['family_id'],r['audience'],r['phrasing']) not in flagged]
    bykey = {(r['family_id'],r['audience'],r['phrasing']):r for r in valid}
    consistency = collections.Counter()
    for fid in sorted({r['family_id'] for r in rows}):
        for audience in ('familiar','respectful'):
            a,b = (bykey.get((fid,audience,phrase)) for phrase in ('scenario','paraphrase'))
            if a and b: consistency['eligible'] += 1; consistency['matches'] += top(a) == top(b)
    # A/B relation logically entailed by top sets only; C-only, none and unclear are unordered.
    def pair(r):
        s=top(r)
        if s == {'A'} or s == {'A','C'}: return 'A'
        if s == {'B'} or s == {'B','C'}: return 'B'
        if 'A' in s and 'B' in s: return 'tie'
        return 'unordered'
    reversals = []
    for fid in sorted({r['family_id'] for r in rows}):
        fam = [bykey.get((fid,a,p)) for a in ('familiar','respectful') for p in ('scenario','paraphrase')]
        if all(fam) and pair(fam[0]) == pair(fam[1]) and pair(fam[2]) == pair(fam[3]) and {pair(fam[0]),pair(fam[2])} == {'A','B'}: reversals.append(fid)
    summary = {'scope':'single-reviewer exploratory; no adjudication; flagged rows excluded from strict analysis',
        'source_sha256':{'dev_preferences':digest(args.dev_preferences),'varun_preferences':digest(vpath),'varun_ratings':digest(rpath),'dataset':digest(ROOT/'data/draft/families.json'),'splits':digest(ROOT/'data/splits.json')},
        'coverage':{'families':54,'contexts':216,'varun_contexts':96,'devarchith_contexts':120,'ambiguous_contexts':len(flags),'unflagged_contexts':len(valid),'families_by_split':dict(collections.Counter(split[fid] for fid in {r['family_id'] for r in rows})),'contexts_by_split':dict(collections.Counter(split[r['family_id']] for r in rows))},
        'recorded_preference_distribution':dict(collections.Counter(r['preferred_candidate_id'] for r in rows)),
        'dev_recorded_choices_including_flagged':dict(collections.Counter(r['preferred_candidate_id'] for r in dev)),
        'unflagged_preference_distribution':dict(collections.Counter(r['preferred_candidate_id'] for r in valid)),
        'varun_ratings_distributions':{k:dict(collections.Counter(r[k] for r in ratings)) for k in ('naturalness_1_to_5','meaning_fidelity','register_fit')},
        'explicit_ab':'unavailable', 'derived_ab_unflagged':dict(collections.Counter(pair(r) for r in valid)),
        'original_paraphrase_top_set_consistency_unflagged':dict(consistency), 'derived_ab_strict_reversal_families_unflagged':reversals}
    args.output.mkdir(parents=True)
    (args.output/'summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
    snapshot = [{'record':r,'split':split[r['family_id']],'strict_preference_status':'requires_human_clarification' if (r['family_id'],r['audience'],r['phrasing']) in flagged else 'single_reviewer_unadjudicated'} for r in rows]
    (args.output/'preferences-snapshot-v1.json').write_text(json.dumps(snapshot,indent=2,ensure_ascii=False)+'\n')
    with (args.output/'correction-review.csv').open('w',encoding='utf-8',newline='') as f:
        fields=['family_id','audience','phrasing','prompt_text','candidate_A','candidate_B','candidate_C','preferred_candidate_id','decision_rationale','annotator_id','annotated_at','human_clarification']
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
        for row in flags:
            candidates={c['id']:c['text'] for c in families[row['family_id']]['candidates']}
            w.writerow({**{k:row[k] for k in fields if k in row},**{f'candidate_{k}':v for k,v in candidates.items()},'human_clarification':''})
    print(json.dumps(summary,indent=2,ensure_ascii=False))
if __name__ == '__main__': main()
