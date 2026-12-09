"""Verify saved research evidence and compare fresh reproductions; no API calls."""
import argparse
import hashlib
import json
import shutil
import sys
import zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from hindiprag.data import read_json,write_json,sha
from hindiprag.model_judged import ModelJudgedDataset
from hindiprag.generation import rerank_dataset
from hindiprag.generation_judge import run as rate_cached
from hindiprag.judge import digest,parse_answer


def require(condition,message):
    if not condition:raise ValueError(message)


def audit(ai_run,human_run,output):
    output=Path(output)
    require(not output.exists(),'Choose a new audit output directory.')
    output.mkdir(parents=True)
    original=Path('runs/exploratory-completion')
    oldhuman=Path('runs/human-followup-2026-12-08')
    results={}
    sources={}
    def compare_run(old,new):
        a=read_json(old/'evaluation/results.json');b=read_json(new/'evaluation/results.json')
        require(a['models']==b['models'] and a['paired']==b['paired'],'Reproduced metrics differ.')
        sa=read_json(old/'models/selection.json');sb=read_json(new/'models/selection.json')
        require(sa['criterion']==sb['criterion'],'Selection criterion differs.')
        for m in ('B2','M1','M2'):
            require(sa['selected'][m]['parameters']==sb['selected'][m]['parameters'],'Selected parameters differ.')
        with np.load(old/'models/weights.npz') as x,np.load(new/'models/weights.npz') as y:
            require(all(np.array_equal(x[m],y[m]) for m in ('B2','M1','M2')),'Reproduced weights differ.')
        require(sha(old/'models/features.json')==sha(new/'models/features.json'),'Fitted feature representation differs.')
        require(sha(old/'evaluation/predictions.csv')==sha(new/'evaluation/predictions.csv'),'Per-context predictions differ.')
        sources[str(new/'evaluation/results.json')]=sha(new/'evaluation/results.json')
        return 'Exact match: metrics, paired statistics, selected parameters, features, weights and predictions.'
    results['AI_ranking']=compare_run(original/'ranking',Path(ai_run))
    for name in ('human_primary','human_sensitivity'):
        results[name]=compare_run(oldhuman/name,Path(human_run)/name)
    frozenold=read_json(oldhuman/'saved_ai_on_human/results.json')
    frozennew=read_json(Path(human_run)/'saved_ai_on_human/results.json')
    require(frozenold==frozennew,'Saved-model human evaluation differs.')
    results['saved_models_on_human']='Exact evaluation match.'
    public=read_json('results/human_followup/summary.json')
    for name,report in [('saved_ai',frozennew),*[(n,read_json(Path(human_run)/n/'evaluation/results.json')) for n in ('human_primary','human_sensitivity')]]:
        for k in ('models','paired','coverage','supervision'):require(public[name][k]==report[k],'Published human aggregate mismatch.')
    require(read_json('results/exploratory/summary.json')['ranking']==read_json(original/'ranking/evaluation/results.json'),'Published AI aggregate mismatch.')
    results['published_aggregates']='Match saved and reproduced evaluations.'
    count=0
    for root in (original,oldhuman,Path(ai_run),Path(human_run)):
        for p in root.rglob('manifest.json'):
            for name,h in read_json(p).get('files_sha256',{}).items():
                require(Path(name).name==name and sha(p.parent/name)==h,'Artifact manifest mismatch.')
                count+=1
    results['manifest_file_hashes_checked']=count
    # Check all original preference request/response caches against their recorded digest and parser.
    cache_count=0
    for folder in ('runs/automated-judge-2026-12-02/pilot/responses',
                   'runs/automated-judge-openai-2026-12-02/pilot/responses',
                   'runs/exploratory-completion/labels/responses'):
        for p in Path(folder).glob('*.json'):
            record=read_json(p);raw=record['response']
            require(record['response_sha256']==digest(raw),'Judge response changed.')
            require(record['identity']['request_sha256']==digest(record['request']),'Judge request changed.')
            require(raw['choices'][0]['finish_reason']=='stop','Unfinished preference response.')
            require(parse_answer(raw['choices'][0]['message']['content'],record['identity']['aliases'])==record['judgment'],'Normalized preference changed.')
            cache_count+=1
    require(cache_count==944,'Unexpected number of preference cache records.')
    results['preference_caches_verified']=cache_count
    # Recompute actual selections from weights and all 180 cached generated responses.
    dataset=ModelJudgedDataset(original/'ranking/model-input')
    dataset.generation_ids=read_json('data/generation_subset.json')['family_ids']
    rerank_dataset(dataset,original/'ranking/models',original/'generation-test',output/'reranked')
    require(read_json(output/'reranked/selections.json')==read_json(original/'generation-test-reranked/selections.json'),'Generated selections differ.')
    results['reranking']='All 180 selected system-context outputs reproduced from the shared 180-candidate pools.'
    # Copy caches before replaying analysis; a missing response must fail rather than call an API.
    shutil.copytree(original/'generation-ratings',output/'generation-ratings')
    def no_api(*args):raise RuntimeError('Missing cache: network inference is forbidden in this audit.')
    rebuilt=rate_cached(original/'generation-test-reranked',output/'generation-ratings',backend=no_api)
    require(rebuilt==read_json(original/'generation-ratings/results.json'),'Generation rating statistics differ.')
    require(read_json(output/'generation-ratings/ratings.json')==read_json(original/'generation-ratings/ratings.json'),'Per-output generation ratings differ.')
    results['generation_ratings']='All 60 cached rating responses and 180 mapped ratings replayed; means and paired intervals match.'
    with zipfile.ZipFile('artifacts/hindiprag-exploratory.zip') as z:
        require(z.testzip() is None,'Corrupt archive.')
        index=json.loads(z.read('ARTIFACT_INDEX.json'))
        require(set(z.namelist())==set(index)|{'ARTIFACT_INDEX.json'},'Unindexed archive files.')
        for name,h in index.items():
            path=Path(name)
            require(not path.is_absolute() and '..' not in path.parts,'Unsafe archive path.')
            require(hashlib.sha256(z.read(name)).hexdigest()==h,'Archive file checksum mismatch.')
            require(not path.name.startswith('.env') and 'HindiPRAG_completed_reviews_' not in name and 'HindiPRAG_private_backup_' not in name,'Private export in public archive.')
        results['archive_index_entries_verified']=len(index)
    require(sha('artifacts/hindiprag-exploratory.zip')==Path('artifacts/hindiprag-exploratory.sha256').read_text().split()[0],'Archive checksum mismatch.')
    results['status']='PASS'
    results['source_sha256']=sources
    results['audit_code_sha256']=sha(__file__)
    write_json(output/'audit.json',results)
    print(json.dumps(results,indent=2))
    return results


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ai-run',required=True);parser.add_argument('--human-run',required=True);parser.add_argument('--output',required=True)
    args=parser.parse_args();audit(args.ai_run,args.human_run,args.output)
