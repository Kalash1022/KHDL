import test from 'node:test';
import assert from 'node:assert/strict';
import {ModelUI} from '../dist/model-ui.js';

function fixture() {
  const metric = {mae_million_vnd: 150, mape_pct: 20, mdape_pct: 11, r2_log: .9};
  return {metadata: {train: 100, test: 20},
    rq1: {n: 80, association_pct_per_year: -7, confidence_interval_pct: [-8, -7], brand_slopes: [], drop_group_r2: []},
    rq2: {selected_model: 'ridge', test_selected: metric, test_baseline: metric, cross_validation: {ridge: [metric]}, test_price_bands: {}},
    interpretation: {permutation_importance: [], partial_dependence: {car_age: [{value: 1, mean_prediction_vnd: 1e8}], mileage_for_analysis: [{value: 2, mean_prediction_vnd: 1e8}]}},
    mileage_median_model: {run_id: '20261221T135513_020152Z', train_rows: 38879, test_rows: 9728,
      excluded_train: 43, training_mileage_median_km: 65000, cv_mean_mae_million_vnd: 156.88,
      test_mae_million_vnd: 152.82, test_mape_pct: 19.81}};
}

test('verified median model appears separately without hiding original', () => {
  const ui = new ModelUI();
  ui.cache.set('dataset', fixture());
  let html = ui.render('dataset', []);
  assert.match(html, /value="mileage_median" selected/);
  assert.match(html, /65[.\s\u00a0]000 km/);
  assert.match(html, /test mang tính thăm dò/);
  assert.match(html, /value="selected"/);
  const original = fixture(); original.mileage_median_model = null;
  ui.cache.set('dataset', original);
  html = ui.render('dataset', []);
  assert.doesNotMatch(html, /value="mileage_median"/);
  assert.match(html, /value="selected"/);
});

test('prediction sends pinned model version and explains absent mileage', async () => {
  const ui = new ModelUI(); ui.cache.set('dataset', fixture());
  const result = {textContent: ''};
  const form = {querySelector: () => result};
  const requests = [];
  const oldFetch = globalThis.fetch, OldFormData = globalThis.FormData;
  globalThis.FormData = class { constructor() { return new Map([['model_kind', 'mileage_median'], ['mileage_for_analysis', '']]); } };
  globalThis.fetch = async (url, options) => {
    requests.push([url, options]);
    return {ok: true, json: async () => url.includes('state') ? {token: 'token'} : {price_vnd: 500000000, warning: 'Tham khảo.'}};
  };
  try {
    await ui.predict(form, 'dataset');
    const payload = JSON.parse(requests[1][1].body);
    assert.equal(payload.model_version, '20261221T135513_020152Z');
    assert.equal(payload.mileage_for_analysis, '');
    assert.match(result.textContent, /trung vị của tập huấn luyện/);
  } finally { globalThis.fetch = oldFetch; globalThis.FormData = OldFormData; }
});

test('filtered research shows paired results separately from original', () => {
  const ui = new ModelUI(), data = fixture();
  data.filtered_research = {rows:48607, train_rows:38879, test_rows:9728, rq1_n:31604,
    age:{association_pct_per_year:-7.48, ci95_pct:[-7.65,-7.31]},
    log_mileage:{association_pct_10pct_increase_at_60000km:-.18},
    cv:{median_mileage:156.88,no_mileage:156.06},
    test:{median_mileage:{mae_million_vnd:152.82,mape_pct:19.81},no_mileage:{mae_million_vnd:153.34,mape_pct:20.08}}};
  ui.cache.set('dataset', data);
  const html = ui.render('dataset', []);
  assert.match(html, /RQ1 và RQ2 · Tập đã rà soát giá/);
  assert.match(html, /Cùng tập train và fold sau lọc/);
  assert.match(html, /test mang tính thăm dò/);
  assert.match(html, /Kết quả mô hình gốc/);
});

