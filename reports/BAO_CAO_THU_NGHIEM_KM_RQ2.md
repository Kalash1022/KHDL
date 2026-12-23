# Thử nghiệm xử lý kilomet cho RQ2

> **Thử nghiệm tham khảo:** các bảng chính dùng dataset gốc 48.664 tin; phạm vi chính của dự án hiện là 48.607 tin sau rà soát giá. Đọc [đối chiếu phạm vi](PHAM_VI_KET_QUA_CHINH.md) trước khi sử dụng các kết quả dưới đây.

## Mục tiêu và dữ liệu

So sánh cách xử lý kilomet không dùng được trong bài toán dự đoán giá rao bán. Tập được dùng là `used-cars-v1-cefc90b244c173b6`, gồm 48.664 tin, **chưa áp dụng** tập loại 57 tin vào phân chia chính. `mileage_for_analysis` trống bao gồm cả thiếu số nguồn và các số chưa qua kiểm tra chất lượng; không đồng nghĩa tất cả đều không có số nguồn. Không dùng cột `mileage_estimated` đã tính trên toàn bộ dữ liệu.

Dùng lại split trong `duplicate_group_sensitivity/20261220T151559_563401Z`: train 38.922 tin và test 9.742 tin; các nhóm đã bổ sung liên kết từ 33 cặp có bằng chứng mạnh. Tập train được dùng cho 5 fold GroupKFold đã lưu, bao gồm 32.673 tin có và 6.249 tin không có kilomet phân tích; mỗi tin train xuất hiện đúng một lần ở validation. Split test và bằng chứng nhóm đã được xem trước đó: các kết quả test và permutation ở đây **có tính thăm dò**, không phải đánh giá độc lập chưa từng xem.

Chỉ chọn cấu hình theo **trung bình MAE của 5 fold validation**. Các phương án của cùng mô hình dùng cùng fold, cùng dữ liệu, cùng siêu tham số và mục tiêu `log(price)`. Ridge so sánh trung vị gốc + cờ, trung vị + log1p + cờ, theo tuổi + log1p + cờ, và bỏ kilomet. HistGradientBoosting/XGBoost so sánh trung vị + cờ, NaN nguyên bản, NaN + cờ, và bỏ kilomet. Theo tuổi là trung vị `km / tuổi` trên fold train nhân tuổi của xe; tuổi 0 dùng 0,5 trong phần tính giá trị điền. Nếu không có tỷ lệ hợp lệ, dùng trung vị kilomet train. Mọi thông số điền đều tính trên fold train, không tính từ validation/test.

## Kết quả 5 fold

MAE và RMSE tính bằng triệu đồng, MAPE tính bằng %. Giá trị sau `±` là **độ lệch chuẩn mẫu giữa 5 MAE của fold**, không phải khoảng tin cậy. Các số là trung bình không trọng số qua các fold; điểm nhóm có/không kilomet cũng là trung bình điểm nhóm của từng fold.

