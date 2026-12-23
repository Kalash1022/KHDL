"""Compare fixed price models on the reviewed-price cohort and saved group folds.

The holdout and duplicate evidence have been examined before, so results are
exploratory. Inputs and existing model artifacts are never modified.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
from pathlib import Path
import platform
import time

import joblib
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from car_data.data import sha256_file
from car_data.filtered_research import price_view
from car_data.mileage_rq2_experiment import prediction, score_subgroups, validate_split
from car_data.modeling import FEATURES, MedianBaseline, load_data, make_model, write_json


CONFIGS = ('baseline', 'ridge', 'hist_gradient_boosting', 'xgboost')


def id_hash(values):
    return hashlib.sha256('\n'.join(sorted(values)).encode('utf8')).hexdigest()


def train_predict(kind, train, evaluation, device):
    if kind == 'baseline':
        model = MedianBaseline().fit(train)
        return model, model.predict(evaluation)
    model = make_model(kind, device if kind == 'xgboost' else 'cpu')
    model.fit(train[FEATURES], np.log(train.price))
    # CPU inference keeps the saved GPU-trained model portable on other machines.
    if kind == 'xgboost':
        model.named_steps['model'].set_params(device='cpu')
    return model, prediction(model, evaluation)


def compare_folds(data, folds, excluded, device):
    records = []
    for number, (fit_ids, val_ids) in enumerate(folds, 1):
        fit = data.loc[data.observation_id.isin(fit_ids - excluded)]
        val = data.loc[data.observation_id.isin(val_ids - excluded)]
        if fit.empty or val.empty or set(fit.observation_id) & set(val.observation_id):
            raise ValueError('Invalid empty or overlapping fold')
        for kind in CONFIGS:
            started = time.time()
            model, estimates = train_predict(kind, fit, val, device)
            records.append({'fold': number, 'model': kind, 'fit_rows': len(fit), 'validation_rows': len(val),
                            'fit_ids_sha256': id_hash(fit.observation_id),
                            'validation_ids_sha256': id_hash(val.observation_id),
                            'scores': score_subgroups(val, estimates),
                            'seconds': round(time.time() - started, 2)})
            print(f'Fold {number}/{len(folds)}: {kind} done ({records[-1]["seconds"]}s)', flush=True)
            del model
    return records


def summarize_cv(records):
    summary = {}
    for kind in CONFIGS:
        rows = [r for r in records if r['model'] == kind]
        if not rows:
            raise ValueError('Missing CV result for ' + kind)
        summaries = {}
        for subset in ('all', 'mileage_available', 'mileage_unavailable'):
            scores = [r['scores'][subset] for r in rows if subset in r['scores']]
            if len(scores) != len(rows):
                raise ValueError('Missing subgroup in a fold: ' + subset)
            metric_names = ('mae_million_vnd', 'rmse_million_vnd', 'mape_pct', 'mdape_pct')
            summaries[subset] = {key: float(np.mean([s[key] for s in scores])) for key in metric_names}
            summaries[subset]['mae_fold_sd'] = float(np.std([s['mae_million_vnd'] for s in scores], ddof=1)) if len(scores) > 1 else None
            summaries[subset]['total_n'] = sum(s['n'] for s in scores)
        summary[kind] = summaries
    return summary


def price_band_scores(frame, estimates):
    edges = [(0, 500e6, 'under_500m'), (500e6, 1e9, '500m_to_1b'),
             (1e9, 2e9, '1b_to_2b'), (2e9, float('inf'), '2b_plus')]
    result = {}
    for lower, upper, label in edges:
        mask = (frame.price.to_numpy() >= lower) & (frame.price.to_numpy() < upper)
        if mask.sum() >= 2:
            result[label] = score_subgroups(frame.iloc[np.flatnonzero(mask)], np.asarray(estimates)[mask])['all']
    return result


def run(data_dir, dataset_id, split_dir, policy_dir, output_root, device):
    started = time.time()
    scripts = [Path(__file__), Path(__file__).with_name('modeling.py'),
               Path(__file__).with_name('mileage_rq2_experiment.py'),
               Path(__file__).with_name('filtered_research.py'),
               Path(__file__).with_name('mileage_median_model.py')]
    code_hashes = {p.name: sha256_file(p) for p in scripts}
    data, manifest = load_data(data_dir, dataset_id)
    train_ids, test_ids, folds, split_meta = validate_split(data, manifest, Path(split_dir))
    clean, excluded, exclusion_hash, view_hash = price_view(data, manifest, dataset_id, policy_dir)
    train = clean.loc[clean.observation_id.isin(train_ids)]
    test = clean.loc[clean.observation_id.isin(test_ids)]
    if len(train) + len(test) != len(clean):
        raise ValueError('Filtered rows do not partition into train and test')
    print(f'Verified: {len(clean)} rows; train={len(train)}, test={len(test)}, excluded={len(excluded)}', flush=True)
    root = Path(output_root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    out = root / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ')
    out.mkdir(exist_ok=False)
    with threadpool_limits(limits=4):
        folds_results = compare_folds(data, folds, excluded, device)
        cv_summary = summarize_cv(folds_results)
        chosen = min(CONFIGS, key=lambda k: cv_summary[k]['all']['mae_million_vnd'])
        print(f'Lowest CV mean MAE: {chosen}; fitting all models for exploratory comparison', flush=True)
        predictions = pd.DataFrame({'observation_id': test.observation_id, 'actual_vnd': test.price,
                                    'mileage_missing': test.mileage_for_analysis.isna()})
        test_scores, model_hashes = {}, {}
        for kind in CONFIGS:
            model, pred = train_predict(kind, train, test, device)
            test_scores[kind] = {'subgroups': score_subgroups(test, pred), 'price_bands': price_band_scores(test, pred)}
            predictions[kind + '_vnd'] = pred
            model_path = out / (kind + '.joblib')
            joblib.dump(model, model_path, compress=3)
            model_hashes[kind] = sha256_file(model_path)
            print(f'Test predictions and model saved: {kind}', flush=True)
    if code_hashes != {p.name: sha256_file(p) for p in scripts}:
        raise ValueError('Code changed during run')
    prediction_path = out / 'test_predictions.csv'
    predictions.to_csv(prediction_path, index=False)
    result = {
        'dataset_id': dataset_id, 'dataset_sha256': manifest['artifacts']['observations.csv'],
        'derived_view_sha256': view_hash, 'exclusions_sha256': exclusion_hash,
        'split_sha256': split_meta['new_split_sha256'], 'membership_sha256': split_meta['membership_sha256'],
        'code_sha256': code_hashes, 'model_sha256': model_hashes,
        'test_predictions_sha256': sha256_file(prediction_path),
        'python': platform.python_version(), 'versions': {v: version(v) for v in ('numpy','pandas','scikit-learn','xgboost','joblib')},
        'device_requested_for_xgboost': device, 'prediction_device_for_xgboost': 'cpu',
        'scope_rows': len(clean), 'train_rows': len(train), 'test_rows': len(test),
        'excluded_train': len(train_ids & excluded), 'excluded_test': len(test_ids & excluded),
        'features': FEATURES, 'strategy': 'fixed median + missing indicator for ML; group price median baseline',
        'target': 'log(price) for ML, price for median baseline',
        'cv_selection': 'lowest unweighted mean 5-fold MAE including baseline',
        'cv_summary': cv_summary, 'cv_folds': folds_results, 'lowest_cv_mae': chosen,
        'exploratory_test': test_scores, 'duration_seconds': round(time.time()-started, 2),
        'limitations': ['Test and duplicate-group evidence previously inspected; all test comparisons are exploratory.',
                        '57 reviewed-price exclusions are bound to exact observations; other problematic listings may remain.',
                        'Fixed pipeline and hyperparameters; not evidence of the globally best models.',
                        'Asking prices, not transaction prices; data may contain duplicate listings.']}
    write_json(out / 'results.json', result)
    print('OUTPUT_DIR=' + str(out), flush=True)
    return out, result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('data-dir', 'dataset-id', 'split-dir', 'policy-dir', 'output-root'):
        parser.add_argument('--' + arg, required=True)
    parser.add_argument('--device', choices=('cpu', 'cuda'), default='cpu')
    args = parser.parse_args()
    run(args.data_dir, args.dataset_id, args.split_dir, args.policy_dir, args.output_root, args.device)
