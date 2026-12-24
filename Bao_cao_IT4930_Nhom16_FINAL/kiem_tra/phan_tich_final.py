"""Reproducible read-only analysis of the previously reviewed cohort.

Outputs only to --output; never trains/selects on the already inspected test.
"""
from __future__ import annotations
import argparse, hashlib, json, os, sys, traceback, platform
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

parser=argparse.ArgumentParser()
parser.add_argument('--project-root', type=Path, required=True)
parser.add_argument('--data-dir', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args=parser.parse_args()
root=args.project_root.resolve(); datadir=args.data_dir.resolve(); out=args.output.resolve()
if out == datadir or datadir in out.parents or out == root or root in out.parents:
    raise ValueError('Output must be separate from project and data')
out.mkdir(parents=True, exist_ok=True)
(out/'ket_qua').mkdir(exist_ok=True); (out/'hinh').mkdir(exist_ok=True)
os.environ.setdefault('MPLCONFIGDIR',str(out/'mpl-cache'))
sys.path.insert(0,str(root))
import joblib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from threadpoolctl import threadpool_limits
from car_data.modeling import load_data, FEATURES, MedianBaseline, make_model
from car_data.filtered_research import price_view
from car_data.mileage_rq2_experiment import validate_split, experiment_model
from car_data.data import sha256_file

DS='used-cars-v1-cefc90b244c173b6'
analysis=datadir/'analysis'/DS
sp=analysis/'duplicate_group_sensitivity/20261220T151559_563401Z'
policy=analysis/'price_policy_versions/price-policy-v1-29aa9dcabe7fe87e'
rp=root/'reports'
research=rp/'filtered_research/20261221T144206_599471Z'
comp=rp/'filtered_model_comparison/20261222T150612_293292Z'
native=rp/'filtered_hgb_nan/20261223T042812_051826Z'
def readjson(p): return json.loads(p.read_text(encoding='utf-8'))
def csv(df,name): df.to_csv(out/'ket_qua'/name,index=False,encoding='utf-8-sig')
def dump(obj,name):
    (out/'ket_qua'/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False,default=str)+'\n',encoding='utf-8')
def sha_ids(ids): return hashlib.sha256('\n'.join(sorted(ids)).encode()).hexdigest()
def figure(name):
    plt.tight_layout(); plt.savefig(out/'hinh'/(name+'.pdf'),bbox_inches='tight'); plt.savefig(out/'hinh'/(name+'.png'),dpi=170,bbox_inches='tight'); plt.close()
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':12})

print('Loading and verifying source dataset, price view and group split.',flush=True)
data,manifest=load_data(datadir,DS)
trainids,testids,folds,splitmeta=validate_split(data,manifest,sp)
clean,excluded,ex_hash,view_hash=price_view(data,manifest,DS,policy)
train=clean[clean.observation_id.isin(trainids)].copy()
test=clean[clean.observation_id.isin(testids)].copy()
rr,cc,nn=readjson(research/'results.json'),readjson(comp/'results.json'),readjson(native/'results.json')
for key in ['dataset_sha256','derived_view_sha256','exclusions_sha256','split_sha256','membership_sha256']:
    assert rr[key]==cc[key]==nn[key],key
for name,expected in cc['code_sha256'].items():
    assert sha256_file(root/'car_data'/name)==expected, name
for name,key in [('filtered_research.py','code_sha256'),('modeling.py','modeling_sha256'),('mileage_median_model.py','median_code_sha256'),('mileage_rq2_experiment.py','experiment_code_sha256')]:
    assert sha256_file(root/'car_data'/name)==rr[key],name
assert rr['dataset_sha256']==manifest['artifacts']['observations.csv'] and rr['derived_view_sha256']==view_hash and rr['exclusions_sha256']==ex_hash
for p,r,key in [(comp/'test_predictions.csv',cc,'test_predictions_sha256'),(native/'test_predictions.csv',nn,'predictions_sha256'),(research/'paired_test_predictions.csv',rr,'predictions_sha256'),(comp/'baseline.joblib',cc,None)]:
    expected=r[key] if key else cc['model_sha256']['baseline']
    assert sha256_file(p)==expected,str(p)
