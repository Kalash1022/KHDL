"""Exploratory RQ1 diagnostics using the original training data only."""

from __future__ import annotations

import json
import os
import platform
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd
import patsy
import statsmodels.api as sm
import statsmodels.formula.api as smf
from sklearn.model_selection import GroupKFold
from threadpoolctl import threadpool_limits

from car_data.data import sha256_file
from car_data.duplicate_sensitivity import build_groups
from car_data.modeling import candidate_groups, load_data, write_json

CONTROLS = 'log_mileage + C(brand) + C(fuel) + C(transmission) + C(body_type) + C(origin)'
FULL_FORMULA = 'log_price ~ car_age + ' + CONTROLS


def add_age_hinges(frame):
    """Continuous piecewise-linear age model with knots at 5 and 15 years."""
    result = frame.copy()
    result['age_after_5'] = np.maximum(result.car_age - 5, 0)
    result['age_after_15'] = np.maximum(result.car_age - 15, 0)
    return result


def percent_from_slope(beta):
    return float(np.expm1(beta) * 100)


def slope_result(fitted, coefficients):
    """Combine linear coefficients, using their full covariance for the CI."""
    contrast = np.zeros(len(fitted.params))
    for name in coefficients:
        contrast[fitted.model.exog_names.index(name)] += 1
    test = fitted.t_test(contrast)
    beta = float(np.asarray(test.effect).item())
    low, high = np.asarray(test.conf_int()).reshape(-1).tolist()
    return {'beta': beta, 'association_pct': percent_from_slope(beta),
            'confidence_interval_pct': [percent_from_slope(low), percent_from_slope(high)]}


def grouped_cv(x_linear, x_piece, y, groups):
    """Compare fixed models on identical folds; metrics are absolute log errors."""
    folds = []
    for n, (fit, val) in enumerate(GroupKFold(n_splits=5).split(x_linear, y, groups), 1):
        if set(groups[fit]) & set(groups[val]):
            raise ValueError('A candidate group crosses a validation fold')
        entry = {'fold': n, 'train_n': len(fit), 'validation_n': len(val)}
        for name, x in [('linear', x_linear), ('piecewise', x_piece)]:
            coefficients = np.linalg.lstsq(x[fit], y[fit], rcond=None)[0]
            errors = y[val] - x[val] @ coefficients
            entry[name+'_mae_log'] = float(np.abs(errors).mean())
            entry[name+'_rmse_log'] = float(np.sqrt(np.mean(errors**2)))
        folds.append(entry)
    return {'folds':folds,
            'mean_linear_mae_log':float(np.mean([r['linear_mae_log'] for r in folds])),
            'mean_piecewise_mae_log':float(np.mean([r['piecewise_mae_log'] for r in folds])),
            'mean_linear_rmse_log':float(np.mean([r['linear_rmse_log'] for r in folds])),
            'mean_piecewise_rmse_log':float(np.mean([r['piecewise_rmse_log'] for r in folds]))}


def create_figure(age, brands, importance, out):
    cache = out/'.mpl-cache'
    cache.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault('MPLCONFIGDIR', str(cache))
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import pyplot as plt
    fig, axes = plt.subplots(2, 2, figsize=(13, 9))
    fig.suptitle('RQ1: Liên hệ với giá rao và độ quan trọng theo mô hình', fontsize=15)
    axes[0, 0].plot(age.car_age, age.median_log_price, marker='o', markersize=3, color='#167785')
    for x in (5, 15):
        axes[0, 0].axvline(x, color='#b9c7d2', linestyle='--', linewidth=1)
    axes[0, 0].set(title='Log của giá trung vị theo tuổi (chưa điều chỉnh)', xlabel='Tuổi xe (năm)', ylabel='log(trung vị giá tính bằng đồng)')
    axes[0, 1].bar(age.car_age, age['size'], color='#99bfd0')
    axes[0, 1].set(title='Số tin trong tập train theo tuổi xe', xlabel='Tuổi xe (năm)', ylabel='Số tin')
    b = sorted(brands, key=lambda x:x['association_pct'])
    vals = np.array([x['association_pct'] for x in b])
    lows = np.array([x['confidence_interval_pct'][0] for x in b])
    highs = np.array([x['confidence_interval_pct'][1] for x in b])
    axes[1, 0].errorbar(vals, [x['brand'] for x in b], xerr=[vals-lows, highs-vals],
                        fmt='o', capsize=3, color='#245a96')
    axes[1, 0].axvline(0, color='#8899aa', linewidth=1)
    axes[1, 0].set(title='Liên hệ theo hãng (khoảng tin cậy HC3 95%)', xlabel='% chênh lệch cho mỗi năm tuổi')
    values = sorted(importance, key=lambda x:x['mae_increase_million_vnd'])
    labels={'age_mileage':'Tuổi + km','brand_model':'Hãng + dòng','fuel':'Nhiên liệu',
            'transmission':'Hộp số','body_type':'Kiểu dáng','origin':'Xuất xứ'}
    axes[1, 1].barh([labels.get(x['feature'],x['feature']) for x in values],
                    [x['mae_increase_million_vnd'] for x in values], color='#167785')
    axes[1, 1].set(title='Độ quan trọng xáo trộn theo nhóm (mẫu test)', xlabel='MAE tăng thêm (triệu đồng)')
    fig.tight_layout(rect=[0,0,1,.96])
    fig.savefig(out/'rq1_extended.png',dpi=150)
    plt.close(fig)


