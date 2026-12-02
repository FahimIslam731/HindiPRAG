"""Select on validation, save portable artifacts, and evaluate test separately."""
import csv
import itertools
import platform
import time
from pathlib import Path

import numpy as np
import scipy
import sklearn

from .data import Release, read_json, write_json, sha
from .features import Features
from .model import fit, heuristic, matrices, predict
from .metrics import summary, comparison


def provenance(release):
    root = Path(__file__).resolve().parents[1]
    return {'release_manifest_sha256': release.digest,
            'dataset_version': release.manifest.get('dataset_version'),
            'supervision': release.manifest.get('supervision', 'human_pairwise'),
            'software': {'python': platform.python_version(), 'numpy': np.__version__,
                         'scipy': scipy.__version__, 'scikit_learn': sklearn.__version__},
            'source_sha256': {str(p.relative_to(root)): sha(p) for p in sorted((root/'hindiprag').glob('*.py'))}}


def flags_for(release, split):
    return [release.flags[fid] for fid in release.splits[split]]


def grid(config, model):
    g = config['grid']
    for rho, lam, mu, margin in itertools.product(g['rho'], g['lambda_rev'] if model != 'B2' else [0.],
            g['mu_inv'] if model == 'M2' else [0.], g['margin'] if model != 'B2' else [1.]):
        p = dict(rho=rho, lambda_rev=lam, mu_inv=mu, margin=margin)
        if not all(np.isfinite(v) for v in p.values()) or rho <= 0 or lam < 0 or mu < 0 or margin <= 0:
            raise ValueError('Invalid objective hyperparameters.')
        yield p


def train(release_path, output, config_path):
    return train_dataset(Release(release_path), output, config_path)


def train_dataset(release, output, config_path):
    config = read_json(config_path)
    output = Path(output)
    if output.exists():
        raise FileExistsError('Refusing to overwrite experiment: ' + str(output))
    train_flags = flags_for(release, 'train'); validation_flags = flags_for(release, 'validation')
    exploratory = (config.get('exploratory_fallback') == 'strict_context_accuracy' and
                   release.manifest.get('supervision') == 'model_judged')
    fallback = exploratory and (not any(f['sc_eligible'] for f in validation_flags) or
                                not any(f['jra_eligible'] for f in train_flags))
    if not fallback and not any(f['sc_eligible'] for f in validation_flags):
        raise ValueError('No SC-eligible validation families; the prespecified selection criterion cannot be used.')
    if not fallback and not any(f['jra_eligible'] for f in train_flags):
        raise ValueError('No reversal-eligible training families for M1/M2.')
    train_rows = release.examples('train'); validation_rows = release.examples('validation')
    features = Features(**config['features']).fit(train_rows)
    mats = matrices(features, train_rows, train_flags)
    output.mkdir(parents=True, exist_ok=False)
    write_json(output/'config.json', config)
    write_json(output/'features.json', features.state())
    trials = []; selected = {}; weights = {}; start = time.monotonic()
    for model in ('B2', 'M1', 'M2'):
        best_key = None
        for parameters in grid(config, model):
            w, optimization = fit(mats, parameters, **config['optimization'])
            gaps = predict(features, validation_rows, w)
            score = summary(validation_flags, gaps)
            if fallback and score['all_strict_preferences']['accuracy'] is None:
                raise ValueError('No strict validation labels for exploratory selection.')
            key = ((score['all_strict_preferences']['accuracy'],) if fallback else
                   (score['sc']['accuracy'], score['jra']['accuracy'], score['all_strict_preferences']['accuracy']))
            trial = {'model': model, 'parameters': parameters, 'validation': score, 'optimization': optimization}
            trials.append(trial)
            # Exact metric ties keep the first grid entry, fixed before examining any test results.
            if best_key is None or key > best_key:
                best_key = key; selected[model] = trial; weights[model] = w
        if model not in selected:
            raise ValueError('Empty hyperparameter grid for ' + model)
    np.savez_compressed(output/'weights.npz', **weights)
    write_json(output/'validation_trials.json', trials)
    write_json(output/'selection.json', {'criterion': (['strict context accuracy', 'first grid entry'] if fallback else ['SC', 'JRA', 'strict context accuracy', 'first grid entry']),
                                       'exploratory_fallback_used': fallback,
                                       'selected': selected,
                                       'B1_validation': summary(validation_flags, heuristic(validation_rows))})
    manifest = {**provenance(release), 'status': 'TRAINED', 'seed': config['seed'],
                'training_family_ids': release.splits['train'], 'validation_family_ids': release.splits['validation'],
                'elapsed_seconds': time.monotonic()-start, 'test_evaluated': False,
                'loss_normalization': 'mean within each loss component; L2 = rho * squared norm',
                'files_sha256': {p.name: sha(p) for p in output.iterdir() if p.is_file()}}
    write_json(output/'manifest.json', manifest)
    return {'status': 'TRAINED', 'output': str(output), 'selected': {k: v['parameters'] for k, v in selected.items()}}