assert (len(data),len(clean),len(excluded),len(train),len(test))==(48664,48607,57,38879,9728)
audit=[]
for i,(fitids,valids) in enumerate(folds,1):
    fitids=fitids-excluded; valids=valids-excluded
    rows=[x for x in cc['cv_folds'] if x['fold']==i]
    rows += [next(x for x in rr['rq2']['folds'] if x['fold']==i),next(x for x in nn['cv_folds'] if x['fold']==i)]
    for x in rows:
        assert x['fit_ids_sha256']==sha_ids(fitids) and x['validation_ids_sha256']==sha_ids(valids)
    audit.append({'fold':i,'n_fit':len(fitids),'n_validation':len(valids),'fit_sha256':sha_ids(fitids),'validation_sha256':sha_ids(valids),'all_saved_hashes_match':True})
csv(pd.DataFrame(audit),'kiem_tra_fold.csv')
# Audit actual group intersections and exact validation coverage after exclusions.
membership=pd.read_csv(sp/'group_membership.csv',dtype=str).set_index('observation_id').reviewed_group
clean_train=trainids-excluded; clean_test=testids-excluded
assert len(clean_train & clean_test)==0
audit_direct=[{'split':'train_test','fit_n':len(clean_train),'validation_n':len(clean_test),'id_overlap':len(clean_train & clean_test),'group_overlap':len(set(membership.loc[list(clean_train)]) & set(membership.loc[list(clean_test)]))}]
validation_counts={}
for i,(fi,va) in enumerate(folds,1):
    fi=fi-excluded; va=va-excluded
    for ident in va: validation_counts[ident]=validation_counts.get(ident,0)+1
    audit_direct.append({'split':f'fold_{i}','fit_n':len(fi),'validation_n':len(va),'id_overlap':len(fi & va),'group_overlap':len(set(membership.loc[list(fi)]) & set(membership.loc[list(va)]))})
assert set(validation_counts)==clean_train and all(v==1 for v in validation_counts.values())
assert all(x['id_overlap']==0 and x['group_overlap']==0 for x in audit_direct)
csv(pd.DataFrame(audit_direct),'kiem_tra_giao_nhom_truc_tiep.csv')

# Original fit code verifies membership disjoint for both train/test and each fold.
regular=make_model('hist_gradient_boosting'); without=experiment_model('hist_gradient_boosting','without_mileage','cpu'); keepnan=experiment_model('hist_gradient_boosting','native','cpu')
assert regular.named_steps['model'].get_params()==without.named_steps['model'].get_params()==keepnan.named_steps['model'].get_params()
assert regular.named_steps['prepare'].transformers[0][2]==['car_age','mileage_for_analysis']
assert without.named_steps['prepare'].transformers[0][2]==['car_age']
assert regular.named_steps['prepare'].transformers[1][2]==without.named_steps['prepare'].transformers[1][2]
reg_numeric=regular.named_steps['prepare'].transformers[0][1]
no_numeric=without.named_steps['prepare'].transformers[0][1]
assert list(reg_numeric.named_steps)==list(no_numeric.named_steps)
assert all(reg_numeric.named_steps[k].get_params()==no_numeric.named_steps[k].get_params() for k in reg_numeric.named_steps)
assert regular.named_steps['prepare'].transformers[1][1].get_params()==without.named_steps['prepare'].transformers[1][1].get_params()
assert FEATURES==cc['features']==nn['features']
dump({'dataset':DS,'original_rows':len(data),'reviewed_rows':len(clean),'excluded':len(excluded),'train':len(train),'test':len(test),'train_km_available':int(train.mileage_for_analysis.notna().sum()),'hashes':{k:rr[k] for k in ['dataset_sha256','derived_view_sha256','exclusions_sha256','split_sha256','membership_sha256']},'same_id_hashes_5fold':True,'same_hgb_model_parameters':True,'no_mileage_numeric_columns':['car_age'],'median_numeric_columns':['car_age','mileage_for_analysis'],'native_numeric_preprocessing_differs':True,'test_previously_inspected':True,'folds_unweighted':True},'kiem_tra_dau_vao.json')

print('Descriptive analysis and figures.',flush=True)
stats=[]
for col in ['price','car_age','mileage_for_analysis']:
    s=pd.to_numeric(clean[col],errors='coerce').dropna()
    stats.append({'bien':col,'n':len(s),'missing':len(clean)-len(s),'p05':s.quantile(.05),'p25':s.quantile(.25),'median':s.median(),'p75':s.quantile(.75),'p95':s.quantile(.95),'mean':s.mean()})
