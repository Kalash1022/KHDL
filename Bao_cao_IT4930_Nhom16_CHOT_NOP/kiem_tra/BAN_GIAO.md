# Hồ sơ chốt bản nộp IT4930

## Tệp chính

- `ban_nop/BAO_CAO_IT4930_NHOM16_CHOT_NOP.pdf`: bản báo cáo 17 trang.
- `nguon/BAO_CAO_IT4930_NHOM16.tex`, `nguon/assets/`, `nguon/hinh/`: nguồn LaTeX và toàn bộ hình sử dụng.
- `nguon/ve_lai_hinh.py` và `nguon/du_lieu_hinh/`: script và các bảng số đã lưu dùng để vẽ lại Hình 2, 3, 4. Script chỉ đọc bảng, không huấn luyện hay tính lại thí nghiệm. CSV PDP được kiểm tra SHA-256 theo manifest cũ trước khi vẽ.
- `kiem_tra/hash_truoc.json`, `hash_sau.json`, `hash_pdp_truoc.json`, `kiem_tra_bao_toan.json`: chứng cứ kiểm tra tệp gốc; `kiem_tra/trang/final-*.png` là ảnh 17 trang sau lần biên dịch cuối.

## Chỉnh sửa

Hình 8 và Bảng 3: phân biệt mô hình gốc 31.604 tin trong ảnh với KTC HC3 của phân tích độ nhạy 31.600 tin; giữ hai ô “Chưa tin cậy” và nguyên ảnh dashboard. Làm rõ giá trung bình 795,1 triệu, tiêu chí MAE validation/MAPE H2, HGB không dùng kilomet, kết luận định lượng và nơi nhóm lưu các kết quả phân tích. Chú thích đường trung vị ở Hình 1; vẽ lại Hình 2–4 từ bảng đã lưu với bố cục dọc và nhãn lớn hơn. Không thay đổi dữ liệu, phép chia, mô hình hay các số liệu thực nghiệm.

Đã biên dịch XeLaTeX ba lượt, kiểm tra trực quan 17 trang, không phát hiện tràn lề, ký tự thiếu hoặc tham chiếu chưa giải quyết trong log cuối. Kiểm tra 218 tệp bản FINAL gốc và hai tệp PDP gốc theo SHA-256 trước/sau: không thay đổi. Tập test đã được xem nên H2 vẫn là kết quả thăm dò; chưa có tập đánh giá độc lập. Chưa xác minh giới hạn số trang của học phần; báo cáo hiện 17 trang.

## Biên dịch lại

Yêu cầu XeLaTeX, Times New Roman, Arial và Consolas. Từ PowerShell, chạy trong thư mục `nguon`; chọn thư mục đầu ra rỗng để giữ nguồn sạch:

```powershell
$base = 'D:\DATA\Bao_cao_IT4930_Nhom16_CHOT_NOP'
$build = Join-Path $base 'kiem_tra\build_moi'
New-Item -ItemType Directory -Path $build -ErrorAction Stop | Out-Null
$env:TEXMFVAR = Join-Path $build 'tex-cache'
$env:TEXMFCONFIG = Join-Path $build 'tex-config'
Push-Location (Join-Path $base 'nguon')
try {
  1..3 | ForEach-Object {
    & xelatex -interaction=nonstopmode -halt-on-error "-output-directory=$build" BAO_CAO_IT4930_NHOM16.tex
    if ($LASTEXITCODE -ne 0) { throw 'Biên dịch XeLaTeX thất bại' }
  }
} finally { Pop-Location }
```

Muốn vẽ lại riêng ba hình, dùng Python với pandas và matplotlib chạy `nguon/ve_lai_hinh.py`; script ghi đè ba hình tương ứng trong bản sao hiện tại, vì vậy hãy sao chép thư mục `nguon` sang thư mục làm việc mới trước khi chạy nếu muốn giữ bản đã bàn giao.
