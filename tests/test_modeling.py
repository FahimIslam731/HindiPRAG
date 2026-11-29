"""Synthetic fixtures exercise software only; they are never research results."""
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from numpy.testing import assert_allclose
from scipy.sparse import csr_matrix

from hindiprag.data import Release, sha, write_json
from hindiprag.features import Features
from hindiprag.model import objective, fit, heuristic, matrices
from hindiprag.metrics import summary, comparison
from hindiprag.experiment import train, evaluate, load_run
import test_freeze_release as release_fixtures


def flag(fid='example', jra=True, sc=True):
    return {'family_id': fid, 'jra_eligible': jra, 'sc_eligible': sc,
            'resolved': {'familiar.scenario': 'left', 'familiar.paraphrase': 'left' if sc else 'tie',
                         'respectful.scenario': 'right' if jra else 'tie', 'respectful.paraphrase': 'right'}}


class ObjectiveTests(unittest.TestCase):
    def test_analytic_gradient_including_both_huber_branches(self):
        rng = np.random.default_rng(4)
        mats = [csr_matrix(rng.normal(size=(n, 6))) for n in (9, 4, 8)]
        w = rng.normal(size=6) * 2
        p = dict(rho=.03, lambda_rev=.7, mu_inv=.4, margin=1.2)
        loss, grad = objective(w, *mats, **p)
        numerical = np.zeros(6)
        for i in range(6):
            step = np.eye(6)[i] * 1e-6
            numerical[i] = (objective(w+step, *mats, **p)[0] - objective(w-step, *mats, **p)[0]) / 2e-6
        self.assertTrue(np.isfinite(loss)); assert_allclose(grad, numerical, rtol=1e-5, atol=1e-6)

    def test_known_preference_sign_and_invariance_effect(self):
        preference = csr_matrix([[1., 1.], [1., 1.]])
        reverse = csr_matrix([[1., 0.]])
        invariance = csr_matrix([[0., 1.]])
        common = dict(rho=.01, lambda_rev=.1, margin=1.)
        w1, _ = fit((preference, reverse, invariance), dict(common, mu_inv=0))
        w2, _ = fit((preference, reverse, invariance), dict(common, mu_inv=10))
        self.assertGreater((preference @ w1)[0], 0)
        self.assertLess(abs(w2[1]), abs(w1[1]))

    def test_ambiguous_preferences_not_binary_supervision(self):
        rows = []
        for a in ('familiar', 'respectful'):
            for p in ('scenario', 'paraphrase'):
                for y in ('yaar bhej de', 'ji aap bhej dijiye'):
                    rows.append(dict(context=p+' please send notes', response=y, audience=a, relationship='friend'))
        features = Features(max_features=100).fit(rows)
        f = flag(sc=False)
        preference, reverse, invariance = matrices(features, rows, [f])
        self.assertEqual(preference.shape[0], 3)
        self.assertEqual(reverse.shape[0], 2)
        self.assertEqual(invariance.shape[0], 2)
        self.assertGreater(invariance.nnz, 0)


class FeatureTests(unittest.TestCase):
    def test_train_only_vocabulary_roundtrip_and_context_interaction(self):
        rows = [dict(context=c, response=y, audience='familiar', relationship='friend')
                for c in ('send the notes tonight', 'share notes this evening')
                for y in ('haan yaar bhej dunga', 'ji aapko bhej dunga')]
        f = Features(max_features=100, interaction_features=128).fit(rows)
        vocab = dict(f.response.vocabulary_)
        novel = [dict(rows[0], response='ZZZZ_UNSEEN_TEXT')]
        f.transform(novel)
        self.assertEqual(vocab, f.response.vocabulary_)
        x = f.transform(rows)
        restored = Features.from_state(json.loads(json.dumps(f.state())))
        assert_allclose(x.toarray(), restored.transform(rows).toarray())
        delta = (x[0]-x[1]) - (x[2]-x[3])
        self.assertGreater(np.linalg.norm(delta.toarray()), 0)

    def test_heuristic_uses_text_and_not_candidate_position(self):
        left = dict(context='send notes', response='yaar bhej de', audience='familiar', relationship='friend')
        right = dict(left, response='ji aap bhej dijiye')
        rows = [left, right] * 4
        self.assertTrue((heuristic(rows) > 0).all())
        self.assertTrue((heuristic([right, left]*4) < 0).all())
        self.assertTrue((heuristic([left, left]*4) == 0).all())


