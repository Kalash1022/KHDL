# Báo cáo thử nghiệm xử lý kilomet không đủ điều kiện

**Dự án:** Phân tích dữ liệu và dự đoán giá xe cũ  
**Dataset:** `used-cars-v1-cefc90b244c173b6`  
**Ngày thực hiện:** 21/12/2026  
**Mục đích:** Cung cấp phương pháp, kết quả và giới hạn của thử nghiệm để người nhận có thể đánh giá độc lập.

## 1. Tóm tắt

Dự án đã thử nghiệm các cách xử lý số kilomet không đủ điều kiện phân tích, gồm điền trung vị kèm cờ thiếu, điền theo tuổi xe, giữ giá trị thiếu cho mô hình cây và bỏ biến kilomet. Kết quả cho thấy:

- HistGradientBoosting không dùng kilomet có MAE kiểm định chéo trung bình thấp nhất: **156,56 triệu đồng**. Phương án giữ giá trị thiếu `NaN` đạt **156,75 triệu đồng**. Chênh lệch nhỏ, chưa đủ để kết luận nên bỏ kilomet.
- Khi giả lập che kilomet của xe vốn có số hợp lệ, sai số ước lượng kilomet trung bình là khoảng **43.349 km** với trung vị chung và **35.719 km** với phương án theo tuổi. Điều đó chưa chứng minh phương án theo tuổi tốt hơn cho những xe thực sự thiếu số km hoặc cải thiện dự đoán giá.
- Phân tích hồi quy cho thấy hệ số liên hệ giữa tuổi và giá rao không thay đổi lớn giữa các công thức đã thử. Đây là **liên hệ có điều kiện**, không chứng minh mức khấu hao hay quan hệ nhân quả.
- Đã kiểm tra riêng ảnh hưởng của **57 tin có giá cần rà soát**. Kết quả chỉ mang tính độ nhạy trên các tin đã đối chiếu, không xác nhận các giá còn lại đều chính xác.

**Giới hạn quan trọng:** Tập test và bằng chứng nhóm nghi trùng đã được xem trong các phân tích trước. Kết quả trên test trong báo cáo này là **thăm dò**, không phải đánh giá độc lập mới.

## 2. Dữ liệu và vấn đề kilomet

Dataset có **48.664 tin rao bán**. Giá được phân tích là giá rao, không phải giá giao dịch thực tế.

| Tình trạng `mileage_for_analysis` | Số tin | Ghi chú |
| --- | ---: | --- |
| Có kilomet đủ điều kiện phân tích | 40.916 | Dùng được theo quy tắc sàng lọc hiện tại |
| Không có kilomet đủ điều kiện | 7.748 | Bao gồm thiếu, số 0 chưa xác minh, mâu thuẫn và giá trị cần rà soát |

**Không coi toàn bộ 7.748 tin là thiếu kilomet gốc.** Một phần có số km trong nguồn nhưng bị để trống ở trường phân tích do cần kiểm tra thêm.

| Thông tin mô tả | Có kilomet đủ điều kiện | Không có kilomet đủ điều kiện |
| --- | ---: | ---: |
| Số tin | 40.916 | 7.748 |
| Tuổi xe trung vị | 5 năm | 7 năm |
| Giá rao trung vị | 510 triệu đồng | 388 triệu đồng |

Trong 4.550 tin có trạng thái số 0 chưa xác minh, có **261 tin** là xe có tuổi tính theo chênh lệch năm từ 0–1 năm. Chưa có đủ bằng chứng để coi các số 0 này là kilomet thật. Các khác biệt giữa hai nhóm là mô tả, không xác định được nguyên nhân thiếu hoặc không đủ điều kiện.

## 3. Cách thiết kế thí nghiệm

### 3.1. Phân chia dữ liệu

