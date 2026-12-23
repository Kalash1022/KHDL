import {escapeHtml as escape, FUEL_LABELS, TRANSMISSION_LABELS, BODY_LABELS} from './data-utils.js';

const fmt = value => value !== null && value !== undefined && value !== '' && Number.isFinite(Number(value)) ? new Intl.NumberFormat('vi-VN', {maximumFractionDigits: 2}).format(Number(value)) : '—';
const fmtLog = value => value !== null && value !== undefined && value !== '' && Number.isFinite(Number(value)) ? new Intl.NumberFormat('vi-VN', {maximumFractionDigits: 4}).format(Number(value)) : '—';
const title = {ridge:'Ridge', hist_gradient_boosting:'HistGradient Boosting', xgboost:'XGBoost', baseline:'Trung vị'};
const featureTitle = {brand_model:'Hãng và dòng xe', age_mileage:'Tuổi xe và số km', fuel:'Nhiên liệu', transmission:'Hộp số', body_type:'Kiểu dáng', origin:'Xuất xứ'};
function curveSvg(points, label, id){
  if(!points?.length)return '<p>Chưa có dữ liệu.</p>';
  const xs=points.map(p=>p.value),ys=points.map(p=>p.mean_prediction_vnd/1e6),xmin=Math.min(...xs),xmax=Math.max(...xs),ymin=Math.min(...ys),ymax=Math.max(...ys);
  const coords=points.map(p=>`${50+(p.value-xmin)/(xmax-xmin||1)*400},${175-(p.mean_prediction_vnd/1e6-ymin)/(ymax-ymin||1)*140}`).join(' ');
  return `<div class="chart model-chart" id="${escape(id)}" data-title="${escape(label)}"><svg role="img" aria-label="${escape(label)}" viewBox="0 0 500 220" class="model-curve"><path d="M50 25V175H460" fill="none" stroke="#9aaec0"/><polyline points="${coords}" fill="none" stroke="#147d8b" stroke-width="3"/><text x="50" y="198">${fmt(xmin)}</text><text x="410" y="198">${fmt(xmax)}</text><text x="2" y="35">${fmt(ymax)}</text><text x="2" y="175">${fmt(ymin)}</text><text x="200" y="217">${escape(label)}</text></svg></div>`;
}

function optionalMessage(status) {
  return status === 'stale' || status === 'invalid'
    ? 'Báo cáo bổ sung không hợp lệ hoặc không khớp với dataset và mô hình hiện tại.'
    : 'Chưa có báo cáo bổ sung phù hợp cho dataset này.';
}

function extendedRq1(data, status) {
  const n = data?.nonlinearity, cv = n?.group_cross_validation;
  if (!n || !cv || !Array.isArray(n.piecewise_slopes))
    return `<section class="panel"><div class="panel-body"><h2 class="panel-title">RQ1 · Phân tích mở rộng</h2><p>${optionalMessage(status)}</p></div></section>`;
  const rows = n.piecewise_slopes.map(v => `<tr><td>${escape(v.age_interval)} năm</td><td>${fmt(v.association_pct)}%</td><td>${fmt(v.confidence_interval_pct?.[0])}% đến ${fmt(v.confidence_interval_pct?.[1])}%</td></tr>`).join('');
  const brands = data.ols_main?.brand_slopes || [];
  return `<section class="panel"><div class="panel-header"><div><h2 class="panel-title">RQ1 · Liên hệ theo từng khoảng tuổi</h2><p class="panel-subtitle">Phân tích thăm dò trên ${fmt(n.rows)} tin train, xe ${fmt(n.age_range?.[0])}–${fmt(n.age_range?.[1])} năm tuổi.</p></div></div><div class="panel-body">
    <p>Mức chênh lệch giá rao ước tính khi tuổi xe tăng một năm, sau khi kiểm soát các đặc điểm trong mô hình:</p>
    <div class="table-wrap"><table><thead><tr><th>Khoảng tuổi</th><th>Liên hệ ước tính / năm</th><th>Khoảng tin cậy 95%</th></tr></thead><tbody>${rows}</tbody></table></div>
    <p>Kiểm tra chéo theo nhóm: MAE trên thang log giá của mô hình tuyến tính là <strong>${fmtLog(cv.mean_linear_mae_log)}</strong>, so với <strong>${fmtLog(cv.mean_piecewise_mae_log)}</strong> của mô hình chia đoạn. Các mốc tuổi được chọn sau khi xem dữ liệu, vì vậy đây là kết quả thăm dò; sai số này không có đơn vị triệu đồng.</p>
    <h3>Liên hệ theo hãng</h3><p class="chart-caption">Hệ số tương tác theo hãng; khoảng tin cậy không khẳng định mức mất giá của từng xe.</p>
    <div class="table-wrap"><table><thead><tr><th>Hãng</th><th>Số tin</th><th>Liên hệ / năm</th><th>Khoảng tin cậy 95%</th></tr></thead><tbody>${brands.map(v=>`<tr><td>${escape(v.brand)}</td><td>${fmt(v.n)}</td><td>${fmt(v.association_pct)}%</td><td>${fmt(v.confidence_interval_pct?.[0])}% đến ${fmt(v.confidence_interval_pct?.[1])}%</td></tr>`).join('')}</tbody></table></div>
    <p class="chart-caption">Đây là giá rao quan sát tại một thời điểm, không phải giá giao dịch hay bằng chứng nhân quả; các tin trùng chưa được nhận diện vẫn có thể ảnh hưởng kết quả.</p>
    </div></section>`;
}

