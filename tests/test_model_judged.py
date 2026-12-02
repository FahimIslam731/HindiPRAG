"""Synthetic fixtures test plumbing; they are never reported as model results."""
import json
import tempfile
import unittest
from pathlib import Path
from hindiprag.data import jsonl, read_json, write_json, sha, Release
from hindiprag.model_judged import build_inputs, run


class ModelJudgedTests(unittest.TestCase):
    def fixture(self, root, choice=None):
        source=root/'labels';source.mkdir()
        rows=[]
        for family in jsonl('data/draft/families.jsonl'):
            for audience in ('familiar','respectful'):
                for phrasing in ('scenario','paraphrase'):
                    rows.append(dict(family_id=family['family_id'],audience=audience,phrasing=phrasing,
                        preferred_candidate_id=choice or ('A' if audience=='familiar' else 'B'),
                        tied_candidate_ids='',label_source='model_judgment'))
        (source/'model_judgments.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
        write_json(source/'protocol.json',{'config':{'experiment_pair':['A','B'],'model_identity':'TEST FIXTURE'}})
        self.manifest(source)
        return source

    def manifest(self, source):
        write_json(source/'manifest.json',dict(status='MODEL_JUDGED',supervision='model_judged',
            source_sha256=sha('data/draft/families.jsonl'),labels_sha256=sha(source/'model_judgments.jsonl'),
            protocol_sha256=sha(source/'protocol.json')))

    def test_third_winner_does_not_invent_pair_preference(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);source=self.fixture(root,'C');data=build_inputs(source,root/'inputs')
            flag=data.flags['F001']
            self.assertEqual(set(flag['resolved'].values()),{'unclear'})
            self.assertEqual(len(flag['unknown_pair_contexts']),4)
            self.assertFalse(flag['jra_eligible'])
            with self.assertRaisesRegex(ValueError,'FROZEN'):Release(data.path)
            result=run(source,root/'run')
            self.assertEqual(result['status'],'INSUFFICIENT_JUDGE_REVERSALS')
            self.assertFalse((root/'run/models').exists())

    def test_incomplete_or_mixed_labels_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);source=self.fixture(root)
            rows=jsonl(source/'model_judgments.jsonl');rows[0]['label_source']='human'
            def save():
                (source/'model_judgments.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows));self.manifest(source)
            save()
            with self.assertRaisesRegex(ValueError,'Mixed'):build_inputs(source,root/'inputs')
            rows.pop();save()
            with self.assertRaisesRegex(ValueError,'Missing'):build_inputs(source,root/'inputs')

    def test_training_and_evaluation_preserve_ai_provenance(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);source=self.fixture(root)
            config=read_json('configs/ranking.json')
            config['features']['max_features']=200
            config['features']['interaction_features']=128
            config['grid']={'rho':[.01],'lambda_rev':[.1],'mu_inv':[.1],'margin':[1.]}
            config['bootstrap_samples']=20
            write_json(root/'config.json',config)
            result=run(source,root/'run',root/'config.json')
            self.assertEqual(result['status'],'MODEL_JUDGED_EXPERIMENT_COMPLETE')
            report=read_json(root/'run/evaluation/results.json')
            self.assertEqual(report['supervision'],'model_judged')
            header=(root/'run/evaluation/predictions.csv').read_text().splitlines()[0]
            self.assertIn('model_judgment',header);self.assertNotIn('human_outcome',header)

    def test_exploratory_no_reversal_fallback_is_explicit(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);source=self.fixture(root,'B')
            config=read_json('configs/ranking-exploratory.json')
            config['features']['max_features']=200
            config['features']['interaction_features']=128
            config['grid']={'rho':[.01],'lambda_rev':[.1],'mu_inv':[.1],'margin':[1.]}
            config['bootstrap_samples']=20
            write_json(root/'config.json',config)
            result=run(source,root/'run',root/'config.json')
            self.assertEqual(result['status'],'MODEL_JUDGED_EXPERIMENT_COMPLETE')
            selection=read_json(root/'run/models/selection.json')
            self.assertTrue(selection['exploratory_fallback_used'])
            report=read_json(root/'run/evaluation/results.json')
            self.assertIsNone(report['models']['M2']['sc']['accuracy'])