def run_rq1_review(data_dir, dataset_id):
    data, manifest = load_data(data_dir, dataset_id)
    data_root = Path(data_dir).resolve()
    old = data_root/'analysis'/dataset_id/'modeling'
    results = json.loads((old/'results.json').read_text(encoding='utf8'))
    split = json.loads((old/'split.json').read_text(encoding='utf8'))
    if (results['metadata']['dataset_id'] != dataset_id or
            results['metadata']['dataset_observations_sha256'] != manifest['artifacts']['observations.csv'] or
            sha256_file(old/'split.json') != results['metadata']['split_sha256']):
        raise ValueError('Original dataset or split does not match stored results')
    train_ids, test_ids = set(split['train']), set(split['test'])
    if (len(train_ids) != len(split['train']) or len(test_ids) != len(split['test']) or
            train_ids & test_ids or train_ids | test_ids != set(data.observation_id)):
        raise ValueError('Original split does not partition the dataset')
    review_path = old/'cross_split_72_manual_review.csv'
    review_summary = old/'cross_split_72_manual_review_summary.json'
    if review_path.exists() and review_summary.exists():
        review_meta=json.loads(review_summary.read_text(encoding='utf8'))
        if sha256_file(review_path)!=review_meta['review_csv_sha256'] or sha256_file(old/'split.json')!=review_meta['split_sha256']:
            raise ValueError('Reviewed links do not match the review manifest or split')
        reviews=pd.read_csv(review_path, dtype={'observation_id_a':str,'observation_id_b':str})
        groups, chosen=build_groups(data,reviews)
        group_method=f'original candidate groups plus {len(chosen)} strong-evidence reviewed pairs'
    else:
        groups,_=candidate_groups(data)
        group_method='original conservative candidate groups only'

    train=data.loc[data.observation_id.isin(train_ids)].copy()
    brand_counts=train.brand.value_counts()
    sample=train.loc[train.brand.isin(brand_counts[brand_counts>=300].index) & train.mileage_for_analysis.notna()].copy()
    sample['log_price']=np.log(sample.price)
    sample['log_mileage']=np.log1p(sample.mileage_for_analysis)
    if len(sample)<50:
        raise ValueError('Not enough train observations with age, mileage and common brand')
    # Descriptive medians use all train data, matching the original age chart.
    age=train.groupby('car_age').price.agg(['size','median']).reset_index()
    age=age.loc[(age['size']>=30)&(age.car_age.between(0,25))].copy()
    age['median_log_price']=np.log(age['median'])
    subset=add_age_hinges(sample.loc[sample.car_age.between(0,25)])
    if len(subset)<50 or subset.car_age.nunique()<10:
        raise ValueError('Not enough ages for diagnostics')

    with threadpool_limits(limits=4):
        main=smf.ols(FULL_FORMULA,data=sample).fit(cov_type='HC3')
        stored=results['rq1']
        if len(sample)!=stored['n'] or not np.isclose(main.params['car_age'],stored['beta_age'],rtol=1e-7,atol=1e-7):
            raise ValueError('Reconstructed OLS does not match original RQ1')
        reduced=smf.ols('log_price ~ C(brand) + C(fuel) + C(transmission) + C(body_type) + C(origin)',data=sample).fit()
        combined_delta=float(main.rsquared-reduced.rsquared)

        selected=list(sample.brand.value_counts().head(5).index)
        sample['brand_top']=sample.brand.where(sample.brand.isin(selected),'Other')
        interaction=smf.ols('log_price ~ car_age * C(brand_top) + log_mileage + C(fuel) + C(transmission) + C(body_type) + C(origin)',data=sample).fit(cov_type='HC3')
        brand_result=[]
        reference_brand=sorted(sample.brand_top.unique())[0]
        for brand in selected:
            columns=['car_age']
            if brand!=reference_brand:
                term=f'car_age:C(brand_top)[T.{brand}]'
                if term not in interaction.model.exog_names:
                    raise ValueError(f'Missing interaction coefficient for {brand}')
                columns.append(term)
            brand_result.append({'brand':brand,'n':int((sample.brand_top==brand).sum()),
                                 **slope_result(interaction,columns)})

        y, x = patsy.dmatrices('log_price ~ car_age + age_after_5 + age_after_15 + '+CONTROLS,
                                data=subset,return_type='dataframe')
        linear_x=x.drop(columns=['age_after_5','age_after_15'])
        linear=sm.OLS(y,linear_x).fit(cov_type='HC3')
        piece=sm.OLS(y,x).fit(cov_type='HC3')
        cv=grouped_cv(linear_x.to_numpy(),x.to_numpy(),y.to_numpy().ravel(),groups.loc[subset.index].to_numpy())
        slopes=[]
        for label, cols in [('0–5',['car_age']),('5–15',['car_age','age_after_5']),
                            ('15–25',['car_age','age_after_5','age_after_15'])]:
            slopes.append({'age_interval':label, **slope_result(piece,cols)})

    importance=results['interpretation']['permutation_importance']
    out=data_root/'analysis'/dataset_id/'rq1_extended'
    out.mkdir(parents=True,exist_ok=True)
    age.to_csv(out/'age_median_train.csv',index=False,encoding='utf-8-sig')
    create_figure(age,brand_result,importance,out)
    report={'dataset_id':dataset_id,'dataset_sha256':manifest['artifacts']['observations.csv'],
        'original_split_sha256':sha256_file(old/'split.json'),'original_results_sha256':sha256_file(old/'results.json'),
        'code_sha256':sha256_file(Path(__file__)),'python':platform.python_version(),
        'versions':{'pandas':pd.__version__,'numpy':np.__version__,'statsmodels':version('statsmodels'),'scikit_learn':version('scikit-learn')},
        'train_rows_all':len(train),'ols_rows':len(sample),'description_age_scope':'All original train rows; each age has >=30 listings; ages 0–25.',
        'ols_main':{'beta_age':float(main.params['car_age']), 'association_pct':float(stored['association_pct_per_year']),
                    'confidence_interval_pct':stored['confidence_interval_pct'],'r2':float(main.rsquared),
                    'drop_age_and_mileage_r2':combined_delta,'drop_groups':stored['drop_group_r2'],'brand_slopes':brand_result},
        'nonlinearity':{'rows':len(subset),'age_range':[0,25],'knots':[5,15], 'fold_grouping':group_method,
            'linear_r2_in_sample':float(linear.rsquared),'piecewise_r2_in_sample':float(piece.rsquared),
            'piecewise_slopes':slopes,'group_cross_validation':cv,
            'note':'Exploratory; knots chosen after viewing data. Same rows/controls/folds; metrics are on log prices, not VND. Original test was not used for this comparison.'},
        'model_importance':{'selected_model':results['rq2']['selected_model'],'test_sample_size':results['interpretation']['sample_size'],
                            'permutation_repeats':3,'permutation_importance':importance},
        'limitations':['Cross-sectional asking prices, not vehicle depreciation or causal effects.',
            'Original train data and variable choices were already analyzed; knots are exploratory.',
            'Brands, models, age and mileage are correlated; permutation and OLS drop groups have different definitions and scales.',
            'OLS HC3 addresses heteroscedasticity, not repeated vehicles or sample-selection bias.',
            'Unmatched duplicates can remain; reviewed links for fold grouping were selected after examining the old split.']}
    write_json(out/'rq1_extended.json',report)
    return out,report
