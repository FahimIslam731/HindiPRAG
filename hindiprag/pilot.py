"""Single-reviewer pilot analysis; never creates a frozen release or test labels."""
import csv
from collections import Counter
from pathlib import Path
import numpy as np
from scipy.sparse import csr_matrix, vstack
from scripts import annotations
from .data import read_json, write_json, jsonl, sha
from .features import Features
from .model import fit, heuristic_scores

CANDIDATES = ('A', 'B', 'C')


def top_set(row):
    choice = row['preferred_candidate_id']
    if choice in CANDIDATES:
        return {choice}
    if choice == 'tie':
        return set(row['tied_candidate_ids'].split('|'))
    return set()


def pair_outcome(row, left, right):
    top = top_set(row)
    if left in top and right in top:
        return 'tie'
    if left in top:
        return 'left'
    if right in top:
        return 'right'
    return 'unknown'  # Winning third candidate does not order the other two.


def components(families, links):
    parent = {fid:fid for fid in families}
    def find(fid):
        if parent[fid] != fid:
            parent[fid] = find(parent[fid])
        return parent[fid]
    def union(a,b):
        x,y=find(a),find(b); parent[max(x,y)] = min(x,y)
    first = {}
    for fid, family in families.items():
        group=family['template_group_id']
        if group in first:
            union(fid, first[group])
        else:
            first[group]=fid
    for a,b in links:
        union(a,b)
    return {fid:find(fid) for fid in families}


def make_rows(preferences, families):
    rows=[]
    for p in preferences:
        family=families[p['family_id']]; context=family['contexts'][p['audience']]
        candidates={c['id']:c['text'] for c in family['candidates']}
        for cid in CANDIDATES:
            rows.append(dict(context=context[p['phrasing']],relationship=context['relationship'],
                             audience=p['audience'],response=candidates[cid]))
    return rows


def strict_pairs(preferences):
    """Only top-set members > nonmembers, never arbitrary ordering within either set."""
    pairs=[]
    for i,row in enumerate(preferences):
        top=top_set(row)
        for winner in sorted(top):
            for loser in sorted(set(CANDIDATES)-top):
                pairs.append((3*i+CANDIDATES.index(winner),3*i+CANDIDATES.index(loser)))
    return pairs


def summarize_predictions(preferences, guesses):
    result={}
    for name, predicate in [('all_resolved',lambda t:bool(t)),('informative',lambda t:0<len(t)<3),
                            ('single_winner',lambda t:len(t)==1),('partial_tie',lambda t:len(t)==2),
                            ('all_three_tied',lambda t:len(t)==3)]:
        selected=[(p,g) for p,g in zip(preferences,guesses) if predicate(top_set(p))]
        correct=sum(g in top_set(p) for p,g in selected)
        result[name]={'correct':correct,'contexts':len(selected),'accuracy':correct/len(selected) if selected else None}
    return result


