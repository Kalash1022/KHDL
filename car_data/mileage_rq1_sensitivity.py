"""Reproduce exploratory mileage-missingness comparisons without changing prior results."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from threadpoolctl import threadpool_limits

from car_data.data import sha256_file
from car_data.modeling import load_data, write_json


DEFAULT_DATASET = 'used-cars-v1-cefc90b244c173b6'
DEFAULT_SPLIT = '20261220T151559_563401Z'
CONTROLS = 'C(brand) + C(fuel) + C(transmission) + C(body_type) + C(origin)'


def validate_split(data, manifest, dataset_id, split_dir):
    """Check the historical reviewed-group split and its dataset fingerprint."""
    split_file = split_dir / 'split.json'
    results = json.loads((split_dir / 'results.json').read_text(encoding='utf-8'))
    meta = results['metadata']
    if meta['dataset_id'] != dataset_id or meta['dataset_observations_sha256'] != manifest['artifacts']['observations.csv']:
        raise ValueError('Saved experiment references a different dataset')
    if sha256_file(split_file) != meta['new_split_sha256']:
        raise ValueError('Saved split does not match experiment SHA-256')
    split = json.loads(split_file.read_text(encoding='utf-8'))
    train, test = set(split['train']), set(split['test'])
    if (split['dataset_id'] != dataset_id or len(train) != len(split['train']) or
            len(test) != len(split['test']) or train & test or
            train | test != set(data.observation_id)):
        raise ValueError('The split is not a partition of the loaded dataset')
    return data.loc[data.observation_id.isin(train)].copy(), meta


def describe_mileage(data):
    """Return descriptives; missing analysis mileage does not imply missing raw mileage."""
    frame = data.copy()
    frame['analysis_mileage_group'] = np.where(frame.mileage_for_analysis.notna(), 'eligible', 'not_eligible')
    group = (frame.groupby('analysis_mileage_group', dropna=False)
             .agg(n=('observation_id', 'size'), median_age=('car_age', 'median'),
                  median_price_vnd=('price', 'median')).reset_index())
    group['percent_of_dataset'] = group.n / len(frame) * 100
    source = (frame.groupby(['source', 'analysis_mileage_group'], dropna=False)
              .agg(n=('observation_id', 'size'), median_age=('car_age', 'median'),
                   median_price_vnd=('price', 'median')).reset_index())
    source['percent_within_source'] = source.n / source.groupby('source').n.transform('sum') * 100
    status = (frame.groupby(['mileage_status', 'analysis_mileage_group'], dropna=False)
              .size().rename('n').reset_index())
    young = frame.loc[(frame.mileage_status == 'zero_unverified') & frame.car_age.between(0, 1)]
    young_source = young.groupby('source').size().rename('n').reset_index()
    return group, source, status, young_source


def fit_models(train):
    """Compare four formulas on explicitly defined samples and return HC3 CIs."""
    counts = train.brand.value_counts()
    full = train.loc[train.brand.isin(counts[counts >= 300].index)].copy()
    full['log_price'] = np.log(full.price)
    full['km_missing'] = full.mileage_for_analysis.isna().astype(int)
    # A zero on the log scale is a sensitivity-model placeholder, never an observed odometer reading.
    full['log_mileage'] = np.log1p(full.mileage_for_analysis).fillna(0)
    complete = full.loc[full.mileage_for_analysis.notna()].copy()
    controls = ['log_price', 'car_age', 'brand', 'fuel', 'transmission', 'body_type', 'origin']
    # Explicit common rows prevent formulas from silently changing samples via dropna.
    full = full.dropna(subset=controls).copy()
    complete = complete.dropna(subset=controls + ['log_mileage']).copy()
    specifications = [
        ('complete_with_mileage', complete, 'car_age + log_mileage'),
        ('complete_without_mileage', complete, 'car_age'),
        ('full_without_mileage', full, 'car_age'),
        ('full_mileage_missing_indicator', full, 'car_age + log_mileage + km_missing'),
    ]
    rows, high_leverage = [], []
    with threadpool_limits(limits=4):
        for name, sample, terms in specifications:
            model = smf.ols('log_price ~ ' + terms + ' + ' + CONTROLS, data=sample, missing='raise').fit(cov_type='HC3')
            if int(model.nobs) != len(sample):
                raise ValueError('OLS silently changed the predetermined sample')
            beta = float(model.params['car_age'])
            low, high = map(float, model.conf_int().loc['car_age'])
            if not np.isfinite([beta, low, high]).all():
                raise ValueError('Age coefficient or HC3 confidence interval is not finite')
            leverage = model.get_influence().hat_matrix_diag
            near_unit = leverage >= 1 - 1e-10
            for pos in np.flatnonzero(near_unit):
                row = sample.iloc[pos]
                diagnostic = {'model': name, 'observation_id': row.observation_id,
                              'source': row.source, 'leverage': float(leverage[pos])}
                for col in ['brand', 'fuel', 'transmission', 'body_type', 'origin']:
                    diagnostic[col] = row[col]
                    diagnostic[col + '_level_n'] = int(sample[col].eq(row[col]).sum())
                high_leverage.append(diagnostic)
            # This is a numerical diagnostic, not a replacement for the main sample.
            # Saturated rare levels can give leverage exactly 1 and make HC3 unstable.
            kept = sample.iloc[np.flatnonzero(~near_unit)]
            if len(kept) <= model.df_model + 2:
                raise ValueError('Too few rows after excluding near-unit leverage observations for the diagnostic')
            refit = smf.ols('log_price ~ ' + terms + ' + ' + CONTROLS, data=kept, missing='raise').fit(cov_type='HC3')
            refit_low, refit_high = map(float, refit.conf_int().loc['car_age'])
            if not np.isfinite([refit.params['car_age'], refit_low, refit_high]).all():
                raise ValueError('Leverage diagnostic produced nonfinite HC3 results')
            rows.append({'model': name, 'n': int(model.nobs), 'beta_age': beta,
                         'ci_beta_lower': low, 'ci_beta_upper': high,
                         'association_pct': float(np.expm1(beta) * 100),
                         'ci_pct_lower': float(np.expm1(low) * 100),
                         'ci_pct_upper': float(np.expm1(high) * 100),
                         'r_squared': float(model.rsquared),
                         'n_near_unit_leverage': int(near_unit.sum()),
                         'diagnostic_excluded_n': int(near_unit.sum()),
                         'diagnostic_remaining_near_unit': int(np.count_nonzero(refit.get_influence().hat_matrix_diag >= 1 - 1e-10)),
                         'diagnostic_beta_age': float(refit.params['car_age']),
                         'diagnostic_ci_beta_lower': refit_low, 'diagnostic_ci_beta_upper': refit_high})
    return pd.DataFrame(rows), pd.DataFrame(high_leverage), len(full), len(complete)


def run(data_dir, dataset_id, split_run):
    data, manifest = load_data(data_dir, dataset_id)
    base = Path(data_dir).resolve() / 'analysis' / dataset_id
    split_dir = base / 'duplicate_group_sensitivity' / split_run
    train, meta = validate_split(data, manifest, dataset_id, split_dir)
    group, source, status, young_source = describe_mileage(data)
    print(f'Fitting exploratory RQ1 models on {len(train)} train listings.', flush=True)
    models, leverage, full_n, complete_n = fit_models(train)
    root = base / 'mileage_plan_experiments' / 'rq1'
    root.mkdir(parents=True, exist_ok=True)
    out = root / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ')
    out.mkdir(exist_ok=False)
    for name, frame in [('ols_comparison.csv', models), ('near_unit_leverage_diagnostic.csv', leverage), ('mileage_groups.csv', group),
                        ('mileage_groups_by_source.csv', source), ('mileage_status.csv', status),
                        ('zero_unverified_young_by_source.csv', young_source)]:
        frame.to_csv(out / name, index=False, encoding='utf-8-sig')
    summary = {
        'dataset_id': dataset_id,
        'dataset_sha256': manifest['artifacts']['observations.csv'],
        'split_run': split_run,
        'split_sha256': meta['new_split_sha256'],
        'code_sha256': sha256_file(Path(__file__)),
        'dataset_rows_used_for_descriptives': len(data), 'train_rows': len(train),
        'train_rows_common_brand_full': full_n, 'train_rows_common_brand_eligible_mileage': complete_n,
        'zero_unverified_age_0_1': int(young_source.n.sum()),
        'ols_comparison': models.to_dict(orient='records'),
        'method': 'Common brands have at least 300 listings in the complete training split. All formulas use identical categorical controls; the first pair uses identical rows, as does the second pair. OLS intervals use HC3. For numerical diagnosis only, each model is also refit after removing rows with leverage >= 1 - 1e-10; categories are never merged.',
        'limitations': [
            'Price is an asking price and age associations are conditional associations, not causal effects or vehicle depreciation.',
            'Ineligible analysis mileage combines missing, unverified and flagged source values; it is not equivalent to absent source mileage.',
            'Zero for missing log mileage is a mathematical placeholder in the indicator model, not an imputed actual mileage.',
            'The reviewed split was selected after examining an earlier test; it is exploratory and differs from the original RQ1 split.',
            'Some category combinations have near-unit leverage; HC3 intervals can be unstable and do not address duplicates or selection bias.',
            'Source, age and price comparisons are descriptive and do not establish the mechanism for missing mileage.'
        ]}
    write_json(out / 'summary.json', summary)
    print(f'Saved exploratory RQ1 results: {out}', flush=True)
    return out, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir', default='data')
    parser.add_argument('--dataset-id', default=DEFAULT_DATASET)
    parser.add_argument('--split-run', default=DEFAULT_SPLIT)
    args = parser.parse_args()
    run(args.data_dir, args.dataset_id, args.split_run)


if __name__ == '__main__':
    main()