csv(pd.DataFrame(stats),'thong_ke_mo_ta.csv')
clean['age_group']=pd.cut(clean.car_age,[-1,2,5,10,15,25,np.inf],labels=['0–2','3–5','6–10','11–15','16–25','26+'])
clean['km_missing_for_analysis']=clean.mileage_for_analysis.isna()
missing=[]
for col in ['source','age_group']:
    for k,g in clean.groupby(col,observed=True,dropna=False):
        missing.append({'dimension':col,'group':str(k),'n':len(g),'km_unavailable':int(g.km_missing_for_analysis.sum()),'pct':100*g.km_missing_for_analysis.mean()})
csv(pd.DataFrame(missing),'thieu_km_nguon_tuoi.csv')
fig,axs=plt.subplots(1,2,figsize=(10,3.7))
price=clean.price/1e6
axs[0].hist(price,bins=100,range=(0,2000),color='#1b8291'); axs[0].axvline(price.median(),color='#b4121b',ls='--'); axs[0].set(xlabel='Giá rao (triệu đồng)',ylabel='Số tin',title='Giá 0–2 tỷ (cắt trục)')
axs[1].hist(np.log(clean.price),bins=60,color='#345572'); axs[1].set(xlabel='ln(giá rao VND)',ylabel='Số tin',title='Log giá, tất cả 48.607 tin')
figure('phan_bo_gia_log')
md=pd.DataFrame(missing).query("dimension == 'source'").copy(); md['group']=md['group'].replace({'bonbanh':'Bonbanh','chotot':'Chợ Tốt','oto':'Oto.com.vn'})
ad=pd.DataFrame(missing).query("dimension == 'age_group'")
fig,axs=plt.subplots(1,2,figsize=(10,3.4))
for ax,df,title in [(axs[0],md,'Theo nguồn'),(axs[1],ad,'Theo nhóm tuổi xe (năm)')]:
    ax.bar(df['group'],df['pct'],color='#188594'); ax.set(ylabel='Không đủ điều kiện (%)',title=title)
    for i,r in enumerate(df.itertuples()): ax.text(i,r.pct+0.35,f"{r.pct:.1f}".replace('.', ',') + '%\n' + f"{r.n:,}".replace(',', '.'),ha='center',fontsize=9)
    ax.set_ylim(0,max(df.pct)*1.25+3)
figure('km_theo_nguon')
# Model series are selected on train only; all values are observed km, bin n>=20.
eligible=train[train.mileage_for_analysis.notna()].copy()
top=eligible.groupby(['brand','model'],dropna=False).size().sort_values(ascending=False).head(3)
fig,axs=plt.subplots(1,2,figsize=(11,4)); series=[]
for (brand,model),n in top.items():
    subset=eligible[(eligible.brand==brand)&(eligible.model==model)].copy()
    subset['age_bin']=pd.cut(subset.car_age,[-1,2,5,8,12,20,100],labels=['0–2','3–5','6–8','9–12','13–20','21+'])
    subset['km_bin']=pd.cut(subset.mileage_for_analysis,[0,30000,60000,100000,150000,300000,np.inf],labels=['≤30','30–60','60–100','100–150','150–300','300+'],include_lowest=True)
    for ax,col,label in [(axs[0],'age_bin',f'{brand} {model}'),(axs[1],'km_bin',f'{brand} {model}')]:
        g=subset.groupby(col,observed=True).price.agg(['size','median']); g=g[g['size']>=20]
        xpos=[list(subset[col].cat.categories).index(x) for x in g.index]
        ax.plot(xpos,g['median']/1e6,marker='o',label=f'{label} (n={n:,})'.replace(',', '.'))
        for key,row in g.iterrows(): series.append({'brand':brand,'model':model,'train_model_n':int(n),'bin_type':col,'bin':str(key),'bin_n':int(row['size']),'median_price_vnd':float(row['median'])})
