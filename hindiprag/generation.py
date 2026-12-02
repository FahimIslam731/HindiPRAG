"""Checkpointed optional generation and identical-pool reranking."""
import hashlib
import json
import platform
import re
import time
from pathlib import Path

import numpy as np

from .data import Release, read_json, write_json, sha
from .experiment import load_run

MODEL_ID = 'Qwen/Qwen3-0.6B'


def prompt(family, audience):
    context = family['contexts'][audience]
    return ('Write only a complete one- or two-sentence response in Romanized Hindi or natural Hinglish. '
            'Preserve the stated facts and intention. Match the social relationship; do not add facts, '
            'promises, or slang merely for effect.\n'
            f'Relationship: {context["relationship"]}\nSituation: {context["scenario"]}')


class QwenBackend:
    def __init__(self, revision, device='cpu'):
        try:
            import torch
            import transformers
        except ImportError as exc:
            raise ValueError('Optional inference dependencies missing; install requirements-generation.txt.') from exc
        self.torch = torch
        self.tokenizer = transformers.AutoTokenizer.from_pretrained(MODEL_ID, revision=revision)
        self.model = transformers.AutoModelForCausalLM.from_pretrained(
            MODEL_ID, revision=revision, torch_dtype=torch.float32 if device == 'cpu' else 'auto').to(device)
        self.model.eval()
        self.environment = {'torch': torch.__version__, 'transformers': transformers.__version__,
                            'device': device, 'python': platform.python_version()}

    def __call__(self, message, seed):
        torch = self.torch
        torch.manual_seed(seed)
        text = self.tokenizer.apply_chat_template([{'role': 'user', 'content': message}],
                tokenize=False, add_generation_prompt=True, enable_thinking=False)
        inputs = self.tokenizer([text], return_tensors='pt').to(self.model.device)
        if self.model.device.type == 'cuda':
            torch.cuda.synchronize()
        start = time.monotonic()
        with torch.inference_mode():
            result = self.model.generate(**inputs, do_sample=True, temperature=.7, top_p=.8, top_k=20,
                                         max_new_tokens=64, pad_token_id=self.tokenizer.eos_token_id)
        if self.model.device.type == 'cuda':
            torch.cuda.synchronize()
        ids = result[0, inputs['input_ids'].shape[1]:].tolist()
        return {'text': self.tokenizer.decode(ids, skip_special_tokens=True).strip(),
                'new_tokens': len(ids), 'hit_token_cap': len(ids) >= 64,
                'seconds': time.monotonic()-start}


def generate(release_path, output, revision, device='cpu', families=None, pilot=False, backend=None):
    return generate_dataset(Release(release_path), output, revision, device, families, pilot, backend)


def generate_dataset(release, output, revision, device='cpu', families=None, pilot=False, backend=None):
    if not re.fullmatch(r'[0-9a-f]{40}', revision):
        raise ValueError('Pin --revision to a 40-character model commit SHA, not a moving branch.')
    ids = [f'F{i:03d}' for i in range(1, 25)] if pilot else release.generation_ids
    if families is not None:
        if families < 1 or families > len(ids):
            raise ValueError('Requested family count outside selected subset.')
        ids = ids[:families]
    if not set(ids) <= set(release.splits['train' if pilot else 'test']):
        raise ValueError('Generation IDs do not belong to the requested partition.')
    output = Path(output)
    config = {'release_manifest_sha256': release.digest, 'model': MODEL_ID, 'revision': revision,
              'family_ids': ids, 'partition': 'pilot' if pilot else 'test', 'pool_size': 3,
              'seed': 731, 'enable_thinking': False, 'max_new_tokens':64,
              'temperature': .7, 'top_p': .8, 'top_k':20, 'device':device,
              'generator_source_sha256': sha(Path(__file__)),
              'backend_environment': getattr(backend, 'environment', None),
              'supervision': release.manifest.get('supervision', 'human_pairwise'),
              'direct_output_rule': 'first sampled response; no selection by quality',
              'prompts': {f'{fid}.{a}': prompt(release.families[fid], a) for fid in ids for a in ('familiar','respectful')}}
    if output.exists():
        if read_json(output/'config.json') != config:
            raise ValueError('Existing cache configuration differs; use a new directory.')
        if (output/'manifest.json').exists():
            existing = read_json(output/'manifest.json')
            if existing.get('config_sha256') != sha(output/'config.json'):
                raise ValueError('Modified cache configuration.')
            for name, digest in existing.get('files_sha256', {}).items():
                if Path(name).name != name or sha(output/name) != digest:
                    raise ValueError('Modified completed cache sample: ' + name)
    else:
        output.mkdir(parents=True, exist_ok=False); write_json(output/'config.json', config)
    previous_manifest = read_json(output/'manifest.json') if (output/'manifest.json').exists() else {}
    records = []
    for fid in ids:
        for audience in ('familiar', 'respectful'):
            message = config['prompts'][f'{fid}.{audience}']
            for index in range(3):
                sample_id = f'{fid}.{audience}.{index}'
                seed = int(hashlib.sha256(f'731:{sample_id}'.encode()).hexdigest()[:8], 16)
                identity = {'sample_id':sample_id, 'family_id':fid, 'audience':audience, 'index':index,
                            'seed':seed, 'prompt_sha256':hashlib.sha256(message.encode()).hexdigest()}
                path = output/(sample_id+'.json')
                if path.exists():
                    record = read_json(path)
                    if any(record.get(k) != v for k,v in identity.items()):
                        raise ValueError('Cached sample identity mismatch: ' + sample_id)
                else:
                    if backend is None:
                        backend = QwenBackend(revision, device)
                    answer = backend(message, seed)
                    record = {**identity, **answer, 'environment': backend.environment}
                    temporary = output/(sample_id+'.tmp')
                    write_json(temporary, record); temporary.replace(path)
                if not isinstance(record.get('text'), str) or not isinstance(record.get('new_tokens'), int):
                    raise ValueError('Malformed cached output: ' + sample_id)
                records.append(record)
    manifest = {'status':'GENERATED', 'config_sha256':sha(output/'config.json'),
                'files_sha256': {r['sample_id']+'.json':sha(output/(r['sample_id']+'.json')) for r in records},
                'sample_count':len(records), 'elapsed_generation_seconds':sum(r['seconds'] for r in records),
                'token_cap_count':sum(r['hit_token_cap'] for r in records),
                'empty_output_count':sum(not r['text'].strip() for r in records)}
    # Host process high-water memory includes model loading and Python overhead.
    try:
        import resource
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        manifest['process_peak_rss_bytes'] = rss if platform.system() == 'Darwin' else rss*1024
    except ImportError:
        manifest['process_peak_rss_bytes'] = None
    previous_peak = previous_manifest.get('process_peak_rss_bytes')
    if previous_peak is not None and manifest['process_peak_rss_bytes'] is not None:
        manifest['process_peak_rss_bytes'] = max(previous_peak, manifest['process_peak_rss_bytes'])
    manifest['memory_measurement_note'] = 'Process high-water mark; interrupted sessions before completion may not be captured.'
    write_json(output/'manifest.json', manifest)
    return manifest


