"""Post-hoc compatibility analysis; does not rewrite preferences or judge gates."""
import argparse
import csv
from pathlib import Path
from .data import read_json, write_json, sha
from .judge import digest, parse_answer
from .pilot import top_set


def supported_selection(acceptable, selected):
    """Every recommended candidate must be endorsed; an empty set is abstention."""
    return bool(selected) and set(selected) <= set(acceptable)


def analyze(pilot_dir, output, preferences='pilot/varun/preferences.csv'):
    pilot_dir, output = Path(pilot_dir), Path(output)
    report = read_json(pilot_dir/'pilot_results.json')
    protocol = read_json(pilot_dir/'protocol.json')
    if sha(pilot_dir/'protocol.json') != report['protocol_sha256']:
        raise ValueError('Pilot protocol changed.')
    if sha(preferences) != protocol['human_reference_sha256']:
        raise ValueError('Human reference changed.')
    if output.exists():
        raise FileExistsError('Use a new acceptability analysis directory.')
    records = {}
    for name, expected in report['response_sha256'].items():
        if Path(name).name != name or sha(pilot_dir/'responses'/name) != expected:
            raise ValueError('Pilot response changed.')
        record = read_json(pilot_dir/'responses'/name)
        raw = record['response']; identity = record['identity']
        if digest(raw) != record['response_sha256'] or raw['choices'][0]['finish_reason'] != 'stop':
            raise ValueError('Invalid response cache.')
        if parse_answer(raw['choices'][0]['message']['content'], identity['aliases']) != record['judgment']:
            raise ValueError('Invalid normalized judgment.')
        if not identity['reversed_order']:
            key = tuple(identity[k] for k in ('family_id', 'audience', 'phrasing'))
            if key in records:
                raise ValueError('Duplicate context.')
            records[key] = record
    with open(preferences, encoding='utf-8', newline='') as f:
        human = list(csv.DictReader(f))
    keys = [tuple(row[k] for k in ('family_id', 'audience', 'phrasing')) for row in human]
    if len(set(keys)) != len(keys) or set(keys) != set(records):
        raise ValueError('Human/model coverage mismatch.')
    rows = []
    for key, row in zip(keys, human):
        acceptable = top_set(row)
        if not acceptable:
            raise ValueError('This reinterpretation requires a nonempty human endorsed set.')
        selected = set(records[key]['judgment']['preferred'])
        rows.append(dict(family_id=key[0], audience=key[1], phrasing=key[2],
            human_endorsed_set=sorted(acceptable), model_preferred_set=sorted(selected),
            human_set_size=len(acceptable),
            all_model_choices_endorsed=supported_selection(acceptable, selected),
            always_b_endorsed='B' in acceptable))
    def metrics(group):
        return {name:dict(correct=sum(r[name] for r in group), total=len(group),
                         rate=sum(r[name] for r in group)/len(group) if group else None)
                for name in ('all_model_choices_endorsed', 'always_b_endorsed')}
    groups = {'all_contexts': rows,
              'informative_contexts': [r for r in rows if r['human_set_size'] < 3],
              **{f'human_set_size_{n}': [r for r in rows if r['human_set_size'] == n] for n in (1, 2, 3)}}
    result = dict(status='EXPLORATORY_ACCEPTABILITY_ANALYSIS',
        assumption='Human ties endorse acceptable alternatives, not equal preference strength. Unlisted candidates are not proven unacceptable.',
        post_hoc=True, original_pilot_status=report['status'],
        original_pilot_results_sha256=sha(pilot_dir/'pilot_results.json'),
        analysis_code_sha256=sha(__file__), human_reference_sha256=sha(preferences),
        model_identity=protocol['config']['model_identity'],
        metrics={name:metrics(group) for name, group in groups.items()},
        original_order_consistency=report['metrics']['order_consistency'],
        limitations=['All-three-accepted contexts cannot discriminate among nonempty model selections.',
            'Compatibility is not exact preference agreement or acceptability recall.',
            'Model answers still express preferences; they do not enumerate all acceptable responses.',
            'One reviewer, training-only convenience pilot; no independent human test evaluation.',
            'This post-hoc analysis neither changes the original screening result nor authorizes expansion.'])
    output.mkdir(parents=True)
    write_json(output/'results.json', result)
    write_json(output/'contexts.json', rows)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pilot', required=True); p.add_argument('--output', required=True)
    args = p.parse_args()
    result = analyze(args.pilot, args.output)
    for group, metrics in result['metrics'].items():
        print(group, metrics)


if __name__ == '__main__':
    main()
