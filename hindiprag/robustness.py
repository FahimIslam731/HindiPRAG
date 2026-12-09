"""Retrospective grouped nested CV and learning curves; no new labels required."""
import argparse
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from .data import Release, read_json, write_json, jsonl, sha
from .experiment import grid, provenance
from .features import Features
from .human_followup import HumanSubset
from .metrics import summary, outcomes
from .model import matrices, fit, predict, heuristic
from .pilot import components


def grouped_folds(ids, groups, n, seed):
    """Label-blind, family-count-balanced folds with indivisible components."""
    members = {}
    for fid in sorted(ids):
        members.setdefault(groups[fid], []).append(fid)
    if n < 2 or len(members) < n:
        raise ValueError('Too few groups for the requested folds.')
    keys = sorted(members)
    rng = np.random.default_rng(seed); rng.shuffle(keys)
    keys.sort(key=lambda k: -len(members[k]))  # Stable random tie breaking.
    folds = [[] for _ in range(n)]
    for key in keys:
        folds[min(range(n), key=lambda j: len(folds[j]))].extend(members[key])
    return [sorted(fold) for fold in folds]


def training_subset(ids, groups, fraction, seed):
    if not 0 < fraction <= 1:
        raise ValueError('Training fraction must be in (0, 1].')
    keys = sorted({groups[f] for f in ids})
    np.random.default_rng(seed).shuffle(keys)
    keep = set(keys[:max(3, int(np.ceil(len(keys)*fraction)))])
    return sorted(f for f in ids if groups[f] in keep)


def selection_key(scores):
    return tuple(-1. if scores[k]['accuracy'] is None else scores[k]['accuracy']
                 for k in ('sc', 'jra', 'all_strict_preferences'))


def paired_group_interval(flags, a, b, groups, samples=10000, seed=731):
    """Paired component bootstrap, conditional on SC-eligible components."""
    av = outcomes(flags, a)['sc']; bv = outcomes(flags, b)['sc']
    totals = {}
    for i, flag in enumerate(flags):
        if flag['sc_eligible']:
            key = groups[flag['family_id']]
            total = totals.setdefault(key, [0, 0])
            total[0] += int(av[i])-int(bv[i]); total[1] += 1
    if not totals:
        return dict(eligible=0, groups=0, difference=None, ci95=None)
    values = np.asarray(list(totals.values()))
    draws = np.random.default_rng(seed).integers(len(values), size=(samples, len(values)))
    sums = values[draws].sum(axis=1)
    return dict(eligible=int(values[:,1].sum()), groups=len(values),
                difference=float(values[:,0].sum()/values[:,1].sum()),
                ci95=np.quantile(sums[:,0]/sums[:,1], [.025,.975]).tolist(),
                unit='connected template component', samples=samples,
                interpretation='Descriptive conditional interval; does not include model-selection or training-set uncertainty.')