function duplicateSensitivity(review, data, status) {
  if (!data?.fixed_test_sensitivity || !data?.new_split_rq2)
    return `<section class="panel"><div class="panel-body"><h2 class="panel-title">Kiểm tra độ nhạy với tin nghi trùng</h2><p>${optionalMessage(status)}</p></div></section>`;
  const m=data.metadata || {}, f=data.fixed_test_sensitivity, newTest=data.new_split_rq2.test_selected || {};
  const strong=(review?.labels?.bien_so_trung_trong_mo_ta || 0)+(review?.labels?.anh_cung_khung_hinh_va_mo_ta_giong || 0);
  const metrics=(name,v)=>`<tr><td>${escape(name)}</td><td>${fmt(v?.mae_million_vnd)}</td><td>${fmt(v?.mape_pct)}%</td><td>${fmt(v?.mdape_pct)}%</td><td>${fmt(v?.r2_log)}</td></tr>`;
  return `<section class="panel"><div class="panel-header"><div><h2 class="panel-title">Kiểm tra độ nhạy với tin nghi trùng</h2><p class="panel-subtitle">Thí nghiệm riêng; không dùng mô hình của thí nghiệm này trong form ước lượng.</p></div></div><div class="panel-body">
    ${review ? `<p>Đã rà soát ${fmt(review.pairs)} cặp nằm khác tập train/test; ${fmt(strong)} cặp có bằng chứng mạnh về ảnh hoặc nội dung trùng. Điều này chưa xác nhận độc lập là cùng một xe.</p>` : ''}
    <h3>So sánh trên cùng tập test gốc</h3><p>Giữ nguyên ${fmt(f.same_test_rows)} tin test, huấn luyện lại sau khi loại ${fmt(f.train_rows_removed_due_to_test_groups)} tin train thuộc các nhóm có liên kết nghi trùng với test.</p>
    <div class="table-wrap"><table><thead><tr><th>Mô hình</th><th>MAE (triệu)</th><th>MAPE</th><th>MdAPE</th><th>R² (log)</th></tr></thead><tbody>${metrics('Mô hình gốc',f.old_model_old_test)}${metrics('Huấn luyện lại sau khi loại tin',f.refit_after_train_removal_same_test)}</tbody></table></div>
    <p>Chênh lệch MAE (huấn luyện lại trừ gốc): <strong>${fmt(f.delta_new_minus_old?.mae_million_vnd)} triệu đồng</strong>. Các cặp được chọn rà soát sau khi đã xem cách chia tập nên kết quả chỉ mang tính thăm dò.</p>
    <h3>Thí nghiệm chia tập lại</h3><p>Chia theo nhóm nghi trùng: ${fmt(m.train)} tin train, ${fmt(m.test)} tin test; ${fmt(m.old_new_test_overlap)} tin xuất hiện trong cả hai tập test. Mô hình ${escape(title[data.new_split_rq2.selected_model] || data.new_split_rq2.selected_model)} đạt MAE ${fmt(newTest.mae_million_vnd)} triệu đồng và MAPE ${fmt(newTest.mape_pct)}%.</p>
    <p class="chart-caption">Tập test mới khác tập test gốc, vì vậy không thể quy chênh lệch điểm chỉ cho việc xử lý tin nghi trùng. Đánh giá độc lập cần dữ liệu chưa dùng và quy tắc ghép nhóm xác định trước.</p>
    </div></section>`;
}

