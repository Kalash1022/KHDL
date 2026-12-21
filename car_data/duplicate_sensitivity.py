"""Re-evaluate grouping after reviewed duplicate evidence, without replacing prior results.

Reviewed pairs were selected after seeing the original split. Both evaluations
are exploratory and neither constitutes an untouched independent holdout.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import time

import joblib
import numpy as np
import pandas as pd

from car_data.data import sha256_file
from car_data.modeling import (FEATURES, SEED, MedianBaseline, candidate_groups,
                               load_data, make_model, make_split, metrics,
                               run_rq2, write_json)

STRONG_LABELS = {'bien_so_trung_trong_mo_ta', 'anh_cung_khung_hinh_va_mo_ta_giong'}


class UnionFind:
    def __init__(self, n):
        self.parents = list(range(n))
        self.ranks = [0] * n

    def find(self, x):
        while x != self.parents[x]:
            self.parents[x] = self.parents[self.parents[x]]
            x = self.parents[x]
        return x

    def union(self, a, b):
        a, b = self.find(a), self.find(b)
        if a == b:
            return
        if self.ranks[a] < self.ranks[b]:
            a, b = b, a
        self.parents[b] = a
        if self.ranks[a] == self.ranks[b]:
            self.ranks[a] += 1


def build_groups(data, reviewed_pairs):
    """Union all original candidate groups with only manually strong pairs.

    Grouping is for split isolation, not a claim that the cars are identical.
    Non-strong rows are not used as new edges. Original candidate groups remain
    intact, so a non-strong pair may still be connected through other edges.
    """
    if data.observation_id.isna().any() or data.observation_id.duplicated().any():
        raise ValueError('Missing or repeated observation identifiers')
    old_groups, _ = candidate_groups(data)
    uf = UnionFind(len(data))
    by_original = {}
    for pos, group in enumerate(old_groups):
        if group in by_original:
            uf.union(pos, by_original[group])
        else:
            by_original[group] = pos
    positions = {obs: pos for pos, obs in enumerate(data.observation_id)}
    chosen = reviewed_pairs.loc[reviewed_pairs.review_label.isin(STRONG_LABELS)].copy()
    if chosen.empty:
        raise ValueError('No manually reviewed strong-evidence pairs')
    pairs_seen = set()
    for row in chosen.itertuples():
        a, b = str(row.observation_id_a), str(row.observation_id_b)
        if a not in positions or b not in positions or a == b:
            raise ValueError('Invalid observation identifiers in reviewed pair')
        pair = tuple(sorted((a, b)))
        if pair in pairs_seen:
            raise ValueError('Repeated reviewed pair')
        pairs_seen.add(pair)
        uf.union(positions[a], positions[b])
    # Stable content-derived group identity regardless of union order.
    components = {}
    for pos, obs in enumerate(data.observation_id):
        root = uf.find(pos)
        components[root] = min(components.get(root, obs), obs)
    groups = pd.Series([components[uf.find(pos)] for pos in range(len(data))], index=data.index, name='reviewed_group')
    return groups, chosen


def fixed_holdout_split(data, groups, original):
    """Keep old test intact; remove original train rows connected to old test."""
    obs = data.observation_id
    train_set, test_set = set(original['train']), set(original['test'])
    if (len(train_set) != len(original['train']) or len(test_set) != len(original['test']) or
            train_set & test_set or train_set | test_set != set(obs)):
        raise ValueError('Original split does not partition current dataset')
    test_mask = obs.isin(test_set)
    train_mask = obs.isin(train_set)
    test_groups = set(groups.loc[test_mask])
    removed = train_mask & groups.isin(test_groups)
    retained = train_mask & ~removed
    if set(groups.loc[retained]) & test_groups:
        raise AssertionError('A reviewed group crosses the fixed test split')
    return retained, test_mask, removed


def _validated_inputs(data_dir, dataset_id, manifest):
    old = Path(data_dir).resolve() / 'analysis' / dataset_id / 'modeling'
    old_results = json.loads((old / 'results.json').read_text(encoding='utf8'))
    old_split = json.loads((old / 'split.json').read_text(encoding='utf8'))
    audit = json.loads((old / 'cross_split_72_manual_review_summary.json').read_text(encoding='utf8'))
    review_path = old / 'cross_split_72_manual_review.csv'
    if old_results['metadata']['dataset_id'] != dataset_id or old_split['dataset_id'] != dataset_id:
        raise ValueError('Prior results do not match dataset ID')
    if old_results['metadata']['dataset_observations_sha256'] != manifest['artifacts']['observations.csv']:
        raise ValueError('Prior results use another observations snapshot')
    split_hash = sha256_file(old / 'split.json')
    if split_hash != old_results['metadata']['split_sha256'] or split_hash != audit['split_sha256']:
        raise ValueError('Prior split hash does not match prior results or review')
    if sha256_file(review_path) != audit['review_csv_sha256']:
        raise ValueError('Reviewed-pairs CSV does not match its review summary')
    if sha256_file(old / 'model.joblib') != old_results['metadata']['model_sha256']:
        raise ValueError('Prior model hash does not match prior results')
    pairs = pd.read_csv(review_path, dtype={'observation_id_a': str, 'observation_id_b': str})
    if len(pairs) != audit['pairs']:
        raise ValueError('Reviewed pair count does not match review summary')
    return old, old_results, old_split, audit, pairs


def _predict(model, frame):
    return np.exp(np.clip(model.predict(frame[FEATURES]), 0, 30))


def _fixed_test_experiment(data, groups, old, old_results, old_split, out):
    keep, test_mask, removed = fixed_holdout_split(data, groups, old_split)
    train_df, test_df = data.loc[keep].copy(), data.loc[test_mask].copy()
    model_name = old_results['rq2']['selected_model']
    old_model = joblib.load(old / 'model.joblib')
    old_prediction = _predict(old_model, test_df)
    old_metrics = metrics(test_df.price, old_prediction)
    expected = old_results['rq2']['test_selected']
    if any(not np.isclose(old_metrics[key], expected[key], rtol=1e-7, atol=1e-7)
           for key in ('mae_million_vnd', 'mape_pct', 'mdape_pct', 'r2_log')):
        raise ValueError('Prior model does not reproduce stored test metrics')
    # Fixed model and hyperparameters selected previously; no tuning on held-out test.
    model = make_model(model_name, 'cpu').fit(train_df[FEATURES], np.log(train_df.price))
    new_prediction = _predict(model, test_df)
    new_metrics = metrics(test_df.price, new_prediction)
    baseline = MedianBaseline().fit(train_df).predict(test_df)
    result = {'same_test_rows': len(test_df), 'train_before': len(old_split['train']),
              'train_after': len(train_df), 'train_rows_removed_due_to_test_groups': int(removed.sum()),
              'model_kind_and_hyperparameters': model_name,
              'old_model_old_test': old_metrics, 'refit_after_train_removal_same_test': new_metrics,
              'refit_baseline_same_test': metrics(test_df.price, baseline),
              'delta_new_minus_old': {key: float(new_metrics[key]-old_metrics[key])
                   for key in ('mae_million_vnd', 'mape_pct', 'mdape_pct', 'r2_log')},
              'limitations': ['The 33 pairs were selected for review using this original train/test split; this is post-hoc exploratory.',
                  'Same test permits a paired descriptive comparison, but does not prove causal leakage or quantify missed duplicates.',
                  'Possible duplicates within the held-out test remain; models are not reselected on this test.']}
    pd.DataFrame({'observation_id':test_df.observation_id, 'actual_vnd':test_df.price,
                  'old_prediction_vnd':old_prediction, 'refit_prediction_vnd':new_prediction,
                  'refit_baseline_vnd':baseline}).to_csv(out/'fixed_test_predictions.csv',index=False)
    pd.DataFrame({'observation_id':data.loc[removed, 'observation_id'],
                  'reviewed_group':groups.loc[removed]}).to_csv(out/'fixed_test_removed_train.csv',index=False)
    joblib.dump(model, out/'fixed_test_refit.joblib',compress=3)
    write_json(out/'fixed_test_metrics.json',result)
    return result


def run_sensitivity(data_dir, dataset_id, device='cpu'):
    if device not in ('cpu', 'cuda'):
        raise ValueError('device must be cpu or cuda')
    started=time.time()
    data, manifest = load_data(data_dir, dataset_id)
    old, old_results, old_split, audit, pairs = _validated_inputs(data_dir, dataset_id, manifest)
    groups, chosen = build_groups(data, pairs)
    train, test, folds = make_split(data, groups)
    for fit, val in folds:
        if set(groups.iloc[train].iloc[fit]) & set(groups.iloc[train].iloc[val]):
            raise AssertionError('Reviewed group crosses validation fold')
    root = Path(data_dir).resolve() / 'analysis' / dataset_id / 'duplicate_group_sensitivity'
    root.mkdir(parents=True,exist_ok=True)
    out = root / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ')
    out.mkdir(exist_ok=False)
    pd.DataFrame({'observation_id':data.observation_id, 'reviewed_group':groups}).to_csv(out/'group_membership.csv',index=False)
    chosen.to_csv(out/'reviewed_evidence_edges.csv',index=False,encoding='utf-8-sig')
    split = {'dataset_id':dataset_id,'seed':SEED,'train':data.iloc[train].observation_id.tolist(),
             'test':data.iloc[test].observation_id.tolist(),
             'fold_validation':[data.iloc[train].iloc[val].observation_id.tolist() for _,val in folds],
             'method':'GroupShuffleSplit and GroupKFold on original candidate groups plus the reviewed strong-evidence edges; selected after seeing original split.'}
    write_json(out/'split.json',split)
    print(f'Created reviewed groups: {len(chosen)} evidence pairs; train={len(train)}, test={len(test)}',flush=True)
    fixed = _fixed_test_experiment(data,groups,old,old_results,old_split,out)
    print(f'Fixed-test comparison complete; removed {fixed["train_rows_removed_due_to_test_groups"]} training rows.',flush=True)
    model, rq2 = run_rq2(data,train,test,folds,out,device)
    old_test_ids=set(old_split['test']); new_test_ids=set(split['test'])
    result = {'metadata':{'dataset_id':dataset_id,'dataset_observations_sha256':manifest['artifacts']['observations.csv'],
                'old_split_sha256':audit['split_sha256'],'review_sha256':audit['review_csv_sha256'],
                'code_sha256':sha256_file(Path(__file__)),'modeling_code_sha256':sha256_file(Path(__file__).with_name('modeling.py')),
                'new_split_sha256':sha256_file(out/'split.json'),'membership_sha256':sha256_file(out/'group_membership.csv'),
                'new_model_sha256':sha256_file(out/'model.joblib'),'fixed_model_sha256':sha256_file(out/'fixed_test_refit.joblib'),
                'seed':SEED,'reviewed_strong_pairs':len(chosen),'rows':len(data),'train':len(train),'test':len(test),
                'old_new_test_overlap':len(old_test_ids & new_test_ids),'xgboost_device_requested':device,
                'duration_seconds':round(time.time()-started,1)},
              'old_results':{'selected_model':old_results['rq2']['selected_model'],
                             'test':old_results['rq2']['test_selected']},
              'new_split_rq2':rq2,'fixed_test_sensitivity':fixed,
              'limitations':['Reviewed 33 pairs were identified by looking at the original split; results are exploratory.',
                 'Grouping is a risk-control assumption, not verified vehicle identity; groups may have false links or miss duplicates.',
                 'The new random test differs from the old test and overlaps it; differences cannot be attributed solely to duplicate handling.',
                 'A properly independent evaluation requires newly collected or otherwise untouched data and a pre-specified grouping policy.',
                 'No dataset content, existing model, dashboard model, or old experiment files were changed.']}
    write_json(out/'results.json',result)
    return out,result
