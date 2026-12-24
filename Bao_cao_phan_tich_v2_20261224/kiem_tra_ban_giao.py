from pathlib import Path
import hashlib, json, math, subprocess
import pandas as pd

root=Path(__file__).resolve().parent
r=root/'ket_qua'
get=lambda name: pd.read_csv(r/name,encoding='utf-8-sig')
inputs=json.loads((r/'kiem_tra_dau_vao.json').read_text(encoding='utf-8'))
assert (inputs['original_rows'],inputs['reviewed_rows'],inputs['excluded'],inputs['train'],inputs['test'],inputs['train_km_available'])==(48664,48607,57,38879,9728,32635)
folds=get('kiem_tra_fold.csv'); assert len(folds)==5 and folds.all_saved_hashes_match.all() and folds.n_validation.sum()==38879
eda=get('thong_ke_mo_ta.csv').set_index('bien')
assert eda.loc['price','median']==490000000 and eda.loc['car_age','median']==6 and eda.loc['mileage_for_analysis','n']==40865
ols=get('ols_sensitivity.csv').set_index('variant')
assert math.isclose(ols.loc['linear','age_pct_if_linear'],-7.48235324474213,abs_tol=1e-8)
assert math.isclose(ols.loc['add_model_group','age_pct_if_linear'],-8.680409759367016,abs_tol=1e-8)
assert (ols.loc[['linear','quadratic','add_model_group'],'n']==31604).all() and ols.loc['remove_near_unit_leverage','n']==31600
assert all(ols.design_columns==ols.design_rank)
cv=get('cv_trung_binh_do_lech_chuan.csv').set_index('model')
assert len(cv)==6 and cv.mae_million_vnd_mean.idxmin()=='hgb_no_mileage'
paired=get('cv_chenh_lech_mae_tung_fold.csv'); assert (paired.hgb_no_mileage_minus_hgb_median<0).sum()==4
test=get('test_phan_phoi_sai_so.csv').set_index('model'); assert len(test)==6 and (test.n==9728).all()
assert abs(test.loc['baseline','mae_million']-162.33961590912827)<1e-7
assert abs(test.loc['hgb_median','mae_million']-152.82477702766474)<1e-7
summary=json.loads((r/'test_summary.json').read_text(encoding='utf-8'))
assert abs(summary['hgb_win_pct']-46.40213815789473)<1e-8
assert abs(summary['hgb_win_pct']+summary['baseline_win_pct']+summary['tie_pct']-100)<1e-8
sub=get('test_sai_so_phan_nhom.csv'); prices=sub[sub.dimension=='price_band']; assert prices.n.sum()==9728
assert abs(prices.contribution_mae_difference_million.sum()-summary['mae_baseline_minus_hgb'])<1e-8
fall=get('test_baseline_fallback.csv'); assert fall.n.sum()==9728
provenance=json.loads((r/'phien_ban_va_nguon.json').read_text(encoding='utf-8'))
assert hashlib.sha256((root/'phan_tich_v2.py').read_bytes()).hexdigest()==provenance['analysis_script_sha256']
manifest=json.loads(Path(r'D:\DATA\Bao_cao_cuoi_ky_Nhom16\pdp_manifest.json').read_text(encoding='utf-8'))
assert hashlib.sha256((root/'hinh/pdp_hgb_48607.pdf').read_bytes()).hexdigest()==manifest['figure_pdf_sha256']
assert not manifest['test_used'] and manifest['scope_rows']==48607
info=subprocess.check_output(['pdfinfo',str(root/'BAO_CAO_KHDL_RASOAT_V2.pdf')],encoding='utf-8',errors='replace')
assert 'Pages:           14' in info
log=(root/'BAO_CAO_KHDL_RASOAT_V2.log').read_text(encoding='utf-8',errors='replace')
assert not any(t in log for t in ['Overfull \\hbox','Missing character:','undefined references','Label(s) may have changed'])
print('PASS: inputs/folds, reproduced OLS, 6-model CV, test statistics, PDP hash and 14-page PDF.')