def run(preferences_path, ratings_path, output, config_path='configs/pilot.json'):
    output=Path(output)
    if output.exists():
        raise FileExistsError('Use a new pilot experiment directory.')
    # The shared sheet can contain unanswered expansion/template rows after
    # the completed pilot. Skip only entirely unanswered records; partially
    # filled annotations must still pass the normal strict validation.
    imported=annotations.analyze([preferences_path],[ratings_path],allow_blank=True)
    prefs=sorted(imported['preferences'],key=lambda r:(r['family_id'],r['audience'],r['phrasing']))
    reviewers={r['annotator_id'] for r in prefs}
    if len(reviewers)!=1 or {r['annotator_id'] for r in imported['ratings']} != reviewers:
        raise ValueError('This exploratory mode requires one consistent reviewer, not adjudicated or pooled labels.')
    families={r['family_id']:r for r in jsonl('data/draft/families.jsonl')}
    split_manifest=read_json('data/splits.json')
    if sha('data/draft/families.jsonl')!=split_manifest['dataset_sha256']:
        raise ValueError('Draft/split hash mismatch.')
    fids=sorted({r['family_id'] for r in prefs})
    if not fids or not set(fids)<={f'F{i:03}' for i in range(1,25)} or not set(fids)<=set(split_manifest['splits']['train']):
        raise ValueError('Only the original training-partition pilot may enter this analysis.')
    expected={(fid,a,p) for fid in fids for a in ('familiar','respectful') for p in ('scenario','paraphrase')}
    lookup={(r['family_id'],r['audience'],r['phrasing']):r for r in prefs}
    if set(lookup)!=expected or imported['coverage']['rating_reviewer_prompts_complete']!=len(expected):
        raise ValueError('Pilot requires complete four-context preferences and all candidate ratings.')
    comp=components(families,split_manifest.get('conservative_links',[]))
    groups=sorted({comp[fid] for fid in fids})
    if len(groups)<2:
        raise ValueError('Need at least two independent template components.')
    config=read_json(config_path)
    if not np.isfinite(config['rho']) or config['rho']<=0:
        raise ValueError('rho must be positive.')
    all_rows=make_rows(prefs,families)
    guesses={name:[None]*len(prefs) for name in ('B2_grouped_oof','B1_lexical','always_A','always_B','always_C')}
    folds=[]; predictions=[]
    for group in groups:
        train_ids=[i for i,p in enumerate(prefs) if comp[p['family_id']]!=group]
        test_ids=[i for i,p in enumerate(prefs) if comp[p['family_id']]==group]
        train_prefs=[prefs[i] for i in train_ids]; heldout=[prefs[i] for i in test_ids]
        train_rows=make_rows(train_prefs,families); test_rows=make_rows(heldout,families)
        features=Features(**config['features']).fit(train_rows)
        x=features.transform(train_rows); pairs=strict_pairs(train_prefs)
        if not pairs:
            raise ValueError('A training fold has no strict comparisons; cannot train B2.')
        preference=vstack([x[a]-x[b] for a,b in pairs],format='csr')
        empty=csr_matrix((0,x.shape[1]))
        weights,opt=fit((preference,empty,empty),{'rho':config['rho']},**config['optimization'])
        scores=np.asarray(features.transform(test_rows)@weights).reshape(-1,3)
        lexical=heuristic_scores(test_rows).reshape(-1,3)
        fold={'group':group,'train_family_ids':sorted({p['family_id'] for p in train_prefs}),
              'heldout_family_ids':sorted({p['family_id'] for p in heldout}),
              'strict_training_pairs':len(pairs),'optimization':opt}
        folds.append(fold)
        for j,i in enumerate(test_ids):
            guesses['B2_grouped_oof'][i]=CANDIDATES[int(np.argmax(scores[j]))]
            guesses['B1_lexical'][i]=CANDIDATES[int(np.argmax(lexical[j]))]
            for cid in CANDIDATES:
                guesses['always_'+cid][i]=cid
            p=prefs[i]
            predictions.append({'family_id':p['family_id'],'audience':p['audience'],'phrasing':p['phrasing'],
                'heldout_group':group,'human_top_set':'|'.join(sorted(top_set(p))),
                'B2_prediction':guesses['B2_grouped_oof'][i],'B1_prediction':guesses['B1_lexical'][i],
                **{f'score_{cid}':float(scores[j,k]) for k,cid in enumerate(CANDIDATES)}})
    pair_reports={}
    for pair in [('A','B'),('C','B')]:
        reversals=[]; consistent=[]
        for fid in fids:
            valid=all(pair_outcome(lookup[(fid,a,'scenario')],*pair)==outcome
                      for a,outcome in [('familiar','left'),('respectful','right')])
            if valid:
                reversals.append(fid)
                if all(pair_outcome(lookup[(fid,a,'paraphrase')],*pair)==outcome
                       for a,outcome in [('familiar','left'),('respectful','right')]):
                    consistent.append(fid)
        pair_reports['-'.join(pair)]={'context_outcomes':dict(Counter(pair_outcome(r,*pair) for r in prefs)),
                                     'single_reviewer_reversal_family_ids':reversals,
                                     'single_reviewer_sc_family_ids':consistent,
                                     'note':'Descriptive logical implications, not an approved fixed-pair release.'}
    agreement=sum(top_set(lookup[(fid,a,'scenario')])==top_set(lookup[(fid,a,'paraphrase')])
                  for fid in fids for a in ('familiar','respectful'))
    report={'status':'EXPLORATORY_SINGLE_REVIEWER_PILOT','supervision':'human_top_set_single_reviewer',
        'family_count':len(fids),'context_count':len(prefs),'rating_count':len(imported['ratings']),
        'reviewer_count':len(reviewers),'inter_rater_agreement':None,'config':config,
        'source_sha256':{'preferences':sha(preferences_path),'ratings':sha(ratings_path),
                         'dataset':sha('data/draft/families.jsonl'),'splits':sha('data/splits.json'),
                         'config':sha(config_path),'analysis_code':sha(__file__)},
        'choices':dict(Counter(r['preferred_candidate_id'] for r in prefs)),
        'top_set_sizes':dict(Counter(str(len(top_set(p))) for p in prefs)),
        'original_paraphrase_agreement':{'matching':agreement,'comparisons':2*len(fids)},
        'strict_comparisons_entailed':len(strict_pairs(prefs)), 'pair_diagnostics':pair_reports,
        'folds':folds,'models':{name:summarize_predictions(prefs,g) for name,g in guesses.items()},
        'uniform_random_expected':{subset:sum(len(top_set(p))/3 for p in prefs if pred(top_set(p)))/sum(pred(top_set(p)) for p in prefs)
            for subset,pred in [('all_resolved',lambda t:bool(t)),('informative',lambda t:0<len(t)<3)]
            if any(pred(top_set(p)) for p in prefs)},
        'limitations':['One reviewer; no independent replication or adjudication.',
            'Convenience pilot entirely within training partition, not the final validation/test experiment.',
            'All-three ties make any top-1 choice correct; informative-context and single-winner scores are reported separately.',
            'Fixed rho=0.01; no hyperparameter selection, test-based tuning or significance claim.',
            'Only entailed top-set-over-nonmember comparisons train B2; ties are not converted to strict labels.',
            'No M1/M2 experiment: too few pilot reversals, and final pair policy remains undocumented.',
            'Best-of-three ties are treated as a top set for this exploratory analysis; this does not establish a final pair-policy approval.',
            'Deterministic score-tie break: A then B then C; correct means selected candidate is in the reviewer top set.']}
    output.mkdir(parents=True,exist_ok=False)
    write_json(output/'results.json',report)
    with (output/'oof_predictions.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(predictions[0]));writer.writeheader();writer.writerows(predictions)
    lines=['# Human pilot: exploratory single-reviewer results','',
        f"{len(fids)} pilot families; {len(prefs)} contexts; {len(imported['ratings'])} candidate ratings; {len(groups)} held-out template-component folds.",'',
        'Top-set membership accuracy (a tied acceptable response counts as correct):','',
        '| Model | All contexts | Informative contexts (not all-three ties) | Single winner |',
        '| --- | --- | --- | --- |']
    for name,result in report['models'].items():
        cells=[]
        for key in ('all_resolved','informative','single_winner'):
            m=result[key];cells.append(f"{m['correct']}/{m['contexts']} ({m['accuracy']:.1%})" if m['contexts'] else 'N/A')
        lines.append('| '+name+' | '+' | '.join(cells)+' |')
    lines+=['','This is pilot cross-validation against one reviewer, not the original held-out JRA/SC experiment.',
            'The constant-candidate baselines are references, not settings chosen after seeing held-out results.',
            'No fabricated judgments or synthetic targets were used. Source annotation files and fixed splits are unchanged.','']
    (output/'summary.md').write_text('\n'.join(lines),encoding='utf-8')
    return {'status':report['status'],'families':len(fids),'folds':len(groups),'output':str(output),'models':report['models']}
