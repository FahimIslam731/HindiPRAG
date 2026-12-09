import unittest
import numpy as np
from numpy.testing import assert_allclose
from hindiprag.features import Features
from hindiprag.model import matrices


def rows():
    return [dict(response=response,context=context,relationship=relationship,audience=audience)
        for audience,relationship in [('familiar','friend'),('respectful','professor')]
        for context in ('send notes today','share the notes tonight')
        for response in ('haan yaar bhej dunga','ji aapko bhej dunga')]


class FeatureAblationTests(unittest.TestCase):
    def test_reduced_variants_ignore_context_and_relationship(self):
        original=rows()
        changed=[dict(r,context='ENTIRELY DIFFERENT',relationship='stranger') for r in original]
        for variant in ('response_only','response_audience'):
            f=Features(feature_set=variant).fit(original)
            assert_allclose(f.transform(original).toarray(),f.transform(changed).toarray(),atol=0,rtol=0)
            self.assertNotIn('context',f.state())

    def test_only_audience_variant_can_react_to_audience(self):
        original=rows()
        for variant in ('response_only','response_audience'):
            f=Features(feature_set=variant).fit(original)
            a=dict(original[0],audience='familiar');b=dict(a,audience='respectful')
            different=np.any(f.transform([a]).toarray()!=f.transform([b]).toarray())
            self.assertEqual(different,variant=='response_audience')

    def test_reduced_invariance_is_zero_full_is_not(self):
        flags=[dict(jra_eligible=True,resolved={k:v for k,v in zip(
            ['familiar.scenario','familiar.paraphrase','respectful.scenario','respectful.paraphrase'],
            ['left','left','right','right'])})]
        for variant in ('response_only','response_audience','full'):
            f=Features(feature_set=variant,interaction_features=8192).fit(rows())
            invariance=matrices(f,rows(),flags)[2]
            self.assertEqual(bool(np.any(invariance.data)),variant=='full')

    def test_roundtrip_and_legacy_default(self):
        for variant in ('response_only','response_audience','full'):
            f=Features(feature_set=variant).fit(rows());state=f.state()
            restored=Features.from_state(state)
            assert_allclose(f.transform(rows()).toarray(),restored.transform(rows()).toarray())
            self.assertEqual('feature_set' in state['params'],variant!='full')
        with self.assertRaises(ValueError):Features(feature_set='unknown')
