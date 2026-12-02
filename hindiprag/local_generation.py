"""Pinned local llama.cpp Qwen generation for the exploratory AI-label dataset."""
import argparse
import json
import time
import urllib.request
from pathlib import Path
from .data import read_json, sha, write_json
from .model_judged import ModelJudgedDataset
from .generation import generate_dataset, rerank_dataset


class LocalQwenBackend:
    def __init__(self, setup, base_url='http://127.0.0.1:8766/v1'):
        setup=Path(setup); model=read_json(setup/'model.json')
        if sha(setup/'model.gguf') != model['sha256']:
            raise ValueError('Generator weights changed.')
        self.base_url=base_url
        self.environment={'backend':'llama.cpp b12921 / 08dc1cea9',
            'model_distribution':model, 'device':'Metal', 'quantization':'Q8_0',
            'adapter_sha256':sha(__file__),
            'memory_note':'Client process RSS excludes the separate inference server.'}

    def __call__(self, message, seed):
        payload=dict(model='qwen-generator',messages=[dict(role='user',content=message)],
            temperature=.7,top_p=.8,top_k=20,max_tokens=64,seed=seed,
            chat_template_kwargs={'enable_thinking':False})
        request=urllib.request.Request(self.base_url+'/chat/completions',
            data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
        start=time.monotonic()
        with urllib.request.urlopen(request,timeout=180) as response:
            raw=json.load(response)
        choice=raw['choices'][0]
        if choice['finish_reason'] not in ('stop','length'):
            raise ValueError('Unexpected generation termination.')
        text=choice['message'].get('content')
        if not isinstance(text,str):raise ValueError('Missing generated text.')
        return dict(text=text.strip(),new_tokens=raw['usage']['completion_tokens'],
            hit_token_cap=choice['finish_reason']=='length',seconds=time.monotonic()-start,
            raw_response=raw)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--experiment',required=True)
    parser.add_argument('--setup',default='runs/generator-setup')
    parser.add_argument('--output',required=True)
    parser.add_argument('--pilot',action='store_true')
    args=parser.parse_args()
    dataset=ModelJudgedDataset(Path(args.experiment)/'model-input')
    subset=read_json('data/generation_subset.json')
    dataset.generation_ids=subset['family_ids']
    if not set(dataset.generation_ids)<=set(dataset.splits['test']):
        raise ValueError('Generation subset leaks outside test.')
    backend=LocalQwenBackend(args.setup)
    manifest=generate_dataset(dataset, args.output,
        backend.environment['model_distribution']['revision'],device='llama.cpp-metal',
        families=1 if args.pilot else None,pilot=args.pilot,backend=backend)
    print(json.dumps(manifest,indent=2))
    if not args.pilot:
        print(rerank_dataset(dataset,Path(args.experiment)/'models',args.output,str(args.output)+'-reranked'))


if __name__=='__main__':main()
