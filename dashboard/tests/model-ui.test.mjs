import test from 'node:test';
import assert from 'node:assert/strict';
import {ModelUI} from '../dist/model-ui.js';

function fixture() {
  const metric = {mae_million_vnd: 151.56, mape_pct: 20, mdape_pct: 11, r2_log: .9};
  return {
    metadata: {train: 100, test: 20},
    rq1: {n: 80, association_pct_per_year: -7.4, confidence_interval_pct: [-8, -7], brand_slopes: [], drop_group_r2: []},
    rq2: {selected_model: 'ridge', test_selected: metric, test_baseline: metric, cross_validation: {ridge: [metric]}, test_price_bands: {}},
    interpretation: {permutation_importance: [], partial_dependence: {car_age: [{value: 1, mean_prediction_vnd: 1e8}], mileage_for_analysis: [{value: 2, mean_prediction_vnd: 1e8}]}},
    rq1_extended: {ols_main: {brand_slopes: [{brand: '<script>', n: 20, association_pct: -4, confidence_interval_pct: [-5, -3]}]},
      nonlinearity: {rows: 90, age_range: [0, 25], piecewise_slopes: [{age_interval: '0–5', association_pct: -2.7, confidence_interval_pct: [-3, -2]}], group_cross_validation: {mean_linear_mae_log: .2858, mean_piecewise_mae_log: .2834}}},
    rq2_extended: {n: 100, within_10_pct: 46.95, within_20_pct: 73.48, mae_contribution_top_1pct: 22.72, group_minimum_n: 100,
      groups: {price_band: [{group: '<script>', n: 100, median_actual_million_vnd: 300, mae_million_vnd: 50, baseline_mae_million_vnd: 70, mape_pct: 20, mdape_pct: 10}], age_band: [], mileage_availability: [], source: [], brand: []},
      target_title_screen: {train_flagged: 24, test_flagged: 10, unflagged: {mae_million_vnd: 151, mape_pct: 18}, unflagged_baseline: {mae_million_vnd: 162, mape_pct: 33}}},
    duplicate_review: {pairs: 72, labels: {bien_so_trung_trong_mo_ta: 6, anh_cung_khung_hinh_va_mo_ta_giong: 27}},
    sensitivity: {metadata: {train: 101, test: 19, old_new_test_overlap: 3}, new_split_rq2: {selected_model: 'ridge', test_selected: metric},
      fixed_test_sensitivity: {same_test_rows: 20, train_rows_removed_due_to_test_groups: 33, old_model_old_test: metric, refit_after_train_removal_same_test: metric, delta_new_minus_old: {mae_million_vnd: -.35}}},
    available_alternative_models: {xgboost: {training_device: 'cuda:0', train_rows: 100}},
    supplemental_status: {rq1: 'available', sensitivity: 'available'}
  };
}

function render(data) {
  const ui = new ModelUI();
  ui.cache.set('dataset', data);
  return ui.render('dataset', []);
}

test('extended RQ1 and duplicate experiment are distinguished and escaped', () => {
  const html = render(fixture());
  assert.match(html, /RQ1 · Liên hệ theo từng khoảng tuổi/);
  assert.match(html, /0,2858/);
  assert.match(html, /0,2834/);
  assert.match(html, /RQ2 · Rà soát sai số dự đoán/);
  assert.match(html, /24 tin train và 10 tin test/);
  assert.match(html, /chưa thể kết luận hay tự xóa/);
  assert.match(html, /không phải đánh giá độc lập mới/);
  assert.match(html, /72 cặp/);
  assert.match(html, /33 cặp có bằng chứng mạnh/);
  assert.match(html, /So sánh trên cùng tập test gốc/);
  assert.match(html, /không thể quy chênh lệch điểm/);
  assert.match(html, /&lt;script&gt;/);
  assert.doesNotMatch(html, /<script>/);
  assert.match(html, /id="model-age-curve"/);
  assert.match(html, /id="model-mileage-curve"/);
  assert.match(html, /id="model-predict-form"/);
  assert.match(html, /name="model_kind"/);
  assert.match(html, /value="xgboost"/);
  assert.match(html, /bảng test phía trên chỉ thuộc mô hình được chọn ban đầu/);
});

test('missing supplemental data does not suppress the original model', () => {
  const data = fixture();
  delete data.rq1_extended;
  delete data.sensitivity;
  data.supplemental_status = {rq1: 'stale', sensitivity: 'missing'};
  const html = render(data);
  assert.match(html, /không hợp lệ hoặc không khớp/);
  assert.match(html, /Chưa có báo cáo bổ sung/);
  assert.match(html, /Kết quả mô hình gốc/);
});