test('four-model comparison labels reviewed and historical scopes and H2', () => {
  const ui = new ModelUI(), data = fixture();
  const cv = {mae_million_vnd: 156.88, mape_pct: 19.32, mdape_pct: 10.92};
  const test = {mae_million_vnd: 152.82, mape_pct: 19.81, mdape_pct: 10.59};
  data.metadata = {...data.metadata, train:38907, test:9757};
  data.filtered_model_comparison = {rows:48607, train_rows:38879, test_rows:9728,
    cv: {baseline:cv, ridge:cv, hist_gradient_boosting:cv, xgboost:cv},
    test: {baseline:{...test, mape_pct:34.31}, ridge:test, hist_gradient_boosting:test, xgboost:test},
    h2_difference_pp:14.5, winner:'hist_gradient_boosting'};
  ui.cache.set('dataset', data);
  const html = ui.render('dataset', []);
  assert.match(html, /Phạm vi chính 48[.\s\u00a0]607 tin/);
  assert.match(html, /dataset gốc 48[.\s\u00a0]664 tin/);
  assert.match(html, /14,5 điểm phần trăm/);
  assert.match(html, /chưa xác nhận trên test độc lập mới/);
  assert.match(html, /MAE là sai số tuyệt đối trung bình/);
  assert.match(html, /MAPE là trung bình sai số tương đối/);
  assert.match(html, /MdAPE là trung vị/);
  assert.ok(html.indexOf('RQ2 · So sánh bốn phương pháp') < html.indexOf('Kết quả lịch sử'));
  assert.match(html, /<details class="panel legacy-results">/);
});

test('missing verified comparison shows no fabricated metrics', () => {
  const ui = new ModelUI(); ui.cache.set('dataset', fixture());
  const html = ui.render('dataset', []);
  assert.match(html, /Chưa có kết quả so sánh khớp/);
  assert.doesNotMatch(html, /14,5 điểm phần trăm/);
});

test('reviewed choices include both HGB strategies and the same-cohort Ridge and XGBoost', () => {
  const ui = new ModelUI(), data = fixture();
  const cv = {mae_million_vnd:156.88,mape_pct:19.32,mdape_pct:10.92};
  const test = {mae_million_vnd:152.82,mape_pct:19.81,mdape_pct:10.59};
  data.filtered_model_comparison = {run_id:'20261222T150612_293292Z',rows:48607,train_rows:38879,test_rows:9728,
    cv:{baseline:{...cv,mae_million_vnd:183},ridge:{...cv,mae_million_vnd:185},hist_gradient_boosting:cv,xgboost:{...cv,mae_million_vnd:165}},
    test:{baseline:{...test,mape_pct:34.31},ridge:test,hist_gradient_boosting:test,xgboost:test}, winner:'hist_gradient_boosting'};
  data.filtered_hgb_nan = {run_id:'20261223T042812_051826Z',cv:{...cv,mae_million_vnd:157.05},test};
  ui.cache.set('dataset',data);
  const html=ui.render('dataset',[]);
  for(const choice of ['reviewed_hgb_median','reviewed_hgb_nan','reviewed_ridge','reviewed_xgboost','reviewed_baseline']) assert.match(html,new RegExp(`value="${choice}"`));
  assert.match(html,/HGB NaN giữ nguyên kilomet thiếu/);
  assert.match(html,/157,05/);
  assert.match(html,/Tập đã rà soát giá/);
});

test('reviewed prediction pins each run and accurately describes missing km', async () => {
  const ui=new ModelUI(),data=fixture();
  data.filtered_model_comparison={run_id:'20261222T150612_293292Z'};
  data.filtered_hgb_nan={run_id:'20261223T042812_051826Z'};
  ui.cache.set('dataset',data);
  const result={textContent:''},form={querySelector:()=>result}, requests=[];
  const oldFetch=globalThis.fetch,OldFormData=globalThis.FormData;
  let chosen='reviewed_hgb_nan';
  globalThis.FormData=class {constructor(){return new Map([['model_kind',chosen],['mileage_for_analysis','']]);}};
  globalThis.fetch=async(url,options)=>{requests.push([url,options]);return {ok:true,json:async()=>url.includes('state')?{token:'token'}:{price_vnd:500000000,warning:'Tham khảo.'}};};
  try {
    for(const kind of ['reviewed_hgb_nan','reviewed_hgb_median','reviewed_ridge','reviewed_xgboost','reviewed_baseline']){
      chosen=kind;await ui.predict(form,'dataset');
      const payload=JSON.parse(requests.at(-1)[1].body);
      assert.equal(payload.model_version,kind==='reviewed_hgb_nan'?'20261223T042812_051826Z':'20261222T150612_293292Z');
      assert.match(result.textContent,kind==='reviewed_baseline'?/không dùng kilomet/:kind==='reviewed_hgb_nan'?/giữ giá trị thiếu \(NaN\)/:/trung vị của tập huấn luyện/);
    }
  } finally {globalThis.fetch=oldFetch;globalThis.FormData=OldFormData;}
});
