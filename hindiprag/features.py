"""Shared train-only TF-IDF with sparse context/relationship-response interactions."""
import re
import numpy as np
from scipy.sparse import hstack, csr_matrix
from sklearn.feature_extraction import FeatureHasher
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize


def tokens(text):
    return sorted(set(re.findall(r'\w+', text.lower(), flags=re.UNICODE)))


class Features:
    def __init__(self, ngram_range=(2, 5), max_features=12000, interaction_features=8192, feature_set="full"):
        if feature_set not in {"full", "response_only", "response_audience", "blocked_audience",
                               "blocked_relationship", "blocked_scenario", "blocked_full",
                               "factor_shared_global", "factor_shared_block",
                               "factor_split_global", "factor_split_block"}:
            raise ValueError("Unknown feature set: " + str(feature_set))
        if (feature_set.startswith('blocked_') or feature_set.startswith('factor_')) and interaction_features < 4:
            raise ValueError('Blocked features require at least four interaction columns.')
        self.feature_set = feature_set
        self.params = dict(ngram_range=list(ngram_range), max_features=max_features,
                           interaction_features=interaction_features)
        # Keep legacy full-feature serialization unchanged.
        if feature_set != "full":
            self.params["feature_set"] = feature_set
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
        if self.feature_set == 'full':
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

    @staticmethod
    def audience_interactions(row):
        return {f'audience:{row["audience"]}|resp:{y}': 1.0 for y in tokens(row['response'])}

    def transform(self, rows):
        if self.feature_set.startswith('factor_'):
            # A 2x2 control: hash allocation x normalization, all information
            # retained and the final interaction vector always unit length.
            n = self.params['interaction_features']
            split = '_split_' in self.feature_set
            per_block = self.feature_set.endswith('_block')
            sizes = [n//4, n//4, n-2*(n//4)] if split else [n, n, n]
            blocks = []
            for prefix, size in zip(('audience:', 'relationship:', 'ctx:'), sizes):
                hasher = FeatureHasher(n_features=size, input_type='dict', alternate_sign=False)
                values = ({k:v for k,v in self.interactions(r).items() if k.startswith(prefix)} for r in rows)
                block = hasher.transform(values)
                blocks.append(normalize(block) if per_block else block)
            combined = hstack(blocks, format='csr') if split else blocks[0]+blocks[1]+blocks[2]
            return hstack([self.response.transform([r['response'] for r in rows]),
                           normalize(combined)], format='csr')
        if self.feature_set.startswith('blocked_'):
            # Fixed column positions and independent norms: adding a block cannot
            # change the audience representation. Inactive blocks stay zero.
            n = self.params['interaction_features']; sizes = [n//4, n//4, n-2*(n//4)]
            active = {'blocked_audience': (True, False, False),
                      'blocked_relationship': (True, True, False),
                      'blocked_scenario': (True, False, True),
                      'blocked_full': (True, True, True)}[self.feature_set]
            blocks = [self.response.transform([r['response'] for r in rows])]
            for prefix, size, enabled in zip(('audience:', 'relationship:', 'ctx:'), sizes, active):
                if enabled:
                    hasher = FeatureHasher(n_features=size, input_type='dict', alternate_sign=False)
                    values = ({k: v for k, v in self.interactions(r).items() if k.startswith(prefix)} for r in rows)
                    blocks.append(normalize(hasher.transform(values)))
                else:
                    blocks.append(csr_matrix((len(rows), size)))
            return hstack(blocks, format='csr')
        if self.feature_set == 'response_only':
            return self.response.transform([r['response'] for r in rows]).tocsr()
        if self.feature_set == 'response_audience':
            return hstack([self.response.transform([r['response'] for r in rows]),
                           normalize(self.hasher.transform(self.audience_interactions(r) for r in rows))], format='csr')
        return hstack([self.context.transform([r['context'] for r in rows]),
                       self.response.transform([r['response'] for r in rows]),
                       normalize(self.hasher.transform(self.interactions(r) for r in rows))], format='csr')

    def state(self):
        return {'params': self.params, **{name: {'vocabulary': {k: int(v) for k, v in vec.vocabulary_.items()},
                                               'idf': vec.idf_.tolist()}
                                          for name, vec in ([('context', self.context), ('response', self.response)]
                                                            if self.feature_set == 'full' else [('response', self.response)])}}

    @classmethod
    def from_state(cls, state):
        obj = cls(**state['params'])
        for name in (('context', 'response') if obj.feature_set == 'full' else ('response',)):
            vec = obj._vectorizer(state[name]['vocabulary'])
            vec.idf_ = np.asarray(state[name]['idf'], dtype=float)
            setattr(obj, name, vec)
        return obj