axs[0].set(xticks=range(6),xticklabels=['0–2','3–5','6–8','9–12','13–20','21+'],xlabel='Tuổi xe (năm)',ylabel='Giá rao trung vị (triệu)')
axs[1].set(xticks=range(6),xticklabels=['≤30','30–60','60–100','100–150','150–300','300+'],xlabel='Quãng đường (nghìn km)',ylabel='Giá rao trung vị (triệu)')
for ax in axs: ax.grid(alpha=.2); ax.legend(fontsize=9)
figure('gia_theo_dong')
csv(pd.DataFrame(series),'gia_theo_dong_train.csv')

print('OLS reproduction and sensitivity.',flush=True)
brand_counts=train.brand.value_counts(); mask=train.brand.isin(brand_counts[brand_counts>=300].index)&train.mileage_for_analysis.notna()
ols=train.loc[mask].copy(); assert len(ols)==31604
ols['log_price']=np.log(ols.price); ols['log_mileage']=np.log1p(ols.mileage_for_analysis)
base='log_price ~ car_age + log_mileage + C(brand) + C(fuel) + C(transmission) + C(body_type) + C(origin)'
control='log_mileage + C(brand) + C(fuel) + C(transmission) + C(body_type) + C(origin)'
with threadpool_limits(limits=4):
    fit=smf.ols(base,data=ols,missing='raise').fit(cov_type='HC3')
    leverage=fit.get_influence().hat_matrix_diag
    near=leverage>=1-1e-10
    old_age=rr['rq1']['age']['beta']; old_km=rr['rq1']['log_mileage']['beta']
    assert abs(fit.params['car_age']-old_age)<1e-9 and abs(fit.params['log_mileage']-old_km)<1e-9
    quadratic=smf.ols('log_price ~ car_age + I(car_age ** 2) + '+control,data=ols,missing='raise').fit(cov_type='HC3')
    reduced=smf.ols(base,data=ols.loc[~near],missing='raise').fit(cov_type='HC3')
    # Coarsen only infrequent brand/model combinations to limit matrix size; same rows.
    ols['brand_model']=ols.brand.astype(str)+' / '+ols.model.astype(str)
    counts=ols.brand_model.value_counts(); ols['model_group']=ols.brand_model.where(ols.brand_model.map(counts)>=100,'__OTHER__')
    model_fit=smf.ols(base+' + C(model_group)',data=ols,missing='raise').fit(cov_type='HC3')
age_idx=fit.params.index.get_loc('car_age')
variants=[]
for name,m in [('linear',fit),('quadratic',quadratic),('remove_near_unit_leverage',reduced),('add_model_group',model_fit)]:
    b=float(m.params['car_age']); ci=m.conf_int().loc['car_age']
    variants.append({'variant':name,'n':int(m.nobs),'r2_in_sample':float(m.rsquared),'aic':float(m.aic),'age_beta':b,'age_beta_ci_low':float(ci.iloc[0]),'age_beta_ci_high':float(ci.iloc[1]),'age_pct_if_linear':float(np.expm1(b)*100),'quadratic_beta':float(m.params['I(car_age ** 2)']) if name=='quadratic' else None,'design_columns':int(m.model.exog.shape[1]),'design_rank':int(m.model.rank),'condition_number':float(m.condition_number),'note':'Quadratic age coefficient alone is slope at age zero' if name=='quadratic' else ''})
csv(pd.DataFrame(variants),'ols_sensitivity.csv')
diagnostics=[]
for name,m in [('linear',fit),('quadratic',quadratic),('remove_near_unit_leverage',reduced),('add_model_group',model_fit)]:
    h=m.get_influence().hat_matrix_diag
    ci=m.conf_int().loc['car_age'].to_numpy()
    diagnostics.append({'variant':name,'n':int(m.nobs),'n_leverage_near_one':int((h>=1-1e-10).sum()),'n_leverage_at_least_one':int((h>=1).sum()),'max_leverage':float(np.max(h)),'min_one_minus_h':float(np.min(1-h)),'all_params_finite':bool(np.isfinite(m.params).all()),'all_cov_finite':bool(np.isfinite(m.cov_params().to_numpy()).all()),'age_ci_low_pct':float(100*np.expm1(ci[0])),'age_ci_high_pct':float(100*np.expm1(ci[1])),'design_columns':m.model.exog.shape[1],'rank':int(m.model.rank),'hc3_warning':'near-unit leverage: HC3 may be numerically unstable' if (h>=1-1e-10).any() else ''})
csv(pd.DataFrame(diagnostics),'ols_diagnostics_hc3.csv')

