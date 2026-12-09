import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from hindiprag.data import read_json
from hindiprag.human_followup import HumanSubset


class HumanFollowupTests(unittest.TestCase):
    def fixture(self, root):
        prefs=[];pairs=[];ratings=[]
        for fid in ('F069','F107'):
            for a in ('familiar','respectful'):
                for p in ('scenario','paraphrase'):
                    if fid=='F107' and (a,p)!=('familiar','scenario'):continue
                    key=dict(family_id=fid,audience=a,phrasing=p,annotator_id='fixture')
                    prefs.append(dict(**key,preferred_candidate_id='A' if a=='familiar' else 'B',tied_candidate_ids='',decision_rationale='Synthetic fixture'))
                    pairs.append(dict(**key,left_id='A',right_id='B',outcome='left' if a=='familiar' else 'right',rationale='Synthetic fixture'))
                    for c in ('A','B','C'):
                        ratings.append(dict(**key,candidate_id=c,meaning_fidelity='pass',register_fit='appropriate',naturalness_1_to_5='3'))
        for stem,rows in [('preferences',prefs),('pairwise',pairs),('candidate_ratings',ratings)]:
            with (root/f'HindiPRAG_{stem}_devarchith.csv').open('w',newline='') as f:
                w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

    def test_conflict_exclusion_and_partial_test_stay_unknown(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);self.fixture(root)
            primary=HumanSubset(root);sensitivity=HumanSubset(root,True)
            self.assertEqual(primary.flags['F069']['resolved']['familiar.scenario'],'unclear')
            self.assertEqual(sensitivity.flags['F069']['resolved']['familiar.scenario'],'left')
            self.assertFalse(primary.flags['F107']['jra_eligible'])
            self.assertEqual(primary.coverage['test']['contexts'],1)
            self.assertEqual(primary.coverage['test']['complete_families'],0)
            self.assertEqual(primary.splits['train'],['F069'])
            self.assertEqual(primary.manifest['status'],'SINGLE_REVIEWER_EXPLORATORY')

    def test_direct_pair_duplicates_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);self.fixture(root)
            path=root/'HindiPRAG_pairwise_devarchith.csv'
            text=path.read_text();path.write_text(text+text.splitlines()[1]+'\n')
            with self.assertRaisesRegex(ValueError,'Duplicate'):HumanSubset(root)

    def test_candidate_rating_reviewer_must_match(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);self.fixture(root)
            path=root/'HindiPRAG_candidate_ratings_devarchith.csv'
            with path.open() as f:rows=list(csv.DictReader(f))
            rows[0]['annotator_id']='another_reviewer'
            with path.open('w',newline='') as f:
                w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
            with self.assertRaisesRegex(ValueError,'reviewer differs'):HumanSubset(root)

    def test_duplicate_family_across_splits_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);self.fixture(root)
            splits=read_json('data/splits.json')
            splits['splits']['test'].append('F069')
            with patch('hindiprag.human_followup.read_json',return_value=splits):
                with self.assertRaisesRegex(ValueError,'split coverage'):HumanSubset(root)

    def test_pilot_cannot_move_to_test(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);self.fixture(root)
            splits=read_json('data/splits.json')
            splits['splits']['train'].remove('F001');splits['splits']['test'].append('F001')
            with patch('hindiprag.human_followup.read_json',return_value=splits):
                with self.assertRaisesRegex(ValueError,'pilot must remain'):HumanSubset(root)
