"""Fit a mileage-aware median-imputation model without replacing existing models."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from importlib.metadata import version
import json
from pathlib import Path
import time

import joblib
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from car_data.data import sha256_file
from car_data.modeling import FEATURES, load_data, make_model, write_json
from car_data.mileage_rq2_experiment import prediction, score_subgroups, validate_split


def reviewed_exclusions(data, manifest, dataset_id, policy_dir):
    """Validate provenance and exact observation identity before excluding rows."""
    policy_dir = Path(policy_dir)
    policy = json.loads((policy_dir / 'manifest.json').read_text(encoding='utf8'))
    path = policy_dir / 'exclusions.csv'
    if (policy['dataset_id'] != dataset_id or
            policy['observations_sha256'] != manifest['artifacts']['observations.csv'] or
            policy['artifacts']['exclusions.csv'] != sha256_file(path)):
        raise ValueError('Price policy dataset or exclusion hash mismatch')
    excluded = pd.read_csv(path, dtype={'observation_id': str, 'source': str, 'listing_id': str,
                                       'url': str, 'price_vnd': str})
    if excluded.observation_id.duplicated().any() or len(excluded) != policy['excluded_rows']:
        raise ValueError('Price policy exclusions contain duplicate IDs or incorrect row count')
    source = data.set_index('observation_id')
    if not set(excluded.observation_id) <= set(source.index):
        raise ValueError('Price exclusion is not present in the dataset')
    for row in excluded.itertuples(index=False):
        original = source.loc[row.observation_id]
        if (str(original.source) != row.source or str(original.listing_id) != row.listing_id or
                str(original.url) != row.url or float(original.price) != float(row.price_vnd) or
                row.decision != 'proposed_exclude'):
            raise ValueError('Price exclusion identity, price or decision mismatch')
    return set(excluded.observation_id), sha256_file(path)


def fit_median_model(frame):
    """Learn missing-value median exclusively from the supplied training rows."""
    if frame.mileage_for_analysis.notna().sum() == 0:
        raise ValueError('Training sample has no usable mileage to estimate a median')
    model = make_model('hist_gradient_boosting')
    model.fit(frame[FEATURES], np.log(frame.price))
    return model


def train_median(data_dir, dataset_id, split_dir, policy_dir):
    started = time.time()
    script_hash = sha256_file(Path(__file__))
    data, manifest = load_data(data_dir, dataset_id)
    train_ids, test_ids, folds, split_meta = validate_split(data, manifest, Path(split_dir))
    excluded, excluded_hash = reviewed_exclusions(data, manifest, dataset_id, policy_dir)
    train = data.loc[data.observation_id.isin(train_ids - excluded)].copy()
    test = data.loc[data.observation_id.isin(test_ids - excluded)].copy()
    scores = []
    with threadpool_limits(limits=4):
        for number, (fit_ids, val_ids) in enumerate(folds, 1):
            fit = data.loc[data.observation_id.isin(fit_ids - excluded)]
            validation = data.loc[data.observation_id.isin(val_ids - excluded)]
            if fit.empty or validation.empty:
                raise ValueError('A fold is empty after price exclusions')
            model = fit_median_model(fit)
            scores.append({'fold': number, 'train_rows': len(fit),
                           'train_mileage_median': float(fit.mileage_for_analysis.median()),
                           'validation': score_subgroups(validation, prediction(model, validation))})
            print(f'Fold {number}/5 complete', flush=True)
        model = fit_median_model(train)
        pred = prediction(model, test)
    if sha256_file(Path(__file__)) != script_hash:
        raise RuntimeError('Training script changed during execution')
    output_root = Path(data_dir).resolve() / 'analysis' / dataset_id / 'mileage_median_models'
    output_root.mkdir(parents=True, exist_ok=True)
    output = output_root / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ')
    output.mkdir(exist_ok=False)
    model_path = output / 'model.joblib'
    joblib.dump(model, model_path, compress=3)
    pd.DataFrame({'observation_id': test.observation_id, 'actual_vnd': test.price,
                  'predicted_vnd': pred, 'mileage_missing': test.mileage_for_analysis.isna()}).to_csv(
                      output / 'test_predictions.csv', index=False)
    imputer = model.named_steps['prepare'].named_transformers_['numbers'].named_steps['impute']
    result = {
        'dataset_id': dataset_id, 'dataset_sha256': manifest['artifacts']['observations.csv'],
        'split_sha256': split_meta['new_split_sha256'], 'membership_sha256': split_meta['membership_sha256'],
        'price_exclusions_sha256': excluded_hash, 'script_sha256': script_hash,
        'modeling_code_sha256': sha256_file(Path(__file__).with_name('modeling.py')),
        'model_sha256': sha256_file(model_path),
        'predictions_sha256': sha256_file(output / 'test_predictions.csv'),
        'versions': {name: version(name) for name in ('numpy', 'pandas', 'scikit-learn')},
        'train_rows': len(train), 'test_rows': len(test),
        'excluded_train': len(train_ids & excluded), 'excluded_test': len(test_ids & excluded),
        'strategy': 'HistGradientBoosting, train median and missing indicator; log(price)',
        'training_mileage_median_km': float(imputer.statistics_[1]),
        'cv_folds': scores,
        'cv_mean_mae_million_vnd': float(np.mean([r['validation']['all']['mae_million_vnd'] for r in scores])),
        'exploratory_test': score_subgroups(test, pred), 'duration_seconds': round(time.time()-started, 1),
        'limitations': ['The test and reviewed groups were previously inspected; test results are exploratory.',
                        'Flagged mileage is not necessarily missing in the original source.',
                        'Remaining suspicious prices and duplicate listings have not all been verified.',
                        'Price is an asking price, not a transaction price.',
                        'This model is separate and does not replace the dashboard model.'],
        'output_dir': str(output)}
    write_json(output / 'results.json', result)
    print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
    return output, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir', required=True)
    parser.add_argument('--dataset-id', required=True)
    parser.add_argument('--split-dir', required=True)
    parser.add_argument('--price-policy-dir', required=True)
    args = parser.parse_args()
    train_median(args.data_dir, args.dataset_id, args.split_dir, args.price_policy_dir)


if __name__ == '__main__':
    main()
