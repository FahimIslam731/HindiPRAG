import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from numpy.testing import assert_allclose
from hindiprag.features import Features
from hindiprag.robustness import grouped_folds, training_subset, paired_group_interval, selection_key, Runner
from hindiprag.data import read_json


def rows():
    return [dict(response=r,context='send notes today',relationship='friend',audience=a)
            for a in ('familiar','respectful') for r in ('haan yaar','aap ji')]


class RobustnessTests(unittest.TestCase):
    def test_grouped_folds_exhaustive_disjoint_deterministic(self):
        ids=list('abcdefg'); groups=dict(zip(ids,['x','x','y','z','z','u','v']))
        folds=grouped_folds(ids,groups,3,731)
        self.assertEqual(folds,grouped_folds(ids[::-1],groups,3,731))
        self.assertEqual(sorted(sum(folds,[])),ids)
        seen=set()
        for fold in folds:
            keys={groups[f] for f in fold}
            self.assertFalse(seen & keys); seen.update(keys)
        with self.assertRaises(ValueError): grouped_folds(ids,groups,6,731)

    def test_learning_subsets_nested_and_complete_groups(self):
        ids=[str(i) for i in range(24)]; groups={f:str(int(f)//2) for f in ids}
        previous=set()
        for fraction in (.25,.5,.75,1.):
            selected=set(training_subset(ids,groups,fraction,11))
            self.assertTrue(previous<=selected)
            for f in selected:
                self.assertTrue({g for g in ids if groups[g]==groups[f]}<=selected)
            previous=selected
        self.assertEqual(previous,set(ids))

    def test_blocks_preserve_audience_and_serialize(self):
        original=rows(); reference=None
        for variant in ('blocked_audience','blocked_relationship','blocked_scenario','blocked_full'):
            f=Features(feature_set=variant,interaction_features=64).fit(original)
            values=f.transform(original).toarray(); d=len(f.response.vocabulary_)
            self.assertEqual(values.shape[1],d+64)
            if reference is None: reference=values[:,d:d+16]
            assert_allclose(values[:,d:d+16],reference,atol=0,rtol=0)
            assert_allclose(Features.from_state(f.state()).transform(original).toarray(),values)
            if variant=='blocked_audience': self.assertFalse(values[:,d+16:].any())
            if variant=='blocked_relationship': self.assertFalse(values[:,d+32:].any())
            if variant=='blocked_scenario': self.assertFalse(values[:,d+16:d+32].any())
        with self.assertRaises(ValueError): Features(feature_set='blocked_full',interaction_features=3)

    def test_omitted_information_cannot_change_features(self):
        original=rows(); changed=[dict(r,context='completely novel wording') for r in original]
        for variant in ('blocked_audience','blocked_relationship'):
            f=Features(feature_set=variant).fit(original)
            assert_allclose(f.transform(original).toarray(),f.transform(changed).toarray(),atol=0,rtol=0)
        f=Features(feature_set='blocked_scenario').fit(original)
        self.assertTrue(np.any(f.transform(original).toarray()!=f.transform(changed).toarray()))
        assert_allclose(f.transform(original).toarray(),f.transform([dict(r,relationship='boss') for r in original]).toarray())

    def test_component_interval_pairs_and_eligibility(self):
        flags=[dict(family_id=str(i),sc_eligible=i<3) for i in range(4)]
        good=np.tile([1,1,-1,-1],(4,1)); bad=-good
        groups={'0':'x','1':'x','2':'y','3':'z'}
        same=paired_group_interval(flags,good,good,groups,100)
        self.assertEqual(same['ci95'],[0.,0.]); self.assertEqual(same['groups'],2)
        gain=paired_group_interval(flags,good,bad,groups,100)
        self.assertEqual(gain['ci95'],[1.,1.]); self.assertEqual(gain['eligible'],3)

    def test_selection_none_and_first_tie(self):
        scores=dict(sc={'accuracy':None},jra={'accuracy':None},all_strict_preferences={'accuracy':.5})
        self.assertEqual(selection_key(scores),(-1.,-1.,.5))

    def test_nested_fit_keeps_test_vocabulary_out(self):
        # A small end-to-end fit with a unique held-out response character.
        families={}; flags={}
        for i in range(7):
            fid=str(i)
            families[fid]=dict(candidates=[{'id':'A','text':'yaar '+('Ω'*4 if i==6 else 'haan')},
                {'id':'B','text':'aap ji'}],contexts={a:dict(scenario='notes today',paraphrase='notes please',relationship=a)
                                                     for a in ('familiar','respectful')})
            flags[fid]=dict(family_id=fid,left_id='A',right_id='B',jra_eligible=True,sc_eligible=True,
                resolved={'familiar.scenario':'left','familiar.paraphrase':'left',
                          'respectful.scenario':'right','respectful.paraphrase':'right'})
        data=SimpleNamespace(families=families,flags=flags)
        cfg=read_json('configs/ranking.json'); cfg['features']['interaction_features']=64
        with tempfile.TemporaryDirectory() as root:
            runner=Runner(data,{f:f for f in families},cfg,{'inner_folds':3},root)
            result=runner.train_selected(list('012345'),['6'],'response_audience',['B2'],731,Path(root)/'model')
            state=read_json(Path(root)/'model/features.json')
            self.assertFalse(any('Ω' in token for token in state['response']['vocabulary']))
            self.assertEqual(result['response_audience/B2'].shape,(1,4))
            self.assertEqual(runner.fits,7)
            with self.assertRaises(ValueError):
                runner.train_selected(['0','1','2'],['0'],'response_audience',['B2'],731,Path(root)/'invalid')
