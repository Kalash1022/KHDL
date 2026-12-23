# So sánh bốn phương pháp dự đoán trên 48.607 tin

## Dữ liệu và cách so sánh

- Nguồn: dataset `used-cars-v1-cefc90b244c173b6`; tập dẫn xuất `price-policy-v1-29aa9dcabe7fe87e` tạm loại 57 quan sát đã duyệt, còn **48.607 tin**.
- Dùng lại nhóm nghi trùng và split `20261220T151559_563401Z`: **38.879 train**, **9.728 test** sau lọc. Tập train được đánh giá bằng cùng 5 fold theo nhóm. Các phương pháp dùng chính xác cùng dòng train và validation trong từng fold.
- So sánh bốn cấu hình cố định: baseline trung vị giá theo nhóm; Ridge; HistGradientBoosting (HGB); XGBoost. Ba mô hình ML dùng cùng các biến số và phân loại, cùng tiền xử lý trung vị train + cờ thiếu kilomet, cùng mục tiêu log giá như `make_model`. Baseline dùng trung vị giá train theo hãng–dòng–năm, lùi về nhóm rộng hơn khi thiếu mẫu; không dùng kilomet.
- Tiền xử lý được fit trên phần train của từng fold. Thông số ML được giữ cố định; XGBoost huấn luyện bằng CUDA, dự đoán bằng CPU. Chọn theo **MAE trung bình không trọng số của 5 fold**; không chọn theo test.
- Bộ chia và test đã được xem trước đó, và bằng chứng nhóm có liên quan tới phép chia cũ. Mọi kết quả test dưới đây là **thăm dò**, không phải đánh giá độc lập mới. 57 quyết định loại không xác nhận những tin còn lại đã sạch hoàn toàn.

## Cross-validation trên train

Các giá trị là trung bình không trọng số qua 5 fold; `±` là độ lệch chuẩn mẫu của MAE giữa các fold, không phải khoảng tin cậy. MAE, RMSE tính bằng triệu đồng; MAPE, MdAPE tính bằng phần trăm.

| Phương pháp | MAE ± SD | RMSE | MAPE | MdAPE |
|---|---:|---:|---:|---:|
| Baseline trung vị theo nhóm | 183,73 ± 10,39 | 641,02 | 35,79% | 9,33% |
| Ridge | 185,82 ± 13,48 | 641,09 | 22,86% | 12,69% |
| HistGradientBoosting · trung vị + cờ thiếu | **156,88 ± 11,90** | **551,00** | **19,32%** | 10,92% |
| XGBoost | 165,77 ± 10,64 | 575,67 | 20,53% | 12,27% |

HGB có MAE trung bình thấp nhất **trong bốn cấu hình được so sánh**. Baseline có MdAPE thấp nhất, nên không thể nói HGB tốt nhất với mọi chỉ số. Thí nghiệm trước trên cùng tập đã rà soát cho HGB **không dùng kilomet** MAE 156,06 triệu; bảng hiện tại giữ cấu hình trung vị + cờ thiếu theo hướng đã chọn, không khẳng định nó thắng mọi cấu hình hay là mô hình tối ưu toàn cục.

## Test đã xem — chỉ để tham khảo

| Phương pháp | MAE (triệu) | RMSE (triệu) | MAPE | MdAPE | R² trên log giá |
|---|---:|---:|---:|---:|---:|
| Baseline trung vị theo nhóm | 162,34 | 549,12 | 34,31% | **8,70%** | 0,790 |
| Ridge | 180,52 | 560,78 | 23,77% | 12,57% | 0,866 |
| HistGradientBoosting · trung vị + cờ thiếu | **152,82** | 497,72 | **19,81%** | 10,59% | **0,902** |
| XGBoost | 162,04 | **475,32** | 21,12% | 12,00% | 0,891 |

HGB có MAPE thấp hơn baseline khoảng **14,50 điểm phần trăm**, vượt ngưỡng H2 đề xuất là 5 điểm phần trăm trên phép thử này. Vì test và một số quyết định đã được xem trước, đây là **kết quả thăm dò, chưa xác nhận H2 trên tập kiểm tra độc lập mới**. MAPE nhạy với giá rao rất thấp. XGBoost có RMSE thấp nhất trong bảng test, còn baseline có MdAPE thấp nhất.

### MAE theo khoảng giá rao trên cùng test

| Khoảng giá | Số tin | Baseline | Ridge | HGB | XGBoost |
|---|---:|---:|---:|---:|---:|
| Dưới 500 triệu | 5.001 | 81,90 | 58,98 | **46,38** | 51,31 |
| 500 triệu đến dưới 1 tỷ | 2.969 | 101,57 | 109,14 | **94,46** | 101,60 |
| 1 tỷ đến dưới 2 tỷ | 1.047 | 243,26 | **238,62** | 259,33 | 260,42 |
| Từ 2 tỷ | 711 | **862,69** | 1.247,88 | 988,38 | 1.048,40 |

Đơn vị các cột phương pháp: triệu đồng. Các nhóm có cơ cấu xe và mức giá khác nhau. Baseline có MAE thấp hơn HGB ở hai khoảng từ 1 tỷ; không nên dùng kết quả tổng thể để khẳng định HGB tốt hơn ở mọi phân khúc.

## Tệp, kiểm tra và tái lập

Các mô hình `baseline.joblib`, `ridge.joblib`, `hist_gradient_boosting.joblib`, `xgboost.joblib`, dự đoán trên từng tin và kết quả từng fold được lưu trong `reports/filtered_model_comparison/20261222T150612_293292Z/`. `results.json` lưu mã băm dataset, tập loại, split, mã, mô hình và dự đoán; ghi cả phiên bản thư viện và cấu hình thiết bị. Đã nạp lại cả bốn mô hình, kiểm tra hash và so sánh 200 dự đoán đầu: ba mô hình khớp tại độ chính xác in ra; XGBoost có chênh lệch số học tối đa 144 đồng, nằm trong ngưỡng kiểm tra tương đối `1e-6`.

Từ thư mục làm việc `D:\DATA\.local-backup\worktrees\mileage-median`:

```powershell
& 'D:\DATA\.venv\Scripts\python.exe' -m car_data.filtered_model_comparison --data-dir D:\DATA\data --dataset-id used-cars-v1-cefc90b244c173b6 --split-dir D:\DATA\data\analysis\used-cars-v1-cefc90b244c173b6\duplicate_group_sensitivity\20261220T151559_563401Z --policy-dir D:\DATA\data\analysis\used-cars-v1-cefc90b244c173b6\price_policy_versions\price-policy-v1-29aa9dcabe7fe87e --output-root reports\filtered_model_comparison --device cuda
```

Có thể dùng `--device cpu` nếu môi trường không hỗ trợ CUDA; kết quả có thể khác do môi trường và thiết bị. Mỗi lần chạy tạo thư mục mới; không ghi đè dataset hoặc mô hình cũ. Dashboard hiển thị bảng này trong **Mô hình và kết quả** khi dataset, tập rà soát giá, phép chia, dự đoán và các tệp mô hình khớp với kết quả đã lưu. Bảng HGB có/không kilomet và kết quả lịch sử được ghi phạm vi riêng.
