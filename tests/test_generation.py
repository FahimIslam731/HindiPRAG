"""Generation plumbing is tested with a fake backend, never reported as model output."""
import csv
import json
import unittest
from pathlib import Path

import test_freeze_release as fixtures
from hindiprag.data import Release, read_json, write_json, sha
from hindiprag.experiment import train
from hindiprag.generation import generate, read_pool, rerank
from hindiprag.ratings import prepare, analyze


class FakeBackend:
    environment = {'backend':'synthetic-test-only'}

    def __init__(self):
        self.calls = 0

    def __call__(self, prompt, seed):
        self.calls += 1
        return {'text':'Ji, main kal bhej dunga.' if seed % 2 else 'Haan yaar, kal bhej dunga.',
                'new_tokens':8, 'hit_token_cap':False, 'seconds':.01}


class GenerationTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.ReleaseGateTest(); self.fixture.setUp()
        self.root = self.fixture.dir; self.release = self.root/'release'
        fixtures.f.release(self.release,'synthetic',self.fixture.policy,[self.fixture.votes])
        self.backend = FakeBackend(); self.revision = 'a'*40

    def tearDown(self):
        self.fixture.tearDown()

    def test_cache_resume_and_tamper_detection(self):
        out = self.root/'cache'
        result = generate(self.release,out,self.revision,families=1,backend=self.backend)
        self.assertEqual(result['sample_count'],6); self.assertEqual(self.backend.calls,6)
        generate(self.release,out,self.revision,families=1,backend=self.backend)
        self.assertEqual(self.backend.calls,6)
        pool = read_pool(Release(self.release),out)
        self.assertEqual(len(pool),2)
        self.assertTrue(all([r['index'] for r in rows]==[0,1,2] for rows in pool.values()))
        sample = next(p for p in out.glob('F*.json'))
        record = read_json(sample); record['text'] = 'modified'; write_json(sample,record)
        with self.assertRaisesRegex(ValueError,'Modified'):
            read_pool(Release(self.release),out)
        with self.assertRaisesRegex(ValueError,'Modified'):
            generate(self.release,out,self.revision,families=1,backend=self.backend)

    def test_partial_checkpoint_resume(self):
        class Interrupted(FakeBackend):
            def __call__(self, prompt, seed):
                if self.calls == 2:
                    raise RuntimeError('simulated interruption')
                return super().__call__(prompt,seed)
        backend = Interrupted(); out = self.root/'partial'
        with self.assertRaises(RuntimeError):
            generate(self.release,out,self.revision,families=1,backend=backend)
        self.assertEqual(len(list(out.glob('F*.json'))),2)
        generate(self.release,out,self.revision,families=1,backend=self.backend)
        self.assertEqual(self.backend.calls,4)

    def test_pilot_cannot_be_used_as_test_pool(self):
        out = self.root/'pilot'
        generate(self.release,out,self.revision,families=1,pilot=True,backend=self.backend)
        with self.assertRaisesRegex(ValueError,'test cache'):
            read_pool(Release(self.release),out)

    def test_full_rerank_blind_rate_and_analysis(self):
        config = {'seed':731,'features':{'ngram_range':[2,3],'max_features':100,'interaction_features':64},
                  'optimization':{'max_iter':300,'tolerance':1e-7},
                  'grid':{'rho':[.01],'lambda_rev':[.2],'mu_inv':[.3],'margin':[1.]},'bootstrap_samples':20}
        write_json(self.root/'config.json',config)
        train(self.release,self.root/'run',self.root/'config.json')
        generate(self.release,self.root/'cache',self.revision,families=2,backend=self.backend)
        result = rerank(self.release,self.root/'run',self.root/'cache',self.root/'selections')
        self.assertEqual(result['contexts'],4)
        selected = read_json(self.root/'selections/selections.json')
        self.assertEqual(len(selected),12)
        self.assertTrue(all(r['sample_id'].endswith('.0') for r in selected if r['system']=='B0'))
        prepare(self.root/'selections',self.root/'packets')
        maps = read_json(self.root/'packets/coordinator_map.json')['maps']
        paths = []
        for slot in (1,2):
            path = self.root/f'packets/reviewer{slot}/ratings.csv'; paths.append(path)
            with path.open(newline='') as f:
                reader = csv.DictReader(f); fields=reader.fieldnames; rows=list(reader)
            self.assertNotIn('system',fields); self.assertNotIn('family_id',fields)
            for row in rows:
                row['reviewer_id'] = 'synthetic-'+str(slot)
                row['rationale'] = 'Synthetic test fixture only.'
                system = maps[f'reviewer{slot}'][row['item_id']]['system']
                rating = str({'B0':2,'M1':3,'M2':4}[system])
                for d in ('appropriateness_1_to_5','fidelity_1_to_5','naturalness_1_to_5'):
                    row[d] = rating
            with path.open('w',newline='') as f:
                w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
        result = analyze(self.root/'packets/coordinator_map.json',*paths,self.root/'analysis.json',bootstrap_samples=20)
        self.assertEqual(result['ratings'],24)
        report = read_json(self.root/'analysis.json')
        self.assertEqual(report['dimensions']['appropriateness_1_to_5']['M2_minus_M1']['mean'],1.)
        self.assertEqual(report['agreement']['fidelity_1_to_5']['exact_agreement'],1.)

    def test_blank_ratings_block_analysis(self):
        rows=[]
        for audience in ('familiar','respectful'):
            for system in ('B0','M1','M2'):
                rows.append(dict(family_id='F100',audience=audience,system=system,context='example',
                                 relationship='friend',response='test only'))
        out=self.root/'selections';out.mkdir();write_json(out/'selections.json',rows)
        write_json(out/'manifest.json',{'status':'RERANKED','selections_sha256':sha(out/'selections.json')})
        prepare(out,self.root/'packets')
        with self.assertRaisesRegex(ValueError,'Reviewer ID'):
            analyze(self.root/'packets/coordinator_map.json',self.root/'packets/reviewer1/ratings.csv',
                    self.root/'packets/reviewer2/ratings.csv',self.root/'results.json')
        self.assertFalse((self.root/'results.json').exists())