function extendedRq2(data, status) {
  if (!data?.groups || !data?.target_title_screen)
    return `<section class="panel"><div class="panel-body"><h2 class="panel-title">RQ2 · Rà soát sai số</h2><p>${optionalMessage(status)}</p></div></section>`;
  const groups = data.groups, screen = data.target_title_screen;
  const table = (rows) => `<div class="table-wrap"><table><thead><tr><th>Nhóm</th><th>Số tin</th><th>Giá trung vị (triệu)</th><th>MAE mô hình (triệu)</th><th>MAE trung vị (triệu)</th><th>MAPE mô hình</th><th>MdAPE mô hình</th></tr></thead><tbody>${(rows||[]).map(v=>`<tr><td>${escape(v.group)}</td><td>${fmt(v.n)}</td><td>${fmt(v.median_actual_million_vnd)}</td><td>${fmt(v.mae_million_vnd)}</td><td>${fmt(v.baseline_mae_million_vnd)}</td><td>${fmt(v.mape_pct)}%</td><td>${fmt(v.mdape_pct)}%</td></tr>`).join('')}</tbody></table></div>`;
  return `<section class="panel"><div class="panel-header"><div><h2 class="panel-title">RQ2 · Rà soát sai số dự đoán</h2><p class="panel-subtitle">Phân tích mô tả sau khi đã xem tập test gốc gồm ${fmt(data.n)} tin; không phải đánh giá độc lập mới.</p></div></div><div class="panel-body">
    <p>Trong tập test này, ${fmt(data.within_10_pct)}% tin có sai số tương đối không quá 10%; ${fmt(data.within_20_pct)}% không quá 20%. Một phần trăm tin có sai số tuyệt đối lớn nhất đóng góp ${fmt(data.mae_contribution_top_1pct)}% tổng sai số tuyệt đối.</p>
    <h3>Theo giá rao</h3>${table(groups.price_band)}
    <h3>Theo tuổi xe</h3>${table(groups.age_band)}
    <h3>Theo tình trạng kilomet</h3>${table(groups.mileage_availability)}
    <h3>Theo nguồn</h3>${table(groups.source)}
    <h3>Theo hãng</h3>${table(groups.brand)}
    <p class="chart-caption">Chỉ hiển thị nhóm có ít nhất ${fmt(data.group_minimum_n)} tin. Các nhóm có cơ cấu giá và xe khác nhau; không suy ra nguyên nhân hoặc khẳng định nguồn nào tốt hơn. MAE tính theo triệu đồng, MAPE là sai số phần trăm trung bình và MdAPE là trung vị sai số phần trăm.</p>
    <h3>Kiểm tra tiêu đề có dấu hiệu giá thuê hoặc trả trước</h3>
    <p>Quét từ khóa phát hiện ${fmt(screen.train_flagged)} tin train và ${fmt(screen.test_flagged)} tin test cần đối chiếu. Từ khóa có thể xuất hiện trong tin bán hợp lệ; chưa thể kết luận hay tự xóa. Sau khi tạm bỏ ${fmt(screen.test_flagged)} tin được gắn cờ khỏi test, MAE mô hình là ${fmt(screen.unflagged?.mae_million_vnd)} triệu, MAPE ${fmt(screen.unflagged?.mape_pct)}%; baseline tương ứng ${fmt(screen.unflagged_baseline?.mae_million_vnd)} triệu và ${fmt(screen.unflagged_baseline?.mape_pct)}%. Đây chỉ là kiểm tra thăm dò trên tập test thay đổi; mô hình và tập train giữ nguyên.</p>
    <p class="chart-caption">Không phát hiện từ khóa không chứng minh giá đúng. Giá rao khác giá giao dịch; các tin nghi trùng chưa xác minh và sai lệch chọn mẫu có thể ảnh hưởng kết quả.</p>
    </div></section>`;
}