class MetricTests(unittest.TestCase):
    def test_known_denominators_paraphrase_error_and_score_ties(self):
        flags = [flag('a'), flag('b'), flag('c', sc=False)]
        gaps = np.array([[1, 1, -1, -1], [1, -1, -1, -1], [0, 1, -1, -1.]])
        result = summary(flags, gaps)
        self.assertEqual(result['jra']['correct'], 2)
        self.assertEqual(result['jra']['eligible'], 3)
        self.assertEqual(result['sc']['correct'], 1)
        self.assertEqual(result['sc']['eligible'], 2)
        self.assertEqual(result['all_strict_preferences']['score_ties'], 1)

    def test_paired_exact_mcnemar_and_bootstrap(self):
        flags = [flag(str(i)) for i in range(6)]
        correct = np.tile([1., 1., -1., -1.], (6, 1))
        wrong = np.tile([-1., 1., -1., -1.], (6, 1))
        result = comparison(flags, {'M1': wrong, 'M2': correct}, bootstrap_samples=100, seed=4)
        paired = result['paired']['sc']
        self.assertEqual(paired['difference'], 1.)
        self.assertEqual(paired['ci95'], [1., 1.])
        self.assertEqual(paired['mcnemar_exact_p'], .03125)
        same = comparison(flags, {'M1': correct, 'M2': correct}, bootstrap_samples=100)
        self.assertEqual(same['paired']['sc']['mcnemar_exact_p'], 1.)
        self.assertEqual(same['paired']['sc']['ci95'], [0., 0.])

    def test_no_eligible_families_returns_null_not_zero(self):
        flags = [flag(jra=False, sc=False)]
        r = comparison(flags, {'M1': np.ones((1, 4)), 'M2': np.ones((1, 4))}, bootstrap_samples=10)
        self.assertIsNone(r['paired']['sc']['difference'])
        self.assertIsNone(r['models']['M1']['sc']['accuracy'])


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.fixture = release_fixtures.ReleaseGateTest()
        self.fixture.setUp()
        self.root = self.fixture.dir
        self.release = self.root/'release'
        release_fixtures.f.release(self.release, 'synthetic-test-only', self.fixture.policy, [self.fixture.votes])

    def tearDown(self):
        self.fixture.tearDown()

    def test_refuse_unfrozen_or_tampered_release(self):
        manifest = json.loads((self.release/'manifest.json').read_text())
        write_json(self.release/'manifest.json', dict(manifest, status='BLOCKED'))
        with self.assertRaisesRegex(ValueError, 'FROZEN'):
            Release(self.release)
        write_json(self.release/'manifest.json', manifest)
        with (self.release/'eligibility.jsonl').open('a') as f:
            f.write('\n')
        with self.assertRaisesRegex(ValueError, 'hash mismatch'):
            Release(self.release)

    def test_reject_inconsistent_flags_even_with_updated_hash(self):
        path = self.release/'eligibility.jsonl'
        rows = [json.loads(s) for s in path.read_text().splitlines()]
        rows[0]['sc_eligible'] = False
        path.write_text('\n'.join(json.dumps(r) for r in rows)+'\n')
        manifest = json.loads((self.release/'manifest.json').read_text())
        manifest['files_sha256'][path.name] = sha(path); write_json(self.release/'manifest.json', manifest)
        with self.assertRaisesRegex(ValueError, 'eligibility'):
            Release(self.release)

    def test_full_train_save_reload_evaluate_on_synthetic_labels(self):
        config = {'seed':731, 'features': {'ngram_range':[2,3], 'max_features':300, 'interaction_features':256},
                  'optimization':{'max_iter':300,'tolerance':1e-7},
                  'grid': {'rho':[.01], 'lambda_rev':[.2], 'mu_inv':[.3], 'margin':[1.]},
                  'bootstrap_samples':100}
        path = self.root/'config.json'; write_json(path, config)
        result = train(self.release, self.root/'run', path)
        self.assertEqual(result['status'], 'TRAINED')
        manifest = json.loads((self.root/'run/manifest.json').read_text())
        self.assertFalse(manifest['test_evaluated'])
        features, weights, saved_config = load_run(Release(self.release), self.root/'run')
        self.assertEqual(set(weights), {'B2','M1','M2'})
        self.assertEqual(saved_config, config)
        result = evaluate(self.release, self.root/'run', self.root/'evaluation')
        self.assertEqual(result['status'], 'EVALUATED')
        self.assertTrue((self.root/'evaluation/predictions.csv').exists())
        report = json.loads((self.root/'evaluation/results.json').read_text())
        self.assertEqual(report['models']['M1']['jra']['eligible'], 50)
        with self.assertRaises(FileExistsError):
            train(self.release, self.root/'run', path)
        # Verify that the frozen weights did not change during test evaluation.
        self.assertEqual(manifest['files_sha256']['weights.npz'], sha(self.root/'run/weights.npz'))
