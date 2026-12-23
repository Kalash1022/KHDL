"""Explore RQ1 sensitivity to previously reviewed price exclusions on a fixed train split."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path

import numpy as np
import pandas as pd

from car_data.data import sha256_file
from car_data.mileage_rq1_sensitivity import DEFAULT_DATASET, DEFAULT_SPLIT, fit_models, validate_split
from car_data.modeling import load_data, write_json


def validate_price_exclusions(data, manifest, dataset_id, policy_dir):
    policy = json.loads((policy_dir / 'manifest.json').read_text(encoding='utf-8'))
    exclusions_file = policy_dir / 'exclusions.csv'
    if (policy['dataset_id'] != dataset_id or
            policy['observations_sha256'] != manifest['artifacts']['observations.csv'] or
            policy['artifacts']['exclusions.csv'] != sha256_file(exclusions_file)):
        raise ValueError('Price exclusions do not match dataset or manifest')
    exclusions = pd.read_csv(exclusions_file, dtype={'observation_id': str})
    ids = set(exclusions.observation_id)
    if (len(ids) != len(exclusions) or len(ids) != policy['excluded_rows'] or
            not ids <= set(data.observation_id)):
        raise ValueError('Invalid reviewed exclusion observation IDs')
    return ids


def require_fixed_brand_set(train, reduced_train):
    counts_before, counts_after = train.brand.value_counts(), reduced_train.brand.value_counts()
    brands_before = set(counts_before[counts_before >= 300].index)
    brands_after = set(counts_after[counts_after >= 300].index)
    if brands_before != brands_after:
        raise ValueError('Brand threshold changed; freeze the original brand list before proceeding')
    return brands_before


def main():
    dataset_id = DEFAULT_DATASET
    base = Path('data').resolve() / 'analysis' / dataset_id
    data, manifest = load_data('data', dataset_id)
    split_dir = base / 'duplicate_group_sensitivity' / DEFAULT_SPLIT
    train, split_meta = validate_split(data, manifest, dataset_id, split_dir)
    policy_dir = base / 'price_policy_versions' / 'price-policy-v1-29aa9dcabe7fe87e'
    exclusions_file = policy_dir / 'exclusions.csv'
    ids = validate_price_exclusions(data, manifest, dataset_id, policy_dir)
    excluded_train = train.loc[train.observation_id.isin(ids)].copy()
    reduced_train = train.loc[~train.observation_id.isin(ids)].copy()
    brands_before = require_fixed_brand_set(train, reduced_train)
    print(f'Comparing RQ1 on the same train split: {len(excluded_train)} reviewed price exclusions.', flush=True)
    before, _, full_before, complete_before = fit_models(train)
    after, _, full_after, complete_after = fit_models(reduced_train)
    comparison = before.merge(after, on='model', suffixes=('_before', '_after'), validate='one_to_one')
    comparison['delta_association_percentage_points'] = comparison.association_pct_after - comparison.association_pct_before
    comparison['excluded_from_ols'] = comparison.n_before - comparison.n_after
    if not np.isfinite(comparison.delta_association_percentage_points).all():
        raise ValueError('Nonfinite difference in sensitivity results')
    root = base / 'mileage_plan_experiments' / 'rq1_price_sensitivity'
    root.mkdir(parents=True, exist_ok=True)
    out = root / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ')
    out.mkdir(exist_ok=False)
    comparison.to_csv(out / 'ols_price_exclusion_comparison.csv', index=False, encoding='utf-8-sig')
    excluded_train[['observation_id', 'mileage_for_analysis', 'brand']].to_csv(
        out / 'excluded_train_ids.csv', index=False, encoding='utf-8-sig')
    write_json(out / 'summary.json', {
        'dataset_id': dataset_id, 'dataset_sha256': manifest['artifacts']['observations.csv'],
        'split_sha256': split_meta['new_split_sha256'], 'exclusions_sha256': sha256_file(exclusions_file),
        'rq1_code_sha256': sha256_file(Path(__file__).with_name('mileage_rq1_sensitivity.py')),
        'code_sha256': sha256_file(Path(__file__)),
        'excluded_all': len(ids), 'excluded_train': len(excluded_train),
        'excluded_train_with_eligible_mileage': int(excluded_train.mileage_for_analysis.notna().sum()),
        'brand_set_fixed': True, 'n_brands': len(brands_before),
        'full_before': full_before, 'full_after': full_after,
        'complete_before': complete_before, 'complete_after': complete_after,
        'comparison': comparison.to_dict(orient='records'),
        'limitations': ['Previously reviewed exclusions and split were selected after inspecting the data.',
                        'Price anomalies can remain; the exclusions are a provisional reviewed subset.',
                        'No test metrics, model selection, causal effect or evidence of generalization are inferred.']})
    print(f'Saved price-exclusion sensitivity: {out}', flush=True)


if __name__ == '__main__':
    main()
