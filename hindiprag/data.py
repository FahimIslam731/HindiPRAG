"""Read the Stage 2 frozen release without inventing preference labels."""
import hashlib
import json
from pathlib import Path

CONTEXTS = [(a, p) for a in ('familiar', 'respectful') for p in ('scenario', 'paraphrase')]
REQUIRED = {'families.jsonl', 'eligibility.jsonl', 'splits.json', 'generation_subset.json',
            'pairwise_policy.json', 'judgments.json', 'adjudications.json'}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def jsonl(path):
    return [json.loads(s) for s in Path(path).read_text(encoding='utf-8').splitlines() if s.strip()]


def write_json(path, obj):
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


class Release:
    def __init__(self, directory):
        self.path = Path(directory)
        self.manifest = read_json(self.path / 'manifest.json')
        if self.manifest.get('status') != 'FROZEN':
            raise ValueError('Training requires a FROZEN release with genuine resolved preferences.')
        hashes = self.manifest.get('files_sha256', {})
        if not REQUIRED <= set(hashes):
            raise ValueError('Release manifest is missing required file hashes.')
        for name, digest in hashes.items():
            if Path(name).name != name or sha(self.path / name) != digest:
                raise ValueError('Release file hash mismatch or invalid filename: ' + name)
        self.digest = sha(self.path / 'manifest.json')
        self.entries = jsonl(self.path / 'families.jsonl')
        self.flags = self._index(jsonl(self.path / 'eligibility.jsonl'), 'family_id')
        self.families = self._index([r['family'] for r in self.entries], 'family_id')
        self.splits = read_json(self.path / 'splits.json')['splits']
        if set(self.splits) != {'train', 'validation', 'test'}:
            raise ValueError('Expected train, validation and test splits.')
        flat = [fid for ids in self.splits.values() for fid in ids]
        if len(flat) != len(set(flat)) or set(flat) != set(self.families) or set(flat) != set(self.flags):
            raise ValueError('Missing or duplicated family/split/eligibility records.')
        self.policy = read_json(self.path / 'pairwise_policy.json')
        if set(self.policy['pairs']) != set(flat):
            raise ValueError('Policy does not cover release families.')
        groups = {}
        for entry in self.entries:
            f, split = entry['family'], entry['split']
            fid = f['family_id']; flag = self.flags[fid]
            if split not in self.splits or fid not in self.splits[split] or flag['split'] != split:
                raise ValueError('Inconsistent split for ' + fid)
            group = f['template_group_id']
            if groups.setdefault(group, split) != split:
                raise ValueError('Template group leaks across splits.')
            candidates = self._index(f['candidates'], 'id')
            pair = [flag['left_id'], flag['right_id']]
            if len(set(pair)) != 2 or not set(pair) <= set(candidates) or pair != self.policy['pairs'][fid]:
                raise ValueError('Inconsistent candidate pair for ' + fid)
            resolved = flag['resolved']
            if set(resolved) != {f'{a}.{p}' for a, p in CONTEXTS} or any(
                    v not in {'left', 'right', 'tie', 'none', 'unclear'} for v in resolved.values()):
                raise ValueError('Missing or unresolved outcomes for ' + fid)
            expected_jra = resolved['familiar.scenario'] == 'left' and resolved['respectful.scenario'] == 'right'
            expected_sc = expected_jra and resolved['familiar.paraphrase'] == 'left' and resolved['respectful.paraphrase'] == 'right'
            if type(flag['jra_eligible']) is not bool or type(flag['sc_eligible']) is not bool or (
                    flag['jra_eligible'], flag['sc_eligible']) != (expected_jra, expected_sc):
                raise ValueError('Inconsistent eligibility for ' + fid)
        split_manifest = read_json(self.path / 'splits.json')
        for left, right in split_manifest.get('conservative_links', []):
            if not any(left in ids and right in ids for ids in self.splits.values()):
                raise ValueError('Conservative overlap link leaks across splits.')
        pilot = {f'F{i:03d}' for i in range(1, 25)} & set(flat)
        if not pilot <= set(self.splits['train']):
            raise ValueError('Pilot families must remain in training.')
        self.generation_ids = read_json(self.path / 'generation_subset.json')['family_ids']
        if len(set(self.generation_ids)) != len(self.generation_ids) or not set(self.generation_ids) <= set(self.splits['test']):
            raise ValueError('Generation subset is not a unique test subset.')

    @staticmethod
    def _index(rows, key):
        result = {r[key]: r for r in rows}
        if len(result) != len(rows):
            raise ValueError('Duplicate ' + key)
        return result

    def examples(self, split):
        """Four contexts/family, each ordered left then right; no label-derived features."""
        output = []
        for fid in self.splits[split]:
            family = self.families[fid]; flag = self.flags[fid]
            texts = {c['id']: c['text'] for c in family['candidates']}
            for audience, phrasing in CONTEXTS:
                ctx = family['contexts'][audience]
                for candidate in (flag['left_id'], flag['right_id']):
                    output.append({'context': ctx[phrasing], 'relationship': ctx['relationship'],
                                   'audience': audience, 'response': texts[candidate]})
        return output