function filteredComparison(data, native) {
  if(!data)return `<section class="panel"><div class="panel-body"><h2 class="panel-title">RQ2 · So sánh bốn phương pháp</h2><p>Chưa có kết quả so sánh khớp với tập đã rà soát giá và phép chia. Các kết quả lịch sử không thay thế bảng này.</p></div></section>`;
  const methods=['baseline','ridge','hist_gradient_boosting',...(native?['hgb_native_nan']:[]),'xgboost'];
  const labels={baseline:'Trung vị theo nhóm',ridge:'Ridge',hist_gradient_boosting:'HistGradientBoosting · km trung vị',hgb_native_nan:'HistGradientBoosting · giữ NaN',xgboost:'XGBoost'};
  const rows=(set)=>methods.map(key=>{const x=set[key];return `<tr><td>${escape(labels[key])}</td><td>${fmt(x.mae_million_vnd)}</td><td>${fmt(x.mape_pct)}%</td><td>${fmt(x.mdape_pct)}%</td></tr>`;}).join('');
  const cv=native?{...data.cv,hgb_native_nan:native.cv}:data.cv;
  const test=native?{...data.test,hgb_native_nan:native.test}:data.test;
  const winner=methods.reduce((a,b)=>cv[b].mae_million_vnd<cv[a].mae_million_vnd?b:a,data.winner);
  const difference=test.baseline.mape_pct-test[winner].mape_pct;
  const h2=winner==='baseline'?'Baseline có MAE validation thấp nhất trong các cấu hình hiển thị; không kết luận mô hình ML vượt baseline.':
    `Chênh lệch MAPE (baseline trừ ${labels[winner]}) là ${fmt(difference)} điểm phần trăm; ${difference>=5?'đạt':'chưa đạt'} ngưỡng đề xuất 5 điểm phần trăm trong phép thử này.`;
  return `<section class="panel"><div class="panel-header"><div><h2 class="panel-title">RQ2 · So sánh bốn phương pháp</h2><p class="panel-subtitle">Phạm vi chính ${fmt(data.rows)} tin · ${fmt(data.train_rows)} train · ${fmt(data.test_rows)} test đã xem</p></div></div><div class="panel-body">
    <p>Baseline dùng trung vị giá theo nhóm xe. Ridge, HGB trung vị và XGBoost dùng kilomet trung vị train và cờ thiếu.${native?' HGB NaN giữ nguyên kilomet thiếu để cây tự xử lý.':''} Các cấu hình dùng cùng phép chia và 5 fold; chọn theo MAE validation, không chọn theo test. Phép thử HGB không dùng kilomet được trình bày riêng ở trên.</p>
    <h3>Validation · trung bình 5 fold</h3><div class="table-wrap"><table><thead><tr><th>Phương pháp</th><th>MAE (triệu)</th><th>MAPE</th><th>MdAPE</th></tr></thead><tbody>${rows(cv)}</tbody></table></div>
    <p class="chart-caption">Trung bình không trọng số qua 5 fold. ${escape(labels[winner]||winner)} có MAE thấp nhất trong ${methods.length} cấu hình hiển thị.</p>
    <h3>Test đã xem · kết quả thăm dò</h3><div class="table-wrap"><table><thead><tr><th>Phương pháp</th><th>MAE (triệu)</th><th>MAPE</th><th>MdAPE</th></tr></thead><tbody>${rows(test)}</tbody></table></div>
    <p><strong>Giả thuyết H2:</strong> ${h2} Test và bằng chứng nhóm nghi trùng đã được xem trước; kết luận chỉ mang tính thăm dò, chưa xác nhận trên test độc lập mới.</p>
    <p><strong>Đọc các chỉ số:</strong> MAE là sai số tuyệt đối trung bình tính bằng triệu đồng; MAPE là trung bình sai số tương đối và nhạy với giá rất thấp; MdAPE là trung vị của sai số tương đối. Chỉ số thấp hơn thường tốt hơn, nhưng mỗi chỉ số phản ánh một khía cạnh khác nhau.</p>
    <p class="chart-caption">Giá là giá rao, không phải giá giao dịch. Các bảng cũ trên dataset gốc có phạm vi khác và không so trực tiếp với bảng này.</p>
  </div></section>`;
}