| Mô hình | Xử lý kilomet | MAE ± SD | RMSE | MAPE | Có km: MAE / MAPE | Không có km phân tích: MAE / MAPE |
|---|---|---:|---:|---:|---:|---:|
| Baseline trung vị nhóm | Không dùng km | 183,80 ± 10,21 | 640,90 | 36,88 | 183,99 / 35,60 | 182,72 / 43,49 |
| Ridge | Trung vị gốc + cờ | 185,96 ± 13,50 | 641,23 | 23,97 | 190,96 / 23,89 | 159,87 / 24,35 |
| Ridge | Trung vị + log + cờ | 186,05 ± 13,56 | 639,87 | 24,05 | 191,08 / 23,98 | 159,78 / 24,34 |
| Ridge | Theo tuổi + log + cờ | 186,06 ± 13,52 | 639,78 | 24,06 | 191,15 / 23,98 | 159,50 / 24,47 |
| Ridge | Bỏ km | 186,67 ± 13,39 | 641,97 | 24,07 | 191,96 / 23,87 | 159,05 / 25,05 |
| HistGradientBoosting | Trung vị gốc + cờ | 156,98 ± 11,01 | 550,95 | 20,38 | 160,06 / 20,25 | 140,90 / 21,01 |
| HistGradientBoosting | NaN | 156,75 ± 10,84 | 549,86 | 20,36 | 159,61 / 20,23 | 141,84 / 21,01 |
| HistGradientBoosting | NaN + cờ | 156,75 ± 10,84 | 549,86 | 20,36 | 159,61 / 20,23 | 141,84 / 21,01 |
| HistGradientBoosting | Bỏ km | **156,56 ± 11,82** | 543,26 | 20,48 | 160,81 / 20,27 | 134,33 / 21,57 |
| XGBoost | Trung vị gốc + cờ | 165,79 ± 10,07 | 575,39 | 21,56 | 168,87 / 21,44 | 149,82 / 22,15 |
| XGBoost | NaN | 166,01 ± 10,38 | 579,07 | 21,56 | 169,20 / 21,48 | 149,46 / 21,95 |
| XGBoost | NaN + cờ | 166,01 ± 10,38 | 579,07 | 21,56 | 169,20 / 21,48 | 149,46 / 21,95 |
| XGBoost | Bỏ km | 166,97 ± 10,50 | 575,84 | 21,64 | 171,48 / 21,43 | 143,46 / 22,73 |

HGB bỏ km có MAE trung bình thấp nhất theo tiêu chí chọn đã định; HGB NaN là cấu hình tốt nhất **có dùng km**. Chênh lệch giữa hai cấu hình là khoảng 0,19 triệu đồng trên MAE trung bình. MAPE và kết quả từng nhóm cho thứ tự khác, do đó không thể kết luận km không có ích hoặc bỏ km luôn tốt hơn. Hai cấu hình NaN có và không có cờ cho kết quả trùng nhau trong thí nghiệm này; điều đó không chứng minh cờ sẽ luôn vô ích với dữ liệu khác.

## Che thử kilomet đã biết

Ở mỗi fold, lấy các tin validation có kilomet hợp lệ, che số đó rồi ước lượng bằng thông số học từ fold train. Trên tổng 32.673 tin validation có kilomet:

| Ước lượng | MAE kilomet gộp có trọng số theo số tin |
|---|---:|
| Trung vị chung train | 43.349 km |
| Trung vị km/năm train × tuổi | 35.719 km |

Theo tuổi ước lượng gần số đã biết hơn trong phép thử này, nhưng không đồng nghĩa nó cải thiện dự đoán giá: Ridge theo tuổi + log có MAE giá gần như bằng Ridge trung vị + log. Các tin đã biết kilomet có thể khác tin thiếu kilomet thực tế; đây là phép kiểm tra thay thế, không đo trực tiếp sai số trên nhóm thực sự thiếu. Không ghi đè kilomet nguồn.

## Test đã xem và permutation

Chỉ hai cấu hình được chọn từ CV được fit lại trên toàn train để mô tả trên test đã xem:

| Cấu hình | Nhóm test | Số tin | MAE (triệu) | RMSE (triệu) | MAPE (%) |
|---|---|---:|---:|---:|---:|
| HGB bỏ km | Tất cả | 9.742 | 153,00 | 491,66 | 21,39 |
| HGB bỏ km | Có km phân tích | 8.243 | 156,64 | 467,23 | 21,29 |
| HGB bỏ km | Không có km phân tích | 1.499 | 132,98 | 608,69 | 21,94 |
| HGB NaN | Tất cả | 9.742 | 154,00 | 485,56 | 21,06 |
| HGB NaN | Có km phân tích | 8.243 | 157,36 | 461,95 | 20,88 |
| HGB NaN | Không có km phân tích | 1.499 | 135,57 | 599,00 | 22,03 |