- Sử dụng cách chia đã lưu trong `duplicate_group_sensitivity/20261220T151559_563401Z`: **38.922 tin train** và **9.742 tin test**.
- Nhóm chia đã bổ sung liên kết từ 33 cặp tin có bằng chứng nghi trùng mạnh. Các cặp này chưa nhất thiết được xác nhận là cùng một xe.
- Trên train, dùng cùng **5 fold GroupKFold** để so sánh các phương án. Thống kê dùng để điền kilomet chỉ được học từ phần train của từng fold.
- Chọn cấu hình theo **MAE trung bình của 5 fold**. Các kết quả test trình bày riêng để tham khảo vì test đã từng được xem.
- Dataset thử nghiệm chính vẫn gồm 57 tin giá đã được đề xuất tạm loại. Phép kiểm tra độ nhạy khi loại các tin này được trình bày ở mục 7.

### 3.2. Các phương án

1. **Trung vị + cờ thiếu:** điền số km còn trống bằng trung vị học từ train, đồng thời có biến cho biết km ban đầu không dùng được.
2. **Theo tuổi + cờ thiếu:** tính trung vị `kilomet / tuổi xe` từ train, nhân với tuổi của xe cần điền, rồi biến đổi `log1p(km)` cho Ridge. Với tuổi tính ra bằng 0, thử nghiệm dùng giá trị 0,5 để tính số km điền; đây là giả định kỹ thuật.
3. **Giữ `NaN`:** đưa giá trị thiếu vào HistGradientBoosting hoặc XGBoost để mô hình xử lý.
4. **Giữ `NaN` + cờ thiếu:** thử thêm cờ riêng cho mô hình cây.
5. **Không dùng kilomet:** bỏ biến kilomet để làm đối chứng.

Tập trung vị theo nhóm xe được lưu trong cột `mileage_estimated` **không được dùng** trong các mô hình thử nghiệm này vì cột đó đã được tính trên toàn dataset. Kilomet nguồn không bị ghi đè.

## 4. Kết quả dự đoán giá — RQ2

Các chỉ số dưới đây là **trung bình không trọng số của 5 fold**. MAE và RMSE tính bằng triệu đồng; MAPE tính bằng phần trăm. Phần `±` là độ lệch chuẩn MAE giữa các fold, không phải khoảng tin cậy.

| Mô hình | Cách xử lý kilomet | MAE ± SD | RMSE | MAPE |
| --- | --- | ---: | ---: | ---: |
| Baseline trung vị nhóm | Không dùng km | 183,80 ± 10,21 | 640,90 | 36,88% |
| Ridge | Trung vị gốc + cờ | 185,96 ± 13,50 | 641,23 | 23,97% |
| Ridge | Trung vị + log + cờ | 186,05 ± 13,56 | 639,87 | 24,05% |
| Ridge | Theo tuổi + log + cờ | 186,06 ± 13,52 | 639,78 | 24,06% |
| Ridge | Không dùng km | 186,67 ± 13,39 | 641,97 | 24,07% |
| HistGradientBoosting | Trung vị gốc + cờ | 156,98 ± 11,01 | 550,95 | 20,38% |
| HistGradientBoosting | Giữ `NaN` | 156,75 ± 10,84 | 549,86 | 20,36% |
| HistGradientBoosting | Giữ `NaN` + cờ | 156,75 ± 10,84 | 549,86 | 20,36% |
| HistGradientBoosting | Không dùng km | **156,56 ± 11,82** | 543,26 | 20,48% |
| XGBoost | Trung vị gốc + cờ | 165,79 ± 10,07 | 575,39 | 21,56% |
| XGBoost | Giữ `NaN` | 166,01 ± 10,38 | 579,07 | 21,56% |
| XGBoost | Giữ `NaN` + cờ | 166,01 ± 10,38 | 579,07 | 21,56% |
| XGBoost | Không dùng km | 166,97 ± 10,50 | 575,84 | 21,64% |

**Diễn giải:** Phương án HistGradientBoosting không dùng km được chọn theo MAE trung bình của các fold. HistGradientBoosting giữ `NaN` là cấu hình tốt nhất có dùng km theo cùng tiêu chí. Kết quả thay đổi theo chỉ số và nhóm dữ liệu; không thể từ bảng này kết luận kilomet không có ích hoặc một cách xử lý luôn tốt hơn.

### 4.1. Test đã xem — kết quả thăm dò