export class ModelUI {
  constructor(){ this.cache = new Map(); this.loading = new Set(); }
  render(datasetId, rows){
    if(!this.cache.has(datasetId)){
      if(!this.loading.has(datasetId)) this.load(datasetId);
      return `<div id="model-content"><section class="panel"><div class="panel-body" role="status">Đang đọc kết quả mô hình…</div></section></div>`;
    }
    const data=this.cache.get(datasetId);
    if(data.error) return `<div id="model-content"><section class="panel"><div class="panel-body"><h2>Chưa có kết quả mô hình</h2><p>${escape(data.error)}</p><p>Chạy phân tích cho dataset này trước khi xem kết quả.</p></div></section></div>`;
    const {metadata:m,rq1,rq2,interpretation}=data;
    const list=(field)=>[...new Set(rows.map(row=>row[field]).filter(Boolean))].sort((a,b)=>String(a).localeCompare(String(b),'vi'));
    const maps={fuel:FUEL_LABELS,transmission:TRANSMISSION_LABELS,body_type:BODY_LABELS,origin:{domestic:'Lắp ráp trong nước',imported:'Nhập khẩu'}};
    const options=(field)=>'<option value="">Chưa biết</option>'+list(field).map(v=>`<option value="${escape(v)}">${escape(maps[field]?.[v]||v)}</option>`).join('');
    const importance=[...(data.rq1_extended?.model_importance?.permutation_importance || interpretation.permutation_importance)].sort((a,b)=>b.mae_increase_million_vnd-a.mae_increase_million_vnd);
    const alternatives = data.available_alternative_models || {};
    const median = data.mileage_median_model;
    const filtered = data.filtered_research;
    const comparison = data.filtered_model_comparison;
    const native = data.filtered_hgb_nan;
    return `<div id="model-content">
      <div class="page-header"><div><p class="eyebrow">NGHIÊN CỨU GIÁ RAO</p><h1>Mô hình và kết quả</h1><p class="page-description">Dataset nguồn ${escape(datasetId)}. Phạm vi chính đã rà soát giá và kết quả lịch sử được ghi riêng; các bảng mô hình không thay đổi theo bộ lọc.</p></div></div>
      ${filtered?`<section class="panel"><div class="panel-header"><div><h2 class="panel-title">RQ1 và RQ2 · Tập đã rà soát giá</h2><p class="panel-subtitle">${fmt(filtered.rows)} tin sau khi tạm loại tin giá đã duyệt · ${fmt(filtered.train_rows)} train · ${fmt(filtered.test_rows)} test</p></div></div><div class="panel-body"><p>RQ1: ${fmt(filtered.rq1_n)} tin train có kilomet hợp lệ, thuộc các hãng có ít nhất 300 tin train. Liên hệ giá rao theo một năm tuổi: <strong>${fmt(filtered.age.association_pct_per_year)}%</strong> (khoảng tin cậy 95%: ${fmt(filtered.age.ci95_pct[0])}% đến ${fmt(filtered.age.ci95_pct[1])}%). Với mức tham chiếu 60.000 km, tăng 10% kilomet tương ứng liên hệ ${fmt(filtered.log_mileage.association_pct_10pct_increase_at_60000km)}% theo mô hình. Đây là liên hệ có điều kiện, không chứng minh nhân quả.</p><h3>RQ2 · Cùng tập train và fold sau lọc</h3><div class="table-wrap"><table><thead><tr><th>Mô hình HistGradientBoosting</th><th>MAE 5 fold (triệu)</th><th>MAE test (triệu)</th><th>MAPE test</th></tr></thead><tbody>${[['Có kilomet · trung vị + cờ thiếu','median_mileage'],['Không dùng kilomet','no_mileage']].map(([label,key])=>`<tr><td>${label}</td><td>${fmt(filtered.cv[key])}</td><td>${fmt(filtered.test[key].mae_million_vnd)}</td><td>${fmt(filtered.test[key].mape_pct)}%</td></tr>`).join('')}</tbody></table></div><p class="chart-caption">Hai mô hình dùng cùng ${fmt(filtered.test_rows)} tin test đã được xem trước đó; kết quả test mang tính thăm dò. Bảng này chỉ so sánh hai cách dùng kilomet.</p></div></section>`:'<section class="panel"><div class="panel-body"><h2>RQ1 và RQ2 · Tập đã rà soát giá</h2><p>Chưa có kết quả khớp dữ liệu, danh sách giá và phép chia.</p></div></section>'}
      ${filteredComparison(comparison,native)}
      <details class="panel legacy-results"><summary>Kết quả lịch sử · dataset gốc ${fmt(Number(m.train)+Number(m.test))} tin</summary><p class="chart-caption">Các bảng, biểu đồ và chỉ số trong mục này dùng phép phân tích gốc, trước khi tạm loại giá; không so trực tiếp với tập đã rà soát.</p>
      <div class="metric-grid model-metrics">
        <article class="metric-card"><div class="metric-label">Mô hình được chọn ban đầu</div><div class="metric-value model-name">${escape(title[rq2.selected_model]||rq2.selected_model)}</div><div class="metric-note">Chọn theo MAE trung bình trên 5 fold</div></article>
        <article class="metric-card"><div class="metric-label">MAE mô hình</div><div class="metric-value">${fmt(rq2.test_selected.mae_million_vnd)} triệu</div><div class="metric-note">Sai lệch tuyệt đối trung bình trên tập test</div></article>
        <article class="metric-card"><div class="metric-label">MAE baseline</div><div class="metric-value">${fmt(rq2.test_baseline.mae_million_vnd)} triệu</div><div class="metric-note">Giá trung vị nhóm xe tương tự</div></article>
      </div>
      <section class="panel"><div class="panel-header"><div><h2 class="panel-title">Kết quả mô hình gốc</h2><p class="panel-subtitle">${fmt(m.train)} tin train · ${fmt(m.test)} tin test; đơn vị là giá rao bán.</p></div></div><div class="panel-body"><div class="table-wrap"><table><thead><tr><th>Cách dự đoán</th><th>MAE (triệu)</th><th>MAPE</th><th>MdAPE</th><th>R² (log)</th></tr></thead><tbody>${[['Trung vị',rq2.test_baseline],[title[rq2.selected_model]||rq2.selected_model,rq2.test_selected]].map(([name,v])=>`<tr><td>${escape(name)}</td><td>${fmt(v.mae_million_vnd)}</td><td>${fmt(v.mape_pct)}%</td><td>${fmt(v.mdape_pct)}%</td><td>${fmt(v.r2_log)}</td></tr>`).join('')}</tbody></table></div></div></section>
      <section class="panel"><div class="panel-header"><div><h2 class="panel-title">Chọn mô hình và sai số theo khoảng giá</h2><p class="panel-subtitle">Validation dùng 5 fold; bảng khoảng giá tính trên tập test sau khi đã chọn mô hình. Thiết bị yêu cầu cho XGBoost: ${escape(m.xgboost_device_requested||'cpu')}.</p></div></div><div class="panel-body"><div class="table-wrap"><table><thead><tr><th>Phương pháp</th><th>MAE validation trung bình (triệu)</th></tr></thead><tbody>${Object.entries(rq2.cross_validation).map(([key,folds])=>`<tr><td>${escape(title[key]||key)}</td><td>${fmt(folds.reduce((sum,x)=>sum+x.mae_million_vnd,0)/folds.length)}</td></tr>`).join('')}</tbody></table></div><h3>Sai số theo giá rao thực tế</h3><div class="table-wrap"><table><thead><tr><th>Khoảng giá</th><th>Số tin</th><th>MAE (triệu)</th><th>MAPE</th></tr></thead><tbody>${Object.entries(rq2.test_price_bands).map(([key,v])=>`<tr><td>${escape(({under_500m:'Dưới 500 triệu','500m_1b':'500 triệu – 1 tỷ','1b_2b':'1 – 2 tỷ',over_2b:'Từ 2 tỷ'})[key]||key)}</td><td>${fmt(v.n)}</td><td>${fmt(v.mae_million_vnd)}</td><td>${fmt(v.mape_pct)}%</td></tr>`).join('')}</tbody></table></div></div></section>
      <section class="panel"><div class="panel-header"><div><h2 class="panel-title">Tuổi xe và giá rao</h2><p class="panel-subtitle">Hồi quy OLS với các biến kiểm soát; dùng ${fmt(rq1.n)} tin train có kilomet sau sàng lọc.</p></div></div><div class="panel-body"><p>Mức chênh ước tính ứng với một năm tuổi: <strong>${fmt(rq1.association_pct_per_year)}%</strong> (khoảng tin cậy 95%: ${fmt(rq1.confidence_interval_pct[0])}% đến ${fmt(rq1.confidence_interval_pct[1])}%). Đây là mối liên hệ trong mẫu, không phải khấu hao thực tế hay quan hệ nhân quả.</p><h3>Độ quan trọng theo nhóm</h3><p class="chart-caption">Mức tăng MAE khi xáo trộn nhóm biến; phụ thuộc vào mô hình và không chứng minh nguyên nhân.</p><ul>${importance.map(v=>`<li>${escape(featureTitle[v.feature] || v.feature)}: ${fmt(v.mae_increase_million_vnd)} triệu đồng</li>`).join('')}</ul></div></section>
      ${extendedRq1(data.rq1_extended, data.supplemental_status?.rq1)}
      ${extendedRq2(data.rq2_extended, data.supplemental_status?.rq2)}
      ${duplicateSensitivity(data.duplicate_review, data.sensitivity, data.supplemental_status?.sensitivity)}
      <section class="panel"><div class="panel-header"><div><h2 class="panel-title">Liên hệ theo hãng và kiểm tra chéo</h2><p class="panel-subtitle">Hệ số trong mô hình tương tác, không phải mức mất giá thực tế của từng xe.</p></div></div><div class="panel-body"><div class="table-wrap"><table><thead><tr><th>Hãng</th><th>Số tin</th><th>Chênh lệch theo tuổi ước tính</th></tr></thead><tbody>${rq1.brand_slopes.map(v=>`<tr><td>${escape(v.brand)}</td><td>${fmt(v.n)}</td><td>${fmt(v.association_pct)}%</td></tr>`).join('')}</tbody></table></div><p class="chart-caption">Mức giảm R² khi bỏ từng nhóm biến khỏi OLS: ${rq1.drop_group_r2.map(v=>`${escape(v.feature)} ${fmt(v.delta_r2)}`).join(' · ')}. Các cách đo khác nhau có thể cho thứ hạng khác nhau.</p></div></section>
      <section class="panel"><div class="panel-header"><div><h2 class="panel-title">Quan hệ theo mô hình</h2><p class="panel-subtitle">Giá rao dự đoán trung bình (triệu đồng) khi thay đổi một biến; không chứng minh quan hệ nhân quả.</p></div></div><div class="panel-body model-curves">${curveSvg(interpretation.partial_dependence.car_age,'Tuổi xe (năm)','model-age-curve')}${curveSvg(interpretation.partial_dependence.mileage_for_analysis,'Số km','model-mileage-curve')}</div></section>
      ${data.review?`<section class="panel"><div class="panel-body"><h2 class="panel-title">Kiểm tra bổ sung</h2><p>${fmt(data.review.candidate_groups)} nhóm tin nghi trùng giữa các nguồn. ${data.duplicate_review ? `Đã rà soát ${fmt(data.duplicate_review.pairs)} cặp giữa train/test; các cặp còn lại chưa được xác minh đầy đủ.` : 'Chưa có kết quả xác minh phù hợp được hiển thị.'}</p><p>${data.review.temporal_split.available?`Chia theo thời gian: MAE ${fmt(data.review.temporal_split.model.mae_million_vnd)} triệu trên ${fmt(data.review.temporal_split.test)} tin sau mốc cắt. Đây là kiểm tra thăm dò trong giai đoạn thu thập ngắn.`:'Chưa đủ dữ liệu để so sánh theo thời gian.'}</p><h3>Giá rao trung vị theo tuổi xe</h3><p class="chart-caption">Triệu đồng; dữ liệu train, chỉ hiện nhóm có ít nhất 30 tin. Đây là quan sát mô tả, chưa kiểm soát các đặc điểm khác.</p>${curveSvg((data.review.age_median||[]).map(v=>({value:v.age,mean_prediction_vnd:v.median_vnd})),'Tuổi xe (năm)','model-median-curve')}</div></section>`:''}
      </details>
      ${median ? `<section class="panel"><div class="panel-header"><div><h2 class="panel-title">Mô hình kilomet trung vị</h2><p class="panel-subtitle">HistGradientBoosting · có kilomet và cờ thiếu</p></div></div><div class="panel-body"><p>Mô hình học từ ${fmt(median.train_rows)} tin train sau khi tạm loại ${fmt(median.excluded_train)} tin có giá cần rà soát. Trung vị kilomet của train là <strong>${fmt(median.training_mileage_median_km)} km</strong>; chỉ dùng khi không có kilomet hợp lệ.</p><p>MAE trung bình 5 fold: <strong>${fmt(median.cv_mean_mae_million_vnd)} triệu đồng</strong>. Trên ${fmt(median.test_rows)} tin test đã xem: MAE ${fmt(median.test_mae_million_vnd)} triệu, MAPE ${fmt(median.test_mape_pct)}%. Kết quả test mang tính thăm dò, không phải đánh giá độc lập mới.</p></div></section>` : ''}
      <section class="panel"><div class="panel-header"><div><h2 class="panel-title">Ước lượng giá rao</h2><p class="panel-subtitle">Chọn mô hình và cách xử lý km. Các lựa chọn được ghi rõ tập huấn luyện; giá chỉ để tham khảo.</p></div></div><div class="panel-body"><form id="model-predict-form" class="model-form">
        <label>Mô hình<select name="model_kind">${comparison?`<optgroup label="Tập đã rà soát giá · ${fmt(comparison.rows)} tin"><option value="reviewed_hgb_median" selected>HGB · km trung vị + cờ thiếu</option>${native?'<option value="reviewed_hgb_nan">HGB · giữ NaN</option>':''}<option value="reviewed_ridge">Ridge · km trung vị</option><option value="reviewed_xgboost">XGBoost · km trung vị</option><option value="reviewed_baseline">Baseline · trung vị giá theo nhóm</option></optgroup>`:median?'<optgroup label="Tập đã rà soát giá"><option value="mileage_median" selected>HGB · kilomet trung vị</option></optgroup>':''}<optgroup label="Mô hình lịch sử · dataset gốc"><option value="selected">${escape(title[rq2.selected_model]||rq2.selected_model)} · gốc</option>${['ridge','xgboost'].filter(kind=>alternatives[kind] && kind!==rq2.selected_model).map(kind=>`<option value="${kind}">${escape(title[kind])} · train gốc</option>`).join('')}</optgroup></select></label>
        <label>Hãng<input name="brand" list="model-brands" required><datalist id="model-brands">${list('brand').map(v=>`<option value="${escape(v)}"></option>`).join('')}</datalist></label>
        <label>Dòng xe<input name="model" list="model-models" required><datalist id="model-models">${list('model').map(v=>`<option value="${escape(v)}"></option>`).join('')}</datalist></label>
        <label>Tuổi xe (năm)<input name="car_age" type="number" min="0" max="80" step="1" required></label>
        <label>Năm sản xuất (cần cho baseline)<input name="year" type="number" min="1900" max="2100" step="1"></label>
        <label>Số km đã đi (để trống nếu chưa biết)<input name="mileage_for_analysis" type="number" min="1" max="2000000" step="1"></label>
        <label>Nhiên liệu<select name="fuel">${options('fuel')}</select></label><label>Hộp số<select name="transmission">${options('transmission')}</select></label>
        <label>Kiểu dáng<select name="body_type">${options('body_type')}</select></label><label>Xuất xứ<select name="origin">${options('origin')}</select></label>
        <button class="button button-primary" type="submit">Ước lượng</button><p id="model-prediction" role="status"></p></form></div></section>
      <div class="callout callout-warning"><p>Giá là giá rao, không phải giá giao dịch. Cặp tin nghi trùng giữa nguồn chưa được xác minh đầy đủ; mô hình không dùng để quyết định mua bán.</p></div></div>`;
  }
  async load(id){
    this.loading.add(id);
    try {const response=await fetch(`./api/model/results?dataset_id=${encodeURIComponent(id)}`,{cache:'no-store'});const data=await response.json();this.cache.set(id,response.ok?data:{error:data.error||'Không tải được kết quả.'});}
    catch(error){this.cache.set(id,{error:'Cần chạy dashboard bằng Python để xem kết quả mô hình.'});}
    finally{this.loading.delete(id);window.dispatchEvent(new CustomEvent('model-results-loaded',{detail:id}));}
  }
  async predict(form,datasetId){
    const result=form.querySelector('#model-prediction');result.textContent='Đang ước lượng…';
    try{
      const status=await fetch('./api/crawler/state',{cache:'no-store'});const config=await status.json();
      if(!status.ok||!config.token)throw new Error('Không kết nối được máy chủ dashboard.');
      const payload=Object.fromEntries(new FormData(form));payload.dataset_id=datasetId;
      if(payload.model_kind==='mileage_median')payload.model_version=this.cache.get(datasetId)?.mileage_median_model?.run_id;
      if(['reviewed_hgb_median','reviewed_ridge','reviewed_xgboost','reviewed_baseline'].includes(payload.model_kind))payload.model_version=this.cache.get(datasetId)?.filtered_model_comparison?.run_id;
      if(payload.model_kind==='reviewed_hgb_nan')payload.model_version=this.cache.get(datasetId)?.filtered_hgb_nan?.run_id;
      const response=await fetch('./api/model/predict',{method:'POST',headers:{'Content-Type':'application/json','X-Dashboard-Token':config.token},body:JSON.stringify(payload)});
      const data=await response.json();if(!response.ok)throw new Error(data.error||'Không ước lượng được.');
      const chosen=payload.model_kind==='selected' ? (this.cache.get(datasetId)?.rq2?.selected_model) : payload.model_kind;
      const reviewedLabels={reviewed_hgb_median:'HGB · km trung vị',reviewed_hgb_nan:'HGB · giữ NaN',reviewed_ridge:'Ridge · km trung vị',reviewed_xgboost:'XGBoost · km trung vị',reviewed_baseline:'Trung vị giá theo nhóm'};
      const chosenTitle=reviewedLabels[chosen]||(chosen==='mileage_median'?'HistGradientBoosting · kilomet trung vị':(title[chosen]||chosen));
      const mileageNote=chosen==='reviewed_baseline'?' Baseline dùng hãng, dòng, năm sản xuất và không dùng kilomet.':!payload.mileage_for_analysis?(chosen==='reviewed_hgb_nan'?' Số km chưa biết: mô hình giữ giá trị thiếu (NaN).':(['mileage_median','reviewed_hgb_median','reviewed_ridge','reviewed_xgboost'].includes(chosen)?' Số km chưa biết: mô hình sử dụng trung vị của tập huấn luyện.':'')):'';
      result.textContent=`Giá rao ước lượng (${chosenTitle}): ${fmt(data.price_vnd/1e6)} triệu đồng.${mileageNote} ${data.warning}`;
    }catch(error){result.textContent=error.message;}
  }
}
