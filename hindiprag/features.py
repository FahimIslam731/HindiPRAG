"""Shared train-only TF-IDF with sparse context/relationship-response interactions."""
import re
import numpy as np
from scipy.sparse import hstack
from sklearn.feature_extraction import FeatureHasher
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize


def tokens(text):
    return sorted(set(re.findall(r'\w+', text.lower(), flags=re.UNICODE)))


class Features:
    def __init__(self, ngram_range=(2, 5), max_features=12000, interaction_features=8192):
        self.params = dict(ngram_range=list(ngram_range), max_features=max_features,
                           interaction_features=interaction_features)
        self.context = self._vectorizer()
        self.response = self._vectorizer()
        self.hasher = FeatureHasher(n_features=interaction_features, input_type='dict', alternate_sign=False)

    def _vectorizer(self, vocabulary=None):
        return TfidfVectorizer(analyzer='char', ngram_range=tuple(self.params['ngram_range']),
                               max_features=self.params['max_features'], sublinear_tf=True,
                               vocabulary=vocabulary, dtype=np.float64)

    def fit(self, rows):
        if not rows:
            raise ValueError('No training examples.')
        self.context.fit([r['context'] for r in rows])
        self.response.fit([r['response'] for r in rows])
        return self

    @staticmethod
    def interactions(row):
        # Include scenario-response interactions: role-only features would make
        # every neutral paraphrase penalty identically zero by construction.
        response = tokens(row['response'])
        context = tokens(row['context'])
        relation = row['relationship'].strip().lower()
        out = {f'ctx:{c}|resp:{y}': 1.0 for c in context for y in response}
        for y in response:
            out[f'audience:{row["audience"]}|resp:{y}'] = 1.0
            out[f'relationship:{relation}|resp:{y}'] = 1.0
        return out

    def transform(self, rows):
        return hstack([self.context.transform([r['context'] for r in rows]),
                       self.response.transform([r['response'] for r in rows]),
                       normalize(self.hasher.transform(self.interactions(r) for r in rows))], format='csr')

    def state(self):
        return {'params': self.params, **{name: {'vocabulary': {k: int(v) for k, v in vec.vocabulary_.items()},
                                               'idf': vec.idf_.tolist()}
                                          for name, vec in [('context', self.context), ('response', self.response)]}}

    @classmethod
    def from_state(cls, state):
        obj = cls(**state['params'])
        for name in ('context', 'response'):
            vec = obj._vectorizer(state[name]['vocabulary'])
            vec.idf_ = np.asarray(state[name]['idf'], dtype=float)
            setattr(obj, name, vec)
        return obj