| Cấu hình | Nhóm test | Số tin | MAE (triệu đồng) | MAPE |
| --- | --- | ---: | ---: | ---: |
| HistGradientBoosting không dùng km | Tất cả | 9.742 | 153,00 | 21,39% |
| HistGradientBoosting không dùng km | Có km phân tích | 8.243 | 156,64 | 21,29% |
| HistGradientBoosting không dùng km | Không có km phân tích | 1.499 | 132,98 | 21,94% |
| HistGradientBoosting giữ `NaN` | Tất cả | 9.742 | 154,00 | 21,06% |

Hai nhóm có và không có km khác nhau về đặc điểm giá và tuổi, vì vậy không nên diễn giải chênh lệch MAE giữa hai nhóm là ảnh hưởng nhân quả của việc thiếu km.

### 4.2. Che thử kilomet đã biết

Ở mỗi fold, che số km của các tin validation vốn có km đủ điều kiện, rồi ước lượng bằng thống kê từ train. Trên tổng 32.673 lượt tin validation có km:

| Phương pháp ước lượng | MAE kilomet xấp xỉ |
| --- | ---: |
| Trung vị chung của train | 43.349 km |
| Trung vị km/năm của train × tuổi xe | 35.719 km |

Đây là phép kiểm tra thay thế. Các xe có km để che giả lập có thể khác những xe thực sự không có km đủ điều kiện, nên chưa thể suy kết quả này trực tiếp cho nhóm thiếu thực tế.

## 5. Liên hệ tuổi xe với giá — RQ1

Các mô hình hồi quy OLS chỉ được fit trên train. Các biến kiểm soát gồm hãng, nhiên liệu, hộp số, kiểu dáng và xuất xứ; chỉ xét hãng có ít nhất 300 tin trong train. Khoảng tin cậy 95% dùng HC3.

| Mẫu và công thức | Số tin | Liên hệ theo tuổi ước tính | Khoảng tin cậy 95% |
| --- | ---: | ---: | ---: |
| Km đủ điều kiện, có log kilomet | 31.639 | −7,475% | [−7,644%; −7,305%] |
| Cùng mẫu trên, bỏ kilomet | 31.639 | −7,633% | [−7,778%; −7,488%] |
| Mẫu rộng, bỏ kilomet | 37.644 | −7,661% | [−7,786%; −7,536%] |
| Cùng mẫu rộng, có log kilomet và cờ thiếu | 37.644 | −7,500% | [−7,641%; −7,360%] |

Các tỷ lệ là liên hệ có điều kiện với giá rao theo đặc tả mô hình. Không được diễn giải trực tiếp thành xe mất giá từng ấy phần trăm mỗi năm. Trong mô hình có cờ thiếu, số 0 ở thang log là giá trị giữ chỗ toán học, không phải kilomet thật.

Mỗi công thức có 2–4 quan sát leverage gần 1 liên quan tới các mức phân loại hiếm. Kiểm tra lại sau khi bỏ riêng các quan sát đó cho hệ số tuổi và khoảng HC3 gần như không đổi trong lần chạy này. Kiểm tra này không loại trừ thiên lệch chọn mẫu hay ảnh hưởng của tin trùng.

## 6. Độ quan trọng dự đoán của kilomet

Trên mô hình HistGradientBoosting tốt nhất **có dùng kilomet**, việc hoán vị cột kilomet gốc trên mẫu 2.000 tin test, lặp 3 lần, làm MAE tăng trung bình khoảng **17,39 triệu đồng**. Phép hoán vị cũng di chuyển trạng thái thiếu và có thể tạo tổ hợp tuổi–km không thực tế.

Đây là độ quan trọng đối với dự đoán trong phép thử đó, không phải giá xe thay đổi 17,39 triệu đồng do kilomet. Ở mô hình không dùng kilomet, phép hoán vị chung tuổi và kilomet chỉ tác động đến biến tuổi mà mô hình sử dụng.

## 7. Kiểm tra độ nhạy với 57 tin giá đã rà soát