def read_pool(release, directory):
    directory = Path(directory); config = read_json(directory/'config.json'); manifest = read_json(directory/'manifest.json')
    if manifest.get('status') != 'GENERATED' or manifest.get('config_sha256') != sha(directory/'config.json'):
        raise ValueError('Incomplete or modified generation cache.')
    if config['release_manifest_sha256'] != release.digest or config['partition'] != 'test':
        raise ValueError('Reranking evaluation requires a test cache for the same release.')
    if not set(config['family_ids']) <= set(release.generation_ids):
        raise ValueError('Generated families outside the prespecified subset.')
    expected = {f'{fid}.{a}.{i}.json' for fid in config['family_ids'] for a in ('familiar','respectful') for i in range(3)}
    if set(manifest['files_sha256']) != expected:
        raise ValueError('Generation cache does not contain the complete shared pools.')
    pools = {}
    for name, digest in manifest['files_sha256'].items():
        if Path(name).name != name or sha(directory/name) != digest:
            raise ValueError('Modified cached output: ' + name)
        record = read_json(directory/name)
        if name != record['sample_id']+'.json' or record['sample_id'] != f"{record['family_id']}.{record['audience']}.{record['index']}":
            raise ValueError('Cached sample identity mismatch.')
        pools.setdefault((record['family_id'], record['audience']), []).append(record)
    return {k: sorted(v, key=lambda r:r['index']) for k,v in pools.items()}


def rerank(release_path, run_path, cache, output):
    return rerank_dataset(Release(release_path), run_path, cache, output)


def rerank_dataset(release, run_path, cache, output):
    features, weights, _ = load_run(release, run_path)
    pools = read_pool(release, cache)
    output = Path(output)
    if output.exists():
        raise FileExistsError('Refusing to overwrite reranked outputs.')
    selections = []
    for (fid, audience), pool in sorted(pools.items()):
        ctx = release.families[fid]['contexts'][audience]
        rows = [dict(context=ctx['scenario'], relationship=ctx['relationship'], audience=audience, response=r['text']) for r in pool]
        x = features.transform(rows)
        indices = {'B0': 0}
        for model in ('M1','M2'):
            # A score tie selects the earliest sample, a fixed rule shared by both rankers.
            indices[model] = int(np.argmax(x @ weights[model]))
        for model, index in indices.items():
            selected = pool[index]
            selections.append({'family_id':fid, 'audience':audience, 'system':model,
                               'context':ctx['scenario'], 'relationship':ctx['relationship'],
                               'response':selected['text'], 'sample_id':selected['sample_id']})
    output.mkdir(parents=True, exist_ok=False)
    write_json(output/'selections.json', selections)
    write_json(output/'manifest.json', {'release_manifest_sha256':release.digest,
        'run_manifest_sha256':sha(Path(run_path)/'manifest.json'),
        'cache_manifest_sha256':sha(Path(cache)/'manifest.json'),
        'selections_sha256':sha(output/'selections.json'), 'status':'RERANKED',
        'context_count':len(pools), 'systems':['B0','M1','M2'],
        'limitation':'Generation outputs need independent human ratings; selection is not evidence of quality.'})
    return {'status':'RERANKED', 'contexts':len(pools), 'output':str(output)}