class Runner:
    def __init__(self, dataset, groups, config, plan, output):
        self.data, self.groups, self.config, self.plan, self.output = dataset, groups, config, plan, Path(output)
        self.fits = 0

    def rows(self, ids):
        proxy = SimpleNamespace(families=self.data.families, flags=self.data.flags, splits={'subset': ids})
        return Release.examples(proxy, 'subset')

    def flags(self, ids):
        return [self.data.flags[f] for f in ids]

    def train_selected(self, train, test, variant, models, seed, target):
        target.mkdir(parents=True)
        if {self.groups[f] for f in train} & {self.groups[f] for f in test}:
            raise ValueError('Outer group leakage.')
        folds = grouped_folds(train, self.groups, self.plan['inner_folds'], seed)
        params = {m:list(grid(self.config,m)) for m in models}
        oof = {m:np.zeros((len(p),len(train),4)) for m,p in params.items()}
        positions = {f:i for i,f in enumerate(train)}
        inner_records = []
        for valid in folds:
            inner = sorted(set(train)-set(valid))
            if {self.groups[f] for f in inner} & {self.groups[f] for f in valid}:
                raise ValueError('Inner group leakage.')
            features = Features(**self.config['features'],feature_set=variant).fit(self.rows(inner))
            mats = matrices(features,self.rows(inner),self.flags(inner))
            record = dict(train=inner, validation=valid, optimizations={})
            for m in models:
                record['optimizations'][m] = []
                for j,p in enumerate(params[m]):
                    w,opt = fit(mats,p,**self.config['optimization']); self.fits += 1
                    oof[m][j,[positions[f] for f in valid],:] = predict(features,self.rows(valid),w)
                    record['optimizations'][m].append(opt)
            inner_records.append(record)
        features = Features(**self.config['features'],feature_set=variant).fit(self.rows(train))
        mats = matrices(features,self.rows(train),self.flags(train))
        selected = {}; predictions = {}; weights = {}
        for m in models:
            scores = [summary(self.flags(train),g) for g in oof[m]]
            best = max(range(len(scores)),key=lambda j:selection_key(scores[j]))
            w,opt = fit(mats,params[m][best],**self.config['optimization']); self.fits += 1
            predictions[variant+'/'+m] = predict(features,self.rows(test),w); weights[m] = w
            selected[m] = dict(parameters=params[m][best],optimization=opt,inner_scores=scores,
                selected_grid_index=best,selection_fallback=scores[best]['sc']['eligible']==0)
        write_json(target/'selection.json',dict(train=train,test=test,inner_folds=inner_records,selected=selected,
            train_counts=dict(families=len(train),groups=len({self.groups[f] for f in train}),strict_pairs=mats[0].shape[0])))
        write_json(target/'features.json',features.state()); np.savez_compressed(target/'weights.npz',**weights)
        np.savez_compressed(target/'predictions.npz',**predictions)
        return predictions

    def cross_validate(self, ids, seed, variants, name, fraction=1., subset_seed=0):
        folds = grouped_folds(ids,self.groups,self.plan['outer_folds'],seed)
        predictions = {v+'/'+m:np.zeros((len(ids),4)) for v,models in variants.items() for m in models}
        positions = {f:i for i,f in enumerate(ids)}; fold_scores = []; counts = []
        for i,test in enumerate(folds):
            train = sorted(set(ids)-set(test))
            if fraction < 1:
                train = training_subset(train,self.groups,fraction,subset_seed+i*1009)
            counts.append(dict(families=len(train),groups=len({self.groups[f] for f in train}),
                               strict_pairs=summary(self.flags(train),np.ones((len(train),4)))['all_strict_preferences']['eligible']))
            scores = {}
            for variant,models in variants.items():
                found = self.train_selected(train,test,variant,models,seed+i+100,
                    self.output/name/f'fold-{i}'/variant)
                for key,gaps in found.items():
                    predictions[key][[positions[f] for f in test]] = gaps
                    scores[key] = summary(self.flags(test),gaps)
            fold_scores.append(scores)
            print(name,'fold',i+1,'/',len(folds),'fits',self.fits,flush=True)
        predictions.update(B1=heuristic(self.rows(ids)),always_A=np.ones((len(ids),4)),always_B=-np.ones((len(ids),4)))
        flags = self.flags(ids)
        result = dict(seed=seed,models={k:summary(flags,g) for k,g in predictions.items()},fold_scores=fold_scores,
            training_counts=counts,primary_contrast=paired_group_interval(flags,predictions['response_audience/B2'],
                predictions['full/B2'],self.groups,self.plan['bootstrap_samples'],seed))
        if 'full/M2' in predictions:
            result['M2_minus_M1'] = paired_group_interval(flags,predictions['full/M2'],predictions['full/M1'],self.groups)
        write_json(self.output/name/'summary.json',result)
        write_json(self.output/name/'folds.json',dict(ids=ids,test_folds=folds,groups=self.groups))
        np.savez_compressed(self.output/name/'oof_predictions.npz',**predictions)
        return result


def run(export, output, protocol='configs/robustness.json'):
    output = Path(output)
    if output.exists():
        raise FileExistsError('Use a fresh output directory.')
    plan = read_json(protocol); config = read_json(plan['base_config']); dataset = HumanSubset(export)
    families = {f['family_id']:f for f in jsonl('data/draft/families.jsonl')}
    linked = components(families,read_json('data/splits.json').get('conservative_links',[]))
    ids = sorted(dataset.families); groups = {f:linked[f] for f in ids}
    output.mkdir(parents=True)
    write_json(output/'protocol.json',dict(plan=plan,plan_sha256=sha(protocol),base_config=config,
        human_manifest=dataset.manifest,provenance=provenance(dataset)))
    runner = Runner(dataset,groups,config,plan,output); results = {}; curves = []
    for seed in plan['seeds']:
        variants = plan['models'] if seed==plan['primary_seed'] else plan['repeat_models']
        results[str(seed)] = runner.cross_validate(ids,seed,variants,f'cv-{seed}')
    for fraction in plan['learning_fractions']:
        if fraction == 1:
            curves.append(dict(fraction=1.,subset_seed=None,result=results[str(plan['primary_seed'])])); continue
        for subset_seed in plan['learning_subset_seeds']:
            found = runner.cross_validate(ids,plan['primary_seed'],plan['repeat_models'],
                f'learning-{fraction}-{subset_seed}',fraction,subset_seed)
            curves.append(dict(fraction=fraction,subset_seed=subset_seed,result=found))
    result = dict(status='COMPLETED_RETROSPECTIVE',protocol_sha256=sha(output/'protocol.json'),
        families=len(ids),groups=len(set(groups.values())),contexts=209,conflicts_excluded=1,
        coverage=dataset.coverage,fits=runner.fits,nested_cv=results,learning_curves=curves,
        limitations=[plan['interpretation'],'Single reviewer account, no inter-rater validation.',
            'Only 53 families have direct A/B labels; Varun top-set acceptability labels are a different task.',
            'Block controls preserve audience values but change hash allocation and total vector norm versus the legacy features.',
            'Bootstrap intervals describe pooled out-of-fold outcomes conditional on these fitted models.'])
    write_json(output/'summary.json',result)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--export',required=True); p.add_argument('--output',required=True)
    p.add_argument('--protocol',default='configs/robustness.json')
    args=p.parse_args(); run(args.export,args.output,args.protocol)
