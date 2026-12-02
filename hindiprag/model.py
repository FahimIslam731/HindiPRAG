"""Analytic gradients for matched pairwise, reversal and invariance objectives."""
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit


def matrices(features, rows, flags):
    x = features.transform(rows)
    differences = x[0::2] - x[1::2]
    labels, reverse_indices, reverse_signs, invariance_left, invariance_right = [], [], [], [], []
    for i, flag in enumerate(flags):
        for key in ('familiar.scenario', 'familiar.paraphrase', 'respectful.scenario', 'respectful.paraphrase'):
            labels.append({'left': 1., 'right': -1.}.get(flag['resolved'][key], 0.))
        if flag['jra_eligible']:
            reverse_indices.extend([4*i, 4*i+2]); reverse_signs.extend([1., -1.])
        invariance_left.extend([4*i, 4*i+2]); invariance_right.extend([4*i+1, 4*i+3])
    labels = np.asarray(labels)
    supervised = labels != 0
    preference = differences[supervised].multiply(labels[supervised, None]).tocsr()
    reverse = differences[reverse_indices].multiply(np.asarray(reverse_signs)[:, None]).tocsr()
    invariance = (differences[invariance_left] - differences[invariance_right]).tocsr()
    return preference, reverse, invariance


def objective(w, preference, reverse, invariance, rho, lambda_rev=0., mu_inv=0., margin=1.):
    loss = rho * np.dot(w, w)
    grad = 2 * rho * w
    for matrix, weight, offset in ((preference, 1., 0.), (reverse, lambda_rev, margin)):
        if weight and matrix.shape[0]:
            z = offset - matrix @ w
            loss += weight * np.logaddexp(0, z).mean()
            grad -= weight * np.asarray(matrix.T @ expit(z)).ravel() / matrix.shape[0]
    if mu_inv and invariance.shape[0]:
        z = invariance @ w
        az = np.abs(z)
        loss += mu_inv * np.where(az <= 1, .5*z*z, az-.5).mean()
        grad += mu_inv * np.asarray(invariance.T @ np.clip(z, -1, 1)).ravel() / invariance.shape[0]
    return float(loss), grad


def fit(mats, parameters, max_iter=1000, tolerance=1e-7):
    if not mats[0].shape[0]:
        raise ValueError('No strict training preferences; cannot fit a ranker.')
    result = minimize(
        lambda w: objective(w, *mats, **parameters), np.zeros(mats[0].shape[1]),
        jac=True, method='L-BFGS-B', options={'maxiter': max_iter, 'ftol': tolerance, 'gtol': tolerance})
    if not result.success or not np.all(np.isfinite(result.x)):
        raise ValueError('Optimization did not converge: ' + str(result.message))
    return result.x, {'loss': float(result.fun), 'iterations': int(result.nit), 'message': str(result.message)}


def predict(features, rows, weights):
    scores = features.transform(rows) @ weights
    return np.asarray(scores[0::2] - scores[1::2]).reshape(-1, 4)


def heuristic_scores(rows):
    """B1 uses observed wording and relationship condition, never candidate IDs/tags."""
    respectful = {'aap', 'aapka', 'aapki', 'aapko', 'aapke', 'ji', 'kripya', 'kijiye', 'dijiye', 'kshama'}
    informal = {'tu', 'tera', 'teri', 'tujhe', 'yaar', 'bro', 'bhai', 'tune'}
    from .features import tokens
    scores = []
    for row in rows:
        words = set(tokens(row['response']))
        formality = len(words & respectful) - len(words & informal)
        scores.append(formality * (1 if row['audience'] == 'respectful' else -1))
    return np.asarray(scores, dtype=float)


def heuristic(rows):
    scores = heuristic_scores(rows)
    return (scores[0::2] - scores[1::2]).reshape(-1, 4)
