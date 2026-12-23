"""Produce EDA, RQ1 and paired RQ2 results on the same reviewed price view."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import time

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from threadpoolctl import threadpool_limits

from car_data.data import sha256_file
from car_data.mileage_median_model import fit_median_model, reviewed_exclusions
from car_data.mileage_rq2_experiment import experiment_model, prediction, score_subgroups, validate_split
from car_data.modeling import FEATURES, load_data, write_json


def price_view(data, manifest, dataset_id, policy_dir):
    """Require both a verified exclusion list and the matching derived CSV."""
    path = Path(policy_dir)
    ids, exclusion_hash = reviewed_exclusions(data, manifest, dataset_id, path)
    policy = json.loads((path / 'manifest.json').read_text(encoding='utf8'))
    view = path / 'observations.csv'
    if sha256_file(view) != policy['artifacts']['observations.csv']:
        raise ValueError('Derived observation CSV hash mismatch')
    observed = pd.read_csv(view, usecols=['observation_id', 'price'], dtype={'observation_id': str})
    retained = data.loc[~data.observation_id.isin(ids)].copy()
    if (len(observed) != policy['retained_rows'] or observed.observation_id.duplicated().any()
            or len(retained) != len(observed)):
        raise ValueError('Derived view count or IDs do not match')
    paired = retained[['observation_id', 'price']].merge(observed, on='observation_id',
                suffixes=('_dataset', '_view'), how='inner', validate='one_to_one')
    if len(paired) != len(retained) or not np.array_equal(paired.price_dataset, paired.price_view):
        raise ValueError('Derived view observations or prices do not match dataset')
    return retained, ids, exclusion_hash, policy['artifacts']['observations.csv']


def summary_eda(frame):
    def number(value):
        return float(value) if pd.notna(value) and np.isfinite(value) else None
    observed = frame.mileage_for_analysis.notna()
    groups = {}
    for field in ('brand', 'fuel', 'transmission', 'body_type'):
        grouped = frame.groupby(field, dropna=False).price.agg(['size', 'median']).sort_values('size', ascending=False)
        groups[field] = [{'group': str(key), 'n': int(row['size']), 'median_price_vnd': float(row['median'])}
                         for key, row in grouped.head(12).iterrows() if row['size'] >= 30]
    return {
        'rows': len(frame), 'mileage_observed': int(observed.sum()),
        'mileage_unavailable': int((~observed).sum()),
        'mileage_estimated_separately': int(frame.mileage_estimated.notna().sum()),
        'median_price_vnd': number(frame.price.median()), 'median_age_years': number(frame.car_age.median()),
        'median_observed_mileage_km': number(frame.loc[observed, 'mileage_for_analysis'].median()),
        'source_counts': {str(k): int(v) for k, v in frame.source.value_counts().items()},
        'brand_top': [{'brand': str(k), 'n': int(v)} for k, v in frame.brand.value_counts().head(10).items()],
        'descriptive_price_groups': groups,
        'mileage_status': {str(k): int(v) for k, v in frame.mileage_status.fillna('unknown').value_counts().items()},
        'note': 'Mileage summary uses eligible observations only; estimates are counted separately.'}


def rq1_ols(train):
    """Fit an exploratory conditional association model on complete mileage."""
    counts = train.brand.value_counts()
    data = train.loc[train.brand.isin(counts[counts >= 300].index) & train.mileage_for_analysis.notna()].copy()
    data['log_price'] = np.log(data.price)
    data['log_mileage'] = np.log1p(data.mileage_for_analysis)
    formula = 'log_price ~ car_age + log_mileage + C(brand) + C(fuel) + C(transmission) + C(body_type) + C(origin)'
    with threadpool_limits(limits=4):
        model = smf.ols(formula, data=data, missing='raise').fit(cov_type='HC3')
        leverage = model.get_influence().hat_matrix_diag
    def coef(name):
        ci = model.conf_int().loc[name]
        values = [float(model.params[name]), float(ci.iloc[0]), float(ci.iloc[1])]
        if not np.isfinite(values).all():
            raise ValueError('Non-finite RQ1 coefficient or confidence interval')
        return {'beta': values[0], 'ci95_beta': values[1:]}
    age = coef('car_age')
    mileage = coef('log_mileage')
    age['association_pct_per_year'] = float(np.expm1(age['beta']) * 100)
    age['ci95_pct'] = [float(np.expm1(v) * 100) for v in age['ci95_beta']]
    mileage['association_pct_10pct_increase_at_60000km'] = float(np.expm1(
        mileage['beta'] * (np.log1p(66000) - np.log1p(60000))) * 100)
    return {'n': int(model.nobs), 'age': age, 'log_mileage': mileage, 'r_squared': float(model.rsquared),
            'near_unit_leverage': int((leverage >= 1 - 1e-10).sum()), 'standard_errors': 'HC3',
            'formula': formula, 'interpretation': 'Conditional association in asking price, not causal effect.'}


def paired_rq2(data, train_ids, test_ids, folds, excluded):
    """Compare both fixed HGB pipelines on the same filtered folds and test."""
    clean_train, clean_test = train_ids - excluded, test_ids - excluded
    if not clean_train or not clean_test:
        raise ValueError('Empty train or test after filtering')
    result = []
    with threadpool_limits(limits=4):
        for number, (fit_ids, val_ids) in enumerate(folds, 1):
            fit = data.loc[data.observation_id.isin(fit_ids - excluded)]
            val = data.loc[data.observation_id.isin(val_ids - excluded)]
            if fit.empty or val.empty:
                raise ValueError('Empty validation fold after filtering')
            row = {'fold': number, 'train_rows': len(fit), 'validation_rows': len(val),
                   'fit_ids_sha256': hashlib.sha256('\n'.join(sorted(fit.observation_id)).encode()).hexdigest(),
                   'validation_ids_sha256': hashlib.sha256('\n'.join(sorted(val.observation_id)).encode()).hexdigest()}
            for label in ('median_mileage', 'no_mileage'):
                model = fit_median_model(fit) if label == 'median_mileage' else experiment_model('hist_gradient_boosting', 'without_mileage', 'cpu').fit(fit[FEATURES], np.log(fit.price))
                row[label] = score_subgroups(val, prediction(model, val))
            result.append(row)
            print(f'RQ2 paired fold {number}/5 complete', flush=True)
        train = data.loc[data.observation_id.isin(clean_train)]
        test = data.loc[data.observation_id.isin(clean_test)]
        scores = {}
        pred_frame = pd.DataFrame({'observation_id': test.observation_id, 'actual_vnd': test.price})
        for label in ('median_mileage', 'no_mileage'):
            model = fit_median_model(train) if label == 'median_mileage' else experiment_model('hist_gradient_boosting', 'without_mileage', 'cpu').fit(train[FEATURES], np.log(train.price))
            pred = prediction(model, test)
            scores[label] = score_subgroups(test, pred)
            pred_frame[label + '_vnd'] = pred
    return {'folds': result, 'cv_mean_mae_million_vnd': {
        label: float(np.mean([r[label]['all']['mae_million_vnd'] for r in result]))
        for label in ('median_mileage', 'no_mileage')}, 'exploratory_test': scores}, pred_frame


def run(data_dir, dataset_id, split_dir, policy_dir, output_root):
    started = time.time()
    code_hash = sha256_file(Path(__file__))
    data, manifest = load_data(data_dir, dataset_id)
    train_ids, test_ids, folds, split_meta = validate_split(data, manifest, Path(split_dir))
    clean, excluded, exclusions_hash, view_hash = price_view(data, manifest, dataset_id, policy_dir)
    train = clean.loc[clean.observation_id.isin(train_ids)]
    eda, rq1 = summary_eda(clean), rq1_ols(train)
    rq2, predictions = paired_rq2(data, train_ids, test_ids, folds, excluded)
    if code_hash != sha256_file(Path(__file__)):
        raise ValueError('Code changed during run')
    root = Path(output_root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    out = root / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ')
    out.mkdir(exist_ok=False)
    predictions.to_csv(out / 'paired_test_predictions.csv', index=False)
    result = {'dataset_id': dataset_id, 'dataset_sha256': manifest['artifacts']['observations.csv'],
              'derived_view_sha256': view_hash, 'exclusions_sha256': exclusions_hash,
              'split_sha256': split_meta['new_split_sha256'], 'membership_sha256': split_meta['membership_sha256'],
              'code_sha256': code_hash, 'modeling_sha256': sha256_file(Path(__file__).with_name('modeling.py')),
              'median_code_sha256': sha256_file(Path(__file__).with_name('mileage_median_model.py')),
              'experiment_code_sha256': sha256_file(Path(__file__).with_name('mileage_rq2_experiment.py')),
              'predictions_sha256': sha256_file(out / 'paired_test_predictions.csv'),
              'python': platform.python_version(), 'train_rows': len(train), 'test_rows': len(test_ids-excluded),
              'excluded_train': len(train_ids & excluded), 'excluded_test': len(test_ids & excluded),
              'eda': eda, 'rq1': rq1, 'rq2': rq2, 'duration_seconds': round(time.time()-started, 1),
              'limitations': ['Derived view is an analysis CSV, not a prepared source dataset.',
                              'Test was previously inspected and duplicate groups informed by prior review; exploratory only.',
                              'Prices are asking prices; price anomalies and duplicate listings may remain.',
                              'Observed mileage may have selection bias; estimated mileage is not used in RQ1.',
                              'OLS and permutation associations do not establish causal effects.']}
    write_json(out / 'results.json', result)
    print(json.dumps(result, ensure_ascii=True, indent=2), flush=True)
    print('OUTPUT_DIR=' + str(out), flush=True)
    return out, result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('data-dir', 'dataset-id', 'split-dir', 'policy-dir', 'output-root'):
        parser.add_argument('--' + arg, required=True)
    args = parser.parse_args()
    run(args.data_dir, args.dataset_id, args.split_dir, args.policy_dir, args.output_root)