hi=ols.loc[near,['observation_id','source','brand','model','year','car_age','price','mileage_for_analysis','url']].copy(); hi['leverage']=leverage[near]; csv(hi,'ols_leverage_cao.csv')
sample=[]
for label,g in [('included',train.loc[mask]),('excluded',train.loc[~mask])]:
    sample.append({'group':label,'n':len(g),'median_price_vnd':g.price.median(),'median_age':g.car_age.median(),'km_available_pct':100*g.mileage_for_analysis.notna().mean()})
csv(pd.DataFrame(sample),'ols_mau_duoc_giu.csv')
agepoints=[2,5,10,15]
shape=[]
for age in agepoints:
    beta=float(quadratic.params['car_age']+quadratic.params['I(car_age ** 2)']*(2*age+1))
    shape.append({'age_from':age,'age_to':age+1,'association_pct':float(np.expm1(beta)*100)})
csv(pd.DataFrame(shape),'ols_do_doc_tuoi.csv')
dump({'n':len(ols),'near_unit_leverage_n':int(near.sum()),'base_age_beta_reproduced':float(fit.params['car_age']),'base_mileage_beta_reproduced':float(fit.params['log_mileage']),'quadratic_beta':float(quadratic.params['I(car_age ** 2)']),'model_groups_at_least_100':int((counts>=100).sum()),'model_group_design_note':'brand/model groups n>=100 else OTHER; same rows; include existing brand controls','quadratic_ols_same_sample':True,'caution':'HC3 near unit leverage unstable; no causal conclusion; in-sample comparison'},'ols_summary.json')

print('Fold metrics and paired comparisons.',flush=True)
records=[]
for row in cc['cv_folds']:
    records.append({'model':row['model'],'fold':row['fold'],**{k:row['scores']['all'][k] for k in ('mae_million_vnd','rmse_million_vnd','mape_pct','mdape_pct')}})
for row in nn['cv_folds']:
    records.append({'model':'hgb_nan','fold':row['fold'],**{k:row['scores']['all'][k] for k in ('mae_million_vnd','rmse_million_vnd','mape_pct','mdape_pct')}})
for row in rr['rq2']['folds']:
    records.append({'model':'hgb_no_mileage','fold':row['fold'],**{k:row['no_mileage']['all'][k] for k in ('mae_million_vnd','rmse_million_vnd','mape_pct','mdape_pct')}})
foldmetrics=pd.DataFrame(records); assert len(foldmetrics)==30 and not foldmetrics.duplicated(['model','fold']).any() and len(foldmetrics.model.unique())==6 and set(foldmetrics.fold)==set(range(1,6)); csv(foldmetrics,'cv_5fold_chi_tiet.csv')
agg=foldmetrics.groupby('model').agg({c:['mean','std'] for c in ['mae_million_vnd','rmse_million_vnd','mape_pct','mdape_pct']}); agg.columns=['_'.join(x) for x in agg.columns]; csv(agg.reset_index(),'cv_trung_binh_do_lech_chuan.csv')
wide=foldmetrics.pivot(index='fold',columns='model',values='mae_million_vnd').reset_index()
for col in ['baseline','ridge','hgb_nan','hgb_no_mileage','xgboost']:
    wide[col+'_minus_hgb_median']=wide[col]-wide['hist_gradient_boosting']
csv(wide,'cv_chenh_lech_mae_tung_fold.csv')

print('Previously inspected test: subgroup errors and baseline fallback.',flush=True)
pr=pd.read_csv(comp/'test_predictions.csv',dtype={'observation_id':str})
paired=pd.read_csv(research/'paired_test_predictions.csv',dtype={'observation_id':str})
pn=pd.read_csv(native/'test_predictions.csv',dtype={'observation_id':str})
for frame in (pr,paired,pn):
    assert frame.observation_id.is_unique and set(frame.observation_id)==set(test.observation_id)
    observed=frame.set_index('observation_id').loc[test.observation_id,'actual_vnd'].to_numpy()
    assert np.array_equal(observed,test.price.to_numpy()) and np.isfinite(observed).all() and (observed>0).all()

