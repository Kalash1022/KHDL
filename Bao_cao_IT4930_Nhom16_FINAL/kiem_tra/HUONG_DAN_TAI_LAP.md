# Hướng dẫn tái lập phân tích và biên dịch

## Phạm vi và tệp cần có

Phân tích dùng dataset `used-cars-v1-cefc90b244c173b6`, policy `price-policy-v1-29aa9dcabe7fe87e`, split `20261220T151559_563401Z` và ba thư mục kết quả `filtered_research/20261221T144206_599471Z`, `filtered_model_comparison/20261222T150612_293292Z`, `filtered_hgb_nan/20261223T042812_051826Z`. Phải có mô-đun dự án cùng phiên bản và những file dự đoán, mô hình baseline đã lưu; chỉ clone mã nguồn có thể không đủ. Mô hình joblib chỉ được nạp từ nguồn tin cậy. Danh sách đường dẫn, dung lượng và SHA-256 các đầu vào quan trọng nằm trong `ket_qua/nguon_du_lieu_va_ma_sha256.json`.

Các mô hình không được huấn luyện lại. Script kiểm tra hash, lấy số liệu CV đã lưu, tính lại OLS và thống kê từ dự đoán test đã xem. Giá trị test chỉ phục vụ mô tả thăm dò, không dùng để chọn mô hình.

Môi trường đã chạy: Windows; Python 3.11.9, numpy 2.4.6, pandas 3.1.2, scikit-learn 1.9.1, statsmodels 0.15.0, matplotlib 3.11.2, joblib 1.6.0, XGBoost 3.2.0 và XeLaTeX TeX Live 2026. Tên phông nguồn: Times New Roman, Arial, Consolas. Phiên bản đầy đủ và hash mã phân tích được ghi ở `ket_qua/phien_ban_va_nguon.json`.

## Chạy phân tích

Chọn thư mục đầu ra mới, tách khỏi mã dự án và dữ liệu; script có thể ghi đè kết quả trong thư mục đầu ra. Ví dụ lệnh PowerShell trên máy hiện tại, thay đường dẫn `FINAL_DIR` bằng thư mục chứa hồ sơ này:

```powershell
$final = 'D:\DATA\Bao_cao_IT4930_Nhom16_FINAL'
$out = Join-Path $env:TEMP ('IT4930_tai_lap_' + (Get-Date -Format 'yyyyMMdd_HHmmss'))
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:MPLCONFIGDIR = Join-Path $out 'mpl-cache'
& 'D:\DATA\.venv\Scripts\python.exe' -B -u `
  (Join-Path $final 'kiem_tra\phan_tich_final.py') `
  --project-root 'D:\DATA\.local-backup\khdl-main-kiem-thu-20261223' `
  --data-dir 'D:\DATA\data' `
  --output $out
```

Kiểm tra dòng `ANALYSIS_COMPLETE`, `ket_qua/kiem_tra_giao_nhom_truc_tiep.csv`, `ols_diagnostics_hc3.csv`, `test_phan_phoi_sai_so.csv` và provenance. Các giá trị floating point có thể thay đổi nhỏ giữa hệ thống; script dừng nếu hash đầu vào đã xác minh không khớp. Ảnh dashboard và PDP được kế thừa từ nguồn đã có, không phải do script này tạo.

## Biên dịch nguồn trong thư mục xuất riêng

```powershell
$final = 'D:\DATA\Bao_cao_IT4930_Nhom16_FINAL'
$build = Join-Path $env:TEMP ('IT4930_tex_' + (Get-Date -Format 'yyyyMMdd_HHmmss'))
New-Item -ItemType Directory -Path $build | Out-Null
$env:TEXMFVAR = Join-Path $build 'tex-cache'
$env:TEXMFCONFIG = Join-Path $build 'tex-config'
Push-Location (Join-Path $final 'nguon')
try {
  1..3 | ForEach-Object {
    & xelatex -interaction=nonstopmode -halt-on-error "-output-directory=$build" BAO_CAO_IT4930_NHOM16.tex
    if ($LASTEXITCODE -ne 0) { throw 'XeLaTeX failed' }
  }
} finally { Pop-Location }
```

Bản bàn giao đã được biên dịch lại từ bản sao nguồn sạch tại `kiem_tra/rebuild_ban_nop`; nội dung văn bản PDF tái biên dịch khớp bản nộp. Kiểm tra log nếu dùng hệ thống khác vì phông/gói LaTeX có thể khác.
