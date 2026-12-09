import unittest
import numpy as np
from numpy.testing import assert_allclose
from hindiprag.features import Features
from hindiprag.mechanism import mechanism


class MechanismTests(unittest.TestCase):
    def test_factorial_norms_information_and_roundtrip(self):
        rows=[dict(context='send the notes today',response=r,audience=a,relationship=a+' friend')
              for a in ('familiar','respectful') for r in ('yaar haan','aap ji')]
        for mode in ('shared_global','shared_block','split_global','split_block'):
            f=Features(feature_set='factor_'+mode,interaction_features=64).fit(rows)
            x=f.transform(rows).toarray(); d=len(f.response.vocabulary_)
            self.assertEqual(x.shape[1],d+64)
            assert_allclose(np.linalg.norm(x[:,d:],axis=1),1)
            assert_allclose(Features.from_state(f.state()).transform(rows).toarray(),x)
            for field in ('context','relationship','audience'):
                changed=[dict(r,**{field:'completely different'}) for r in rows]
                self.assertFalse(np.allclose(f.transform(changed).toarray(),x))
        blocked=Features(feature_set='blocked_full',interaction_features=64).fit(rows)
        unit=Features(feature_set='factor_split_block',interaction_features=64).fit(rows)
        assert_allclose(blocked.transform(rows).toarray()[:,-64:]/np.sqrt(3),
                        unit.transform(rows).toarray()[:,-64:])
        full=Features(feature_set='full',interaction_features=64).fit(rows)
        control=Features(feature_set='factor_shared_global',interaction_features=64).fit(rows)
        assert_allclose(full.transform(rows).toarray()[:,-64:],control.transform(rows).toarray()[:,-64:])

    def test_mechanism_distinguishes_smoothing_from_correctness(self):
        flags=[dict(sc_eligible=True,resolved=dict(zip(['familiar.scenario','familiar.paraphrase','respectful.scenario','respectful.paraphrase'],['left','left','right','right'])))]
        a=np.array([[2,1,2,1.]])
        b=np.array([[1,1,-1,-1.]])
        r=mechanism(flags,a,b)
        self.assertEqual(r['strict_fixes'],2);self.assertEqual(r['strict_regressions'],0)
        self.assertEqual(r['sc_gains'],1);self.assertEqual(r['choice_changes'],2)
        self.assertEqual(r['mean_absolute_gap_change_M2'],0)
        c=np.array([[1,1,1,1.]])
        r=mechanism(flags,a,c)
        self.assertEqual(r['choice_changes'],0);self.assertEqual(r['sc_gains'],0)
        self.assertEqual(r['mean_absolute_gap_change_M2'],0)
