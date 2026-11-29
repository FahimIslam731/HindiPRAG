"""Family-level outcomes and paired uncertainty; score ties count as failures."""
import numpy as np
from scipy.stats import binomtest

TIE_TOLERANCE = 1e-10


def outcomes(flags, gaps):
    gaps = np.asarray(gaps, dtype=float)
    if gaps.shape != (len(flags), 4) or not np.all(np.isfinite(gaps)):
        raise ValueError('Expected four finite score gaps per family.')
    signs = np.where(gaps > TIE_TOLERANCE, 1, np.where(gaps < -TIE_TOLERANCE, -1, 0))
    jra = (signs[:, 0] == 1) & (signs[:, 2] == -1)
    sc = jra & (signs[:, 1] == 1) & (signs[:, 3] == -1)
    return {'jra': jra, 'sc': sc}


def summary(flags, gaps):
    result = {}; binary = outcomes(flags, gaps)
    for metric in ('jra', 'sc'):
        mask = np.array([f[metric + '_eligible'] for f in flags], dtype=bool)
        denominator = int(mask.sum()); numerator = int(binary[metric][mask].sum())
        result[metric] = {'correct': numerator, 'eligible': denominator,
                          'excluded': len(flags) - denominator,
                          'accuracy': numerator / denominator if denominator else None}
    # Also show JRA on the SC-eligible population for a valid direct JRA/SC comparison.
    common = np.array([f['sc_eligible'] for f in flags], dtype=bool)
    result['jra_on_sc_population'] = {'eligible': int(common.sum()),
        'accuracy': float(binary['jra'][common].mean()) if common.any() else None}
    signs = np.where(gaps > TIE_TOLERANCE, 1, np.where(gaps < -TIE_TOLERANCE, -1, 0))
    for audience, indices in [('all', [0, 1, 2, 3]), ('familiar', [0, 1]), ('respectful', [2, 3])]:
        keys = ['familiar.scenario', 'familiar.paraphrase', 'respectful.scenario', 'respectful.paraphrase']
        correct = denominator = tied = 0
        for i, flag in enumerate(flags):
            for j in indices:
                expected = {'left': 1, 'right': -1}.get(flag['resolved'][keys[j]])
                if expected is not None:
                    denominator += 1; correct += int(signs[i, j] == expected)
                    tied += int(signs[i, j] == 0)
        result[audience + '_strict_preferences'] = {'correct': correct, 'eligible': denominator,
            'score_ties': tied, 'accuracy': correct / denominator if denominator else None}
    return result


def comparison(flags, predictions, seed=731, bootstrap_samples=10000):
    if bootstrap_samples < 1:
        raise ValueError('bootstrap_samples must be positive.')
    rng = np.random.default_rng(seed)
    report = {'models': {name: summary(flags, gaps) for name, gaps in predictions.items()},
              'primary_comparison': 'M2 minus M1 on SC', 'paired': {},
              'bootstrap_unit': 'scenario family', 'seed': seed, 'bootstrap_samples': bootstrap_samples}
    calculated = {name: outcomes(flags, gaps) for name, gaps in predictions.items()}
    for metric in ('jra', 'sc'):
        mask = np.array([f[metric + '_eligible'] for f in flags], dtype=bool)
        n = int(mask.sum())
        if not n:
            report['paired'][metric] = {'eligible': 0, 'difference': None, 'ci95': None,
                                        'mcnemar_exact_p': None}
            continue
        # Reuse identical family resamples across models and for their paired difference.
        sample = rng.integers(0, n, size=(bootstrap_samples, n))
        for name, values in calculated.items():
            x = values[metric][mask].astype(float)
            report['models'][name][metric]['ci95'] = np.quantile(x[sample].mean(axis=1), [.025, .975]).tolist()
        x = calculated['M2'][metric][mask].astype(int)
        y = calculated['M1'][metric][mask].astype(int)
        gains = int(((x == 1) & (y == 0)).sum())
        losses = int(((x == 0) & (y == 1)).sum())
        discordant = gains + losses
        report['paired'][metric] = {'eligible': n, 'difference': float((x-y).mean()),
            'ci95': np.quantile((x-y)[sample].mean(axis=1), [.025, .975]).tolist(),
            'M2_only_correct': gains, 'M1_only_correct': losses,
            'mcnemar_exact_p': float(binomtest(gains, discordant, .5).pvalue) if discordant else 1.}
    return report