def load_run(release, directory):
    directory = Path(directory); manifest = read_json(directory/'manifest.json')
    if manifest.get('status') != 'TRAINED' or manifest.get('release_manifest_sha256') != release.digest:
        raise ValueError('Run is incomplete or belongs to a different release.')
    required = {'features.json', 'weights.npz', 'config.json', 'selection.json', 'validation_trials.json'}
    if not required <= set(manifest.get('files_sha256', {})):
        raise ValueError('Run manifest omits required files.')
    for name, digest in manifest['files_sha256'].items():
        if Path(name).name != name or sha(directory/name) != digest:
            raise ValueError('Run artifact hash mismatch: ' + name)
    features = Features.from_state(read_json(directory/'features.json'))
    with np.load(directory/'weights.npz', allow_pickle=False) as archive:
        weights = {name: archive[name] for name in ('B2', 'M1', 'M2')}
    return features, weights, read_json(directory/'config.json')


def evaluate(release_path, run_path, output):
    return evaluate_dataset(Release(release_path), run_path, output)


def evaluate_dataset(release, run_path, output):
    features, weights, config = load_run(release, run_path)
    output = Path(output)
    if output.exists():
        raise FileExistsError('Refusing to overwrite evaluation: ' + str(output))
    rows = release.examples('test'); flags = flags_for(release, 'test')
    predictions = {name: predict(features, rows, w) for name, w in weights.items()}
    predictions['B1'] = heuristic(rows)
    results = comparison(flags, predictions, seed=config['seed'], bootstrap_samples=config['bootstrap_samples'])
    results['eligibility'] = {metric: {
        'included_family_ids': [f['family_id'] for f in flags if f[metric+'_eligible']],
        'excluded_families': [{'family_id':f['family_id'], 'reasons':f[metric+'_exclusion_reasons']}
                              for f in flags if not f[metric+'_eligible']]}
        for metric in ('jra','sc')}
    results.update(provenance(release))
    results['run_manifest_sha256'] = sha(Path(run_path)/'manifest.json')
    weak = release.manifest.get('supervision') == 'synthetic_rule_based'
    automated = release.manifest.get('supervision') == 'model_judged'
    results['limitations'] = [('Synthetic rule agreement only; no human judgments or social-quality validation.' if weak
        else 'Agreement with an automated judge, not human ground truth; the same judge supplies training and evaluation targets.' if automated
        else 'Conditional on human-validated strict reversals; also inspect all strict-context accuracy.'),
        'JRA and SC may use different eligible populations; JRA on the SC population is reported separately.',
        'Small test sets have limited power; confidence intervals do not resolve annotation or dataset bias.',
        'Only M2-versus-M1 SC is the primary significance test; JRA is a secondary tradeoff check.']
    output.mkdir(parents=True, exist_ok=False)
    write_json(output/'results.json', results)
    with (output/'predictions.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f); writer.writerow(['family_id', 'audience', 'phrasing', 'model', 'left_id', 'right_id',
            'score_gap', 'prediction', 'synthetic_target' if weak else 'model_judgment' if automated else 'human_outcome', 'jra_eligible', 'sc_eligible'])
        from .data import CONTEXTS
        from .metrics import TIE_TOLERANCE
        for i, flag in enumerate(flags):
            for j, (audience, phrasing) in enumerate(CONTEXTS):
                for model, gaps in predictions.items():
                    d = float(gaps[i, j]); choice = 'left' if d > TIE_TOLERANCE else ('right' if d < -TIE_TOLERANCE else 'tie')
                    writer.writerow([flag['family_id'], audience, phrasing, model, flag['left_id'], flag['right_id'],
                        d, choice, flag['resolved'][f'{audience}.{phrasing}'], flag['jra_eligible'], flag['sc_eligible']])
    lines = ['# Synthetic rule-based proof of concept' if weak else '# Automated-judge agreement results' if automated else '# Controlled selection results', '',
             'Synthetic-target agreement only; NOT human preference accuracy.' if weak else 'AI-judge agreement only; NOT human preference accuracy.' if automated else 'Human pairwise evaluation.', '', '| Model | JRA | SC | All strict-context accuracy |',
             '| --- | --- | --- | --- |']
    def cell(m):
        return 'N/A (0 eligible)' if m['accuracy'] is None else f"{m['correct']}/{m['eligible']} ({100*m['accuracy']:.1f}%)"
    for name in ('B1', 'B2', 'M1', 'M2'):
        m = results['models'][name]
        lines.append(f"| {name} | {cell(m['jra'])} | {cell(m['sc'])} | {cell(m['all_strict_preferences'])} |")
    lines += ['', 'Paired M2-minus-M1 differences, confidence intervals, exclusions, and exact McNemar p-values are in `results.json`.',
              'Per-context predictions and errors are in `predictions.csv`. No significance or improvement is assumed.', '']
    (output/'results.md').write_text('\n'.join(lines), encoding='utf-8')
    return {'status': 'EVALUATED', 'output': str(output), 'paired': results['paired']}