merged=test.merge(pr,on='observation_id',validate='one_to_one').merge(paired[['observation_id','median_mileage_vnd','no_mileage_vnd']],on='observation_id',validate='one_to_one').merge(pn[['observation_id','predicted_vnd']].rename(columns={'predicted_vnd':'hgb_nan_vnd'}),on='observation_id',validate='one_to_one')
assert len(merged)==len(test) and np.allclose(merged.price,merged.actual_vnd,atol=0,rtol=0)
assert np.allclose(merged.median_mileage_vnd,merged.hist_gradient_boosting_vnd,rtol=1e-10,atol=1)
cols={'baseline':'baseline_vnd','ridge':'ridge_vnd','hgb_median':'hist_gradient_boosting_vnd','hgb_nan':'hgb_nan_vnd','hgb_no_mileage':'no_mileage_vnd','xgboost':'xgboost_vnd'}
assert np.isfinite(merged.price).all() and (merged.price>0).all()
for v in cols.values(): assert np.isfinite(merged[v]).all()
for k,v in cols.items():
    merged[k+'_ae']=abs(merged[v]-merged.price)/1e6; merged[k+'_ape']=100*abs(merged[v]-merged.price)/merged.price
err=[]
for k in cols:
    ae,ape=merged[k+'_ae'],merged[k+'_ape']
    err.append({'model':k,'n':len(merged),'mae_million':ae.mean(),'rmse_million':np.sqrt(np.mean(ae**2)),'delta_mape_vs_baseline':ape.mean()-merged['baseline_ape'].mean(),'ae_median_million':ae.median(),'ae_p90_million':ae.quantile(.9),'mape_pct':ape.mean(),'mdape_pct':ape.median(),'ape_p90_pct':ape.quantile(.9),'ape_under_10_pct':100*(ape<10).mean(),'ape_under_20_pct':100*(ape<20).mean(),'ape_under_30_pct':100*(ape<30).mean()})
csv(pd.DataFrame(err),'test_phan_phoi_sai_so.csv')
merged['price_band']=pd.cut(merged.price,[-np.inf,500e6,1e9,2e9,np.inf],right=False,labels=['<500m','500m–1b','1b–2b','>=2b'])
merged['age_band']=pd.cut(merged.car_age,[-1,2,5,10,15,25,np.inf],labels=['0–2','3–5','6–10','11–15','16–25','26+'])
sub=[]
for dim in ['price_band','age_band','brand','source']:
    for name,g in merged.groupby(dim,observed=True,dropna=False):
        if len(g)<30: continue
        sub.append({'dimension':dim,'group':str(name),'n':len(g),'baseline_mae':g.baseline_ae.mean(),'hgb_mae':g.hgb_median_ae.mean(),'baseline_mape':g.baseline_ape.mean(),'hgb_mape':g.hgb_median_ape.mean(),'hgb_win_pct':100*(g.hgb_median_ae<g.baseline_ae).mean(),'hgb_loss_pct':100*(g.hgb_median_ae>g.baseline_ae).mean(),'contribution_mae_difference_million':(g.baseline_ae-g.hgb_median_ae).sum()/len(merged)})
csv(pd.DataFrame(sub),'test_sai_so_phan_nhom.csv')
above=merged.loc[merged.price>=500e6]
dump({'n':len(above),'baseline_mae_million':float(above.baseline_ae.mean()),'hgb_median_mae_million':float(above.hgb_median_ae.mean()),'all_band_contribution_sum_million':float(sum(x['contribution_mae_difference_million'] for x in sub if x['dimension']=='price_band'))},'test_gia_tu_500_trieu.json')

baseline=joblib.load(comp/'baseline.joblib')
reconstructed=MedianBaseline().fit(train)
for saved,fresh in zip(baseline.tables,reconstructed.tables):
    assert saved[0]==fresh[0] and saved[1].sort_index().equals(fresh[1].sort_index())
assert np.isclose(baseline.global_median,reconstructed.global_median)
assert np.allclose(baseline.predict(test),pr.set_index('observation_id').loc[test.observation_id,'baseline_vnd'].to_numpy(),rtol=1e-12,atol=.1)
fall=np.full(len(merged),'global',dtype=object); unassigned=np.ones(len(merged),dtype=bool)
for (keys,table),label in zip(baseline.tables,['brand_model_year','brand_model','brand']):
    index=pd.Index(merged[keys[0]]) if len(keys)==1 else pd.MultiIndex.from_frame(merged[keys])
    has=table.reindex(index).notna().to_numpy() & unassigned; fall[has]=label; unassigned[has]=False