Trên mẫu ngẫu nhiên cố định 2.000 tin test và 3 lần hoán vị, HGB NaN tăng MAE trung bình **227,44 triệu** khi hoán vị chung tuổi và kilomet; hoán vị riêng cột kilomet gốc làm tăng **17,39 triệu**. Với HGB bỏ km, hoán vị chung tăng **230,13 triệu**, nhưng trong mô hình này phép đó chỉ thay đổi tuổi được sử dụng, không đo ảnh hưởng của kilomet. Hoán vị kilomet di chuyển cả trạng thái thiếu, vì vậy kết quả riêng gồm cả thông tin số km và sự hiện diện của nó. Các kết quả là mức quan trọng đối với dự đoán của mô hình trong phép thử, không phải hiệu ứng nhân quả hay mức mất giá do chạy thêm km.

## Độ nhạy với 57 tin giá đã rà soát

Giữ nguyên cấu hình HGB bỏ km được chọn bằng CV trên tập ban đầu, loại 43 tin thuộc train và 14 tin thuộc test, sau đó so hai model trên **cùng 9.728 tin test còn lại**:

| Cách fit | MAE (triệu) | RMSE (triệu) | MAPE (%) |
|---|---:|---:|---:|
| Fit trên train ban đầu | 152,75 | 491,75 | 20,04 |
| Fit lại sau loại 43 tin train | 153,34 | 494,80 | 20,08 |

Đây là so sánh độ nhạy có kiểm soát test chung, không chọn model dựa trên test. Chênh lệch không chứng minh việc lọc làm mô hình tốt hay xấu trên dữ liệu mới. Việc loại 14 tin test cũng thay đổi thành phần đánh giá, nên không so trực tiếp kết quả này với bảng test đầy đủ như thể chỉ thay một điều kiện. 57 quyết định là rà soát theo quan sát đã kiểm tra, không tự khẳng định các tin khác hợp lệ.

## Tái lập

Tại thư mục gốc dự án trên Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_mileage_rq2_experiment.py -v
.\.venv\Scripts\python.exe -m car_data.mileage_rq2_experiment --dataset-id used-cars-v1-cefc90b244c173b6 --split-dir data\analysis\used-cars-v1-cefc90b244c173b6\duplicate_group_sensitivity\20261220T151559_563401Z --device cuda --price-exclusions data\analysis\used-cars-v1-cefc90b244c173b6\price_policy_versions\price-policy-v1-29aa9dcabe7fe87e\exclusions.csv
```

Có thể đổi `--device cuda` thành `--device cpu` nếu không có GPU CUDA; kết quả có thể khác nhẹ tùy thiết bị và phiên bản thư viện. Lệnh tạo thư mục timestamp mới, không ghi đè kết quả đã có. Muốn tái lập cần có dữ liệu observations đúng hash và split, group membership, exclusions được nêu trên. GPU được dùng cho XGBoost; thư viện báo chuyển dự đoán sang DMatrix do input nằm ở CPU.

Lượt báo cáo chạy trong 59,5 giây trên môi trường Python 3.11.9, pandas 3.1.2, scikit-learn 1.9.1, XGBoost 3.2.0. Hash script lúc bắt đầu và kết thúc trùng `33091bdadc2b557f06d7a2c1b8baeea902295c608087423ecbcc636dfffd1e78`. Script kiểm tra hash dataset, split, group membership và sự tách nhóm giữa train, test và từng fold.

Kết quả đầy đủ, dự đoán và mô hình nằm ở `data/analysis/used-cars-v1-cefc90b244c173b6/mileage_rq2_experiments/20261221T061530_369980Z/`; `results.json` chứa các fold và metadata, `test_predictions.csv` chứa dự đoán của hai cấu hình, `price_sensitivity_predictions.csv` chứa so sánh trên test chung. Các model joblib thí nghiệm được lưu riêng, không thay model dashboard. Đã kiểm tra mở lại cả hai model ở tiến trình Python mới và tái hiện chính xác dự đoán trên 200 tin.