Trong tập chia đang dùng, **43 tin** thuộc train và **14 tin** thuộc test. Với RQ1, bỏ các tin train này làm hệ số tuổi của bốn công thức thay đổi khoảng **−0,0076 đến −0,0155 điểm phần trăm**, với danh mục hãng được cố định trước khi lọc.

Với RQ2, giữ nguyên cấu hình đã chọn bằng CV, so sánh trên **cùng 9.728 tin test** sau khi loại 14 tin test đã duyệt:

| Cách fit | MAE (triệu đồng) | MAPE |
| --- | ---: | ---: |
| Fit trên train ban đầu | 152,75 | 20,04% |
| Fit lại sau khi loại 43 tin train | 153,34 | 20,08% |

Chênh lệch này không chứng minh giữ hoặc loại các tin sẽ tốt hơn trên dữ liệu mới. Danh sách 57 tin là tập đã rà soát, không bao phủ tất cả giá có thể bất thường. Bỏ 14 tin test cũng làm thay đổi thành phần tập đánh giá so với bảng test đầy đủ ở mục 4.

## 8. Giới hạn và hướng đề xuất

1. Nhóm không có km đủ điều kiện gồm nhiều lý do; chưa xác định được cơ chế thiếu dữ liệu.
2. Test đã được xem và cách nhóm có sử dụng bằng chứng rà soát trước đó; cần một tập đánh giá mới phù hợp để kiểm tra khả năng tổng quát.
3. Các tin nghi trùng và giá bất thường chưa được xác minh hết; giá rao không phải giá giao dịch.
4. Không nên xem giá trị km được điền là số đo thực hoặc đưa trực tiếp trung vị tính từ toàn bộ dataset vào mô hình.
5. Nên giữ mô hình hiện tại làm đối chứng, tiếp tục phân tích sai số theo trạng thái kilomet và đánh giá lại trên tập mới trước khi thay mô hình dashboard.

## 9. Mã nguồn và tái lập

- [Nhánh thử nghiệm và kết quả trên GitHub](https://github.com/Kalash1022/KHDL/tree/experiment/mileage-missingness-20261221), commit `22aeeb1cf01701ff200019f12b7066f1f9cd13ba`.
- [Nhánh lưu trạng thái trước thử nghiệm](https://github.com/Kalash1022/KHDL/tree/snapshot/pre-mileage-experiments-20261221), commit `8a3009cde8dfe526e5ec4b6af7b94e181bdbe852`.
- Báo cáo chi tiết trong repo: `reports/BAO_CAO_THU_NGHIEM_RQ1_KILOMET.md`, `reports/BAO_CAO_THU_NGHIEM_KM_RQ2.md` và `reports/BAO_CAO_TONG_HOP_THU_NGHIEM_KILOMET.md`.
- Kết quả RQ2: `data/analysis/used-cars-v1-cefc90b244c173b6/mileage_rq2_experiments/20261221T061530_369980Z/results.json`.

Sau khi tải đúng nhánh, cài môi trường dự án và đứng tại thư mục gốc, có thể chạy trên PowerShell:

```powershell
.\.venv\Scripts\python.exe -m car_data.mileage_rq1_sensitivity
.\.venv\Scripts\python.exe -m car_data.mileage_rq1_price_sensitivity
.\.venv\Scripts\python.exe -m car_data.mileage_rq2_experiment --dataset-id used-cars-v1-cefc90b244c173b6 --split-dir data\analysis\used-cars-v1-cefc90b244c173b6\duplicate_group_sensitivity\20261220T151559_563401Z --device cuda --price-exclusions data\analysis\used-cars-v1-cefc90b244c173b6\price_policy_versions\price-policy-v1-29aa9dcabe7fe87e\exclusions.csv
```

Nếu không dùng GPU CUDA, thay `--device cuda` bằng `--device cpu`; kết quả có thể khác nhẹ theo thiết bị và phiên bản thư viện. Các lệnh tạo thư mục kết quả mới, không ghi đè kết quả cũ. Đã chạy 16 kiểm thử liên quan thành công và kiểm tra khả năng mở lại mô hình thí nghiệm.