merged['baseline_fallback']=fall
fallback=merged.groupby('baseline_fallback').agg(n=('price','size'),baseline_mae=('baseline_ae','mean'),hgb_mae=('hgb_median_ae','mean'),baseline_mape=('baseline_ape','mean'),hgb_mape=('hgb_median_ape','mean')).reset_index(); csv(fallback,'test_baseline_fallback.csv')
largest=merged.nlargest(30,'hgb_median_ae')[['observation_id','source','url','brand','model','year','car_age','mileage_for_analysis','price','hist_gradient_boosting_vnd','hgb_median_ae','hgb_median_ape','baseline_vnd','baseline_fallback']]; csv(largest,'test_30_sai_so_lon.csv')
fig,axs=plt.subplots(1,2,figsize=(10,3.7))
for k,label in [('baseline','Baseline'),('hgb_median','HGB trung vị')]:
    axs[0].hist(merged[k+'_ae'],bins=50,range=(0,500),histtype='step',lw=2,label=label)
    axs[1].hist(merged[k+'_ape'],bins=50,range=(0,100),histtype='step',lw=2,label=label)
axs[0].set(xlabel='Sai số tuyệt đối (triệu đồng)',ylabel='Số tin',title='Cắt trục tại 500 triệu')
axs[1].set(xlabel='Sai số tương đối (%)',ylabel='Số tin',title='Cắt trục tại 100%')
for ax in axs: ax.legend()
figure('sai_so_test')
fig,ax=plt.subplots(figsize=(7,3.3))
for k,label in [('baseline','Baseline'),('hgb_median','HGB trung vị')]:
    values=np.sort(merged[k+'_ape'].to_numpy()); ax.plot(values,np.arange(1,len(values)+1)/len(values)*100,label=label)
ax.set(xlim=(0,100),ylim=(0,100),xlabel='Ngưỡng sai số tương đối (%)',ylabel='Tin có sai số không quá ngưỡng (%)',title='Phân phối sai số tương đối trên test đã xem'); ax.grid(alpha=.2); ax.legend(); figure('phan_bo_tich_luy_ape')
fig,ax=plt.subplots(figsize=(10,4)); x=pd.DataFrame(sub).query("dimension == 'price_band'"); idx=np.arange(len(x)); ax.bar(idx-.18,x.baseline_mae,.36,label='Baseline',color='#17324d'); ax.bar(idx+.18,x.hgb_mae,.36,label='HGB trung vị',color='#b4121b'); ax.set(xticks=idx,xticklabels=['Dưới 500 triệu','500 triệu–dưới 1 tỷ','1–dưới 2 tỷ','Từ 2 tỷ'],ylabel='MAE (triệu đồng)',title='Test đã xem, theo mức giá rao'); ax.legend(); figure('mae_phan_khuc')
dump({'n_test':len(merged),'hgb_win_pct':100*float((merged.hgb_median_ae<merged.baseline_ae).mean()),'baseline_win_pct':100*float((merged.hgb_median_ae>merged.baseline_ae).mean()),'tie_pct':100*float((merged.hgb_median_ae==merged.baseline_ae).mean()),'mae_baseline_minus_hgb':float((merged.baseline_ae-merged.hgb_median_ae).mean()),'same_holdout_used_for_prior_development':True,'no_model_selection_on_test':True,'threshold_is_strictly_less':True},'test_summary.json')
dump({'created_utc':datetime.now(timezone.utc).isoformat(),'python':platform.python_version(),
      'packages':{k:version(k) for k in ['numpy','pandas','scikit-learn','statsmodels','matplotlib','joblib','xgboost']},
      'analysis_script_sha256':sha256_file(Path(__file__)),
      'result_sources_sha256':{str(p.relative_to(root)):sha256_file(p) for p in [research/'results.json',comp/'results.json',native/'results.json',research/'paired_test_predictions.csv',comp/'test_predictions.csv',native/'test_predictions.csv',comp/'baseline.joblib']},
      'interpretation':'Additional descriptive analysis; OLS fits are train-only; test is previously inspected and never used to retune models; original artifacts are read-only.'},'phien_ban_va_nguon.json')
print('ANALYSIS_COMPLETE',flush=True)
