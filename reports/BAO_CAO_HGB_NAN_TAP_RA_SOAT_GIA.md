# HGB giữ kilomet thiếu trên tập đã rà soát giá

## Phạm vi và phương pháp

Thử nghiệm mới dùng dataset `used-cars-v1-cefc90b244c173b6`, tập giá đã rà soát `price-policy-v1-29aa9dcabe7fe87e` gồm **48.607 tin** và phép chia `20261220T151559_563401Z`: **38.879 tin train**, **9.728 tin test**. Năm fold giống bảng so sánh bốn phương pháp; mã băm ID train và validation được đối chiếu ở từng fold trước khi hiển thị. Tập test và bằng chứng tin nghi trùng đã được xem trước nên kết quả test là **thăm dò**.

HGB NaN giữ nguyên `NaN` trong `mileage_for_analysis` để cây HistGradientBoosting học hướng xử lý giá trị thiếu; không điền giá trị kilomet và không dùng cột `mileage_estimated` cho EDA. Các trường đầu vào, tham số HGB, giá trị đích log giá và phép chia tương ứng với thí nghiệm trung vị. Cách tiền xử lý số là một phần của phương án thử: nhánh NaN chuyển tuổi và km trực tiếp tới cây, còn nhánh trung vị điền, thêm cờ thiếu và chuẩn hóa. Không kết luận sự chênh lệch là tác động riêng của một thao tác hay là quan hệ nhân quả.

## Kết quả

MAE và RMSE theo triệu đồng; CV là trung bình không trọng số của 5 fold. Chỉ so sánh mô tả các cấu hình cố định đã thử, không khẳng định mô hình tối ưu hoặc hơn hẳn trên tập độc lập.

| Cấu hình | MAE CV | MAPE CV | MAE test đã xem | MAPE test đã xem |
|---|---:|---:|---:|---:|
| HGB · kilomet trung vị + cờ thiếu | 156,88 | 19,32% | 152,82 | 19,81% |
| HGB · giữ NaN | 157,05 | 19,27% | 153,24 | 19,81% |

HGB trung vị có MAE CV thấp hơn khoảng **0,17 triệu đồng** trong phép thử này; HGB NaN có MAPE CV thấp hơn khoảng **0,05 điểm phần trăm**. Chênh lệch nhỏ và thứ tự phụ thuộc thước đo. Không chọn mô hình theo kết quả test.

Kết quả và tệp mô hình mới: `reports/filtered_hgb_nan/20261223T042812_051826Z/`. Thư mục này có `model.joblib`, `results.json` và dự đoán test theo ID. Bốn phương pháp hiện có vẫn ở `reports/filtered_model_comparison/20261222T150612_293292Z/`; các tệp cũ không được thay thế.

## Dashboard

Tại **Mô hình và kết quả → Ước lượng giá rao**, nhóm lựa chọn tập 48.607 tin gồm HGB trung vị, HGB giữ NaN, Ridge, XGBoost và baseline trung vị giá. Các phiên bản lịch sử được ghi riêng. Với baseline, cần nhập thêm **năm sản xuất**; baseline dùng hãng, dòng, năm, lùi về nhóm rộng hơn khi ít mẫu và không sử dụng kilomet. Mô hình ML dùng tuổi xe; năm sản xuất trong form chỉ dùng cho baseline.

Các lựa chọn mới chỉ xuất hiện khi dataset, tập giá, split, dự đoán và mô hình khớp mã băm; HGB NaN còn được đối chiếu ID của cả 5 fold với bảng bốn phương pháp. Dashboard pin mã phiên bản khi gửi dự đoán và từ chối phiên bản cũ/không khớp. Không tự huấn luyện lại hoặc âm thầm dùng mô hình tập cũ khi tập đã rà soát không khả dụng.

Chạy từ thư mục gốc của bản clone, sau khi cài `requirements.txt` và `requirements-models.txt`:

```powershell
& '.\.venv\Scripts\python.exe' -m car_data dashboard --data-dir data --port 8501
```

Mở `http://127.0.0.1:8501/` và chọn dataset tương ứng. Nếu cổng đang được dùng bởi phiên bản cũ, dừng phiên bản đó hoặc chọn một cổng khác như `--port 8502`.

Để huấn luyện lại vào một thư mục kết quả mới:

```powershell
& '.\.venv\Scripts\python.exe' -m car_data.filtered_hgb_nan --data-dir data --dataset-id used-cars-v1-cefc90b244c173b6 --split-dir data\analysis\used-cars-v1-cefc90b244c173b6\duplicate_group_sensitivity\20261220T151559_563401Z --policy-dir data\analysis\used-cars-v1-cefc90b244c173b6\price_policy_versions\price-policy-v1-29aa9dcabe7fe87e --output-root reports\filtered_hgb_nan
```
