"""Compute price-scale PDP for saved reviewed-cohort HGB models.

Run with the project's Python environment; only verified training observations
form the reference populations. No fitting or test-set selection is performed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time

import joblib
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits


def digest(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project-root', required=True, help='Root of a KHDL checkout containing reports and car_data')
    p.add_argument('--data-dir', required=True)
    p.add_argument('--output-dir', default=str(Path(__file__).resolve().parent))
    args = p.parse_args()
    project = Path(args.project_root).resolve()
    data_dir = Path(args.data_dir).resolve()
    out = Path(args.output_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(project))
    os.environ.setdefault('MPLCONFIGDIR',str(out/'.mplconfig'))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from car_data.dashboard import _filtered_research_report, _filtered_model_comparison_report, _filtered_hgb_nan_report
    from car_data.filtered_research import price_view
    from car_data.mileage_rq2_experiment import validate_split
    from car_data.modeling import FEATURES, load_data

    dataset = 'used-cars-v1-cefc90b244c173b6'
    split_dir = data_dir/'analysis'/dataset/'duplicate_group_sensitivity'/'20261220T151559_563401Z'
    policy_dir = data_dir/'analysis'/dataset/'price_policy_versions'/'price-policy-v1-29aa9dcabe7fe87e'
    research = _filtered_research_report(data_dir,dataset,project/'reports'/'filtered_research')
    comparison = _filtered_model_comparison_report(data_dir,dataset,research,project/'reports'/'filtered_model_comparison')
    native = _filtered_hgb_nan_report(data_dir,dataset,research,comparison,project/'reports'/'filtered_hgb_nan')
    if not (research and comparison and native): raise ValueError('Dataset, split, results or model hashes do not match')
    if (comparison['run_id'] != '20261222T150612_293292Z' or native['run_id'] != '20261223T042812_051826Z'):
        raise ValueError('Unexpected model version; report requires the pinned runs')
    data,manifest=load_data(data_dir,dataset)
    train_ids,test_ids,folds,split=validate_split(data,manifest,split_dir)
    clean,excluded,exclusion_hash,view_hash=price_view(data,manifest,dataset,policy_dir)
    train=clean.loc[clean.observation_id.isin(train_ids)].copy()
    if len(clean)!=48607 or len(train)!=38879 or len(train)+len(clean.loc[clean.observation_id.isin(test_ids)])!=len(clean):
        raise ValueError('Unexpected dataset or split count')
    observed=train.loc[train.mileage_for_analysis.notna()].copy()
    if len(observed)!=32635: raise ValueError('Unexpected observed mileage count')
    roots={'Trung vị + cờ thiếu':project/'reports/filtered_model_comparison'/comparison['run_id']/'hist_gradient_boosting.joblib',
           'Giữ NaN':project/'reports/filtered_hgb_nan'/native['run_id']/'model.joblib'}
    models={name:joblib.load(path) for name,path in roots.items()}
    quantiles=np.linspace(.05,.95,13)
    grids={'car_age':np.unique(np.quantile(train.car_age,quantiles).round().astype(int)).tolist(),
           'mileage_for_analysis':np.unique(np.rint(np.quantile(observed.mileage_for_analysis,quantiles)/1000).astype(int)*1000).tolist()}
    records=[]
    start=time.time()
    with threadpool_limits(limits=4):
        for feature,pop in [('car_age',train),('mileage_for_analysis',observed)]:
            for value in grids[feature]:
                sums={name:0.0 for name in models}; count=0
                for begin in range(0,len(pop),2500):
                    batch=pop.iloc[begin:begin+2500][FEATURES].copy()
                    batch[feature]=float(value)
                    for name,model in models.items():
                        predictions=np.exp(np.clip(model.predict(batch),0,30))
                        if not np.isfinite(predictions).all(): raise ValueError('Non-finite predictions')
                        sums[name]+=float(predictions.sum())
                    count+=len(batch)
                for name in models:
                    records.append({'feature':feature,'value':int(value),'model':name,'population_n':count,
                                    'mean_price_vnd':sums[name]/count})
                print(f'{feature} = {value}: {count} rows complete ({time.time()-start:.1f}s)',flush=True)
    result=pd.DataFrame(records)
    csv=out/'pdp_48607.csv';result.to_csv(csv,index=False,lineterminator='\n')
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    fig,axes=plt.subplots(1,2,figsize=(10,3.8))
    colors={'Trung vị + cờ thiếu':'#B4121B','Giữ NaN':'#127E8C'}
    for ax,feature,title,xlabel in [(axes[0],'car_age','Theo tuổi xe','Tuổi xe (năm)'),
                                    (axes[1],'mileage_for_analysis','Theo kilomet quan sát','Kilomet (nghìn km)')]:
        for name in models:
            values=result[(result.feature==feature)&(result.model==name)]
            x=values.value/1000 if feature=='mileage_for_analysis' else values.value
            ax.plot(x,values.mean_price_vnd/1e6,marker='o',markersize=3,linewidth=1.8,label=name,color=colors[name])
        ax.set_title(title);ax.set_xlabel(xlabel);ax.set_ylabel('Giá dự đoán TB (triệu đồng)');ax.grid(alpha=.18)
        ax.legend(frameon=False,fontsize=8)
    fig.tight_layout()
    (out/'figures').mkdir(exist_ok=True)
    fig.savefig(out/'figures/pdp_hgb_48607.pdf',bbox_inches='tight')
    fig.savefig(out/'figures/pdp_hgb_48607.png',dpi=180,bbox_inches='tight');plt.close(fig)
    info={'dataset_id':dataset,'dataset_sha256':manifest['artifacts']['observations.csv'],
          'derived_view_sha256':view_hash,'exclusions_sha256':exclusion_hash,
          'split_sha256':split['new_split_sha256'],'membership_sha256':split['membership_sha256'],
          'scope_rows':len(clean),'train_rows':len(train),'test_used':False,
          'age_background_n':len(train),'mileage_background_n':len(observed),
          'grid_quantile_range':[0.05,0.95],'grids':grids,
          'model_sha256':{name:digest(path) for name,path in roots.items()},
          'pdp_csv_sha256':digest(csv),'figure_pdf_sha256':digest(out/'figures/pdp_hgb_48607.pdf'),
          'figure_png_sha256':digest(out/'figures/pdp_hgb_48607.png'),
          'scale':'Arithmetic mean of exp(clipped predicted log asking price), VND',
          'method':'Brute force PDP; fixed train backgrounds; km PDP observed only; per-run imputation retained',
          'limitations':['In-sample descriptive model behavior, not independent validation or causal effect.',
                         'Interventions can create implausible age-mileage combinations.',
                         'Both models use different numeric preprocessing pipelines.']}
    (out/'pdp_manifest.json').write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('PDP_OUTPUT='+str(csv),flush=True)


if __name__=='__main__':main()
