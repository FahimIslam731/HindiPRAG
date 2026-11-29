"""Keep synthetic-rule experiments separate from genuine annotation releases."""
import tempfile
import unittest
from pathlib import Path
from hindiprag.data import Release, read_json, jsonl, sha, write_json
from hindiprag.weak import run, WeakDraft


class WeakExperimentTests(unittest.TestCase):
    def test_poc_preserves_source_and_cannot_masquerade_as_human_release(self):
        source=Path('data/draft/families.jsonl'); before=sha(source)
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            config=read_json('configs/ranking.json')
            config['features']={'ngram_range':[2,3],'max_features':200,'interaction_features':128}
            config['grid']={'rho':[.01],'lambda_rev':[.1],'mu_inv':[.1],'margin':[1.]}
            config['bootstrap_samples']=100
            write_json(root/'config.json',config)
            result=run(root/'poc',root/'config.json')
            self.assertEqual(result['human_judgments_used'],0)
            with self.assertRaisesRegex(ValueError,'FROZEN'):
                Release(root/'poc/synthetic-input')
            weak=WeakDraft(root/'poc/synthetic-input')
            self.assertTrue(all(f['preference_labels'] is None for f in weak.families.values()))
            report=read_json(root/'poc/evaluation/results.json')
            self.assertEqual(report['supervision'],'synthetic_rule_based')
            self.assertEqual(report['rule_oracle']['sc'],1.)
            header=(root/'poc/evaluation/predictions.csv').read_text().splitlines()[0]
            self.assertIn('synthetic_target',header); self.assertNotIn('human_outcome',header)
            self.assertEqual(len(weak.splits['test']),50)
            with self.assertRaises(FileExistsError):
                run(root/'poc',root/'config.json')
        self.assertEqual(before,sha(source))
