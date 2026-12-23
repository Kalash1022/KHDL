"""Train HGB with native missing mileage on the verified reviewed-price split."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
import platform
import time

import joblib
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from car_data.data import sha256_file
from car_data.filtered_model_comparison import id_hash
from car_data.filtered_research import price_view
from car_data.mileage_rq2_experiment import experiment_model, prediction, score_subgroups, validate_split
from car_data.modeling import FEATURES, load_data, write_json


def fit_native(frame):
    model = experiment_model('hist_gradient_boosting', 'native', 'cpu')
    model.fit(frame[FEATURES], np.log(frame.price))
    return model


def run(data_dir, dataset_id, split_dir, policy_dir, output_root):
    start = time.time()
    scripts = [Path(__file__), Path(__file__).with_name('modeling.py'),
               Path(__file__).with_name('mileage_rq2_experiment.py'),
               Path(__file__).with_name('filtered_research.py'),
               Path(__file__).with_name('filtered_model_comparison.py')]
    code_hashes = {p.name: sha256_file(p) for p in scripts}
    data, manifest = load_data(data_dir, dataset_id)
    train_ids, test_ids, folds, split = validate_split(data, manifest, Path(split_dir))
    clean, excluded, exclusion_hash, view_hash = price_view(data, manifest, dataset_id, policy_dir)
    train = clean.loc[clean.observation_id.isin(train_ids)]
    test = clean.loc[clean.observation_id.isin(test_ids)]
    if len(train) + len(test) != len(clean):
        raise ValueError('Filtered rows do not partition into train and test')
    print(f'Verified: {len(clean)} rows; train={len(train)}, test={len(test)}', flush=True)
    records = []
    with threadpool_limits(limits=4):
        for number, (fit_ids, val_ids) in enumerate(folds, 1):
            fit = data.loc[data.observation_id.isin(fit_ids - excluded)]
            val = data.loc[data.observation_id.isin(val_ids - excluded)]
            if fit.empty or val.empty or set(fit.observation_id) & set(val.observation_id):
                raise ValueError('Invalid fold')
            model = fit_native(fit)
            estimates = prediction(model, val)
            records.append({'fold': number, 'fit_rows': len(fit), 'validation_rows': len(val),
                            'fit_ids_sha256': id_hash(fit.observation_id),
                            'validation_ids_sha256': id_hash(val.observation_id),
                            'scores': score_subgroups(val, estimates)})
            print(f'Fold {number}/{len(folds)} complete', flush=True)
        model = fit_native(train)
        estimates = prediction(model, test)
        scores = score_subgroups(test, estimates)
    if code_hashes != {p.name: sha256_file(p) for p in scripts}:
        raise ValueError('Code changed during run')
    out = Path(output_root).resolve() / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ')
    out.mkdir(parents=True, exist_ok=False)
    model_path = out / 'model.joblib'
    pred_path = out / 'test_predictions.csv'
    joblib.dump(model, model_path, compress=3)
    pd.DataFrame({'observation_id': test.observation_id, 'actual_vnd': test.price,
                  'mileage_missing': test.mileage_for_analysis.isna(),
                  'predicted_vnd': estimates}).to_csv(pred_path, index=False)
    metric_names = ('mae_million_vnd', 'rmse_million_vnd', 'mape_pct', 'mdape_pct')
    cv = {key: float(np.mean([item['scores']['all'][key] for item in records])) for key in metric_names}
    cv['mae_fold_sd'] = float(np.std([item['scores']['all']['mae_million_vnd'] for item in records], ddof=1))
    cv['total_n'] = sum(item['scores']['all']['n'] for item in records)
    result = {'dataset_id': dataset_id, 'dataset_sha256': manifest['artifacts']['observations.csv'],
              'derived_view_sha256': view_hash, 'exclusions_sha256': exclusion_hash,
              'split_sha256': split['new_split_sha256'], 'membership_sha256': split['membership_sha256'],
              'scope_rows': len(clean), 'train_rows': len(train), 'test_rows': len(test),
              'model_sha256': sha256_file(model_path), 'predictions_sha256': sha256_file(pred_path),
              'code_sha256': code_hashes, 'features': FEATURES, 'strategy': 'hgb_native_nan',
              'target': 'log(price)', 'cv': cv, 'cv_folds': records, 'exploratory_test': scores,
              'python': platform.python_version(), 'versions': {v: version(v) for v in ('numpy','pandas','scikit-learn','joblib')},
              'duration_seconds': round(time.time()-start, 2),
              'limitations': ['Previously inspected holdout and duplicate evidence; test results are exploratory.',
                              'Asking prices, not transaction prices.']}
    write_json(out / 'results.json', result)
    print('OUTPUT_DIR=' + str(out), flush=True)
    return out, result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('data-dir', 'dataset-id', 'split-dir', 'policy-dir', 'output-root'):
        parser.add_argument('--' + arg, required=True)
    args = parser.parse_args()
    run(args.data_dir, args.dataset_id, args.split_dir, args.policy_dir, args.output_root)
