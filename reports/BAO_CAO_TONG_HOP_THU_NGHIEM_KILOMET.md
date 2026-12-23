# Tổng hợp thử nghiệm xử lý kilomet

> **Thử nghiệm tham khảo:** các phép thử chính dùng dataset gốc 48.664 tin; có thêm kiểm tra độ nhạy sau lọc giá. Phạm vi chính của dự án hiện là 48.607 tin; xem [đối chiếu phạm vi](PHAM_VI_KET_QUA_CHINH.md).

## Phạm vi

Thử nghiệm theo `project_plan (2).md` dùng dataset `used-cars-v1-cefc90b244c173b6` có 48.664 tin và tập chia `duplicate_group_sensitivity/20261220T151559_563401Z`: 38.922 train, 9.742 test. Tập chia đã xét thêm nhóm tin nghi trùng, nhưng đã được xem trong nghiên cứu trước; test chỉ dùng để báo cáo thăm dò, không phải đánh giá độc lập mới. Các kết quả và mô hình cũ được giữ nguyên.

Dataset thử nghiệm vẫn bao gồm 57 tin giá đã được duyệt tạm loại. Một phép kiểm tra độ nhạy riêng bên dưới đánh giá thay đổi khi loại 43 tin train và 14 tin test tương ứng; không đồng nhất kết quả trên 48.664 tin với tập dẫn xuất 48.607 tin.

## 1. RQ2: so sánh cách xử lý kilomet

Trung bình MAE của 5 fold GroupKFold, cùng tập chia và tham số trong từng dòng; đơn vị triệu đồng. Độ lệch chuẩn là biến thiên giữa 5 fold, không phải khoảng tin cậy. Mỗi phương án được fit các thống kê điền thiếu chỉ trên phần train của fold.

| Mô hình và cách xử lý | MAE trung bình | Độ lệch chuẩn 5 fold | MAPE trung bình |
| --- | ---: | ---: | ---: |
| HistGradientBoosting, không dùng kilomet | 156,558 | 11,824 | 20,483% |
| HistGradientBoosting, giữ NaN | 156,749 | 10,839 | 20,357% |
| HistGradientBoosting, trung vị + cờ thiếu | 156,977 | 11,006 | 20,375% |
| XGBoost, trung vị + cờ thiếu | 165,787 | xem kết quả chi tiết | 21,555% |
| XGBoost, giữ NaN | 166,009 | xem kết quả chi tiết | 21,561% |
| Ridge, trung vị + log + cờ thiếu | 186,053 | xem kết quả chi tiết | 24,046% |
| Ridge, điền theo tuổi + log + cờ thiếu | 186,062 | xem kết quả chi tiết | 24,061% |

Thử nghiệm cũng gồm baseline trung vị theo nhóm, Ridge trung vị gốc, các cấu hình cây có cờ thiếu riêng và không dùng kilomet. Bảng đầy đủ cùng RMSE, MdAPE và sai số riêng theo tình trạng kilomet nằm trong `results.json` của RQ2. Chênh lệch MAE giữa ba cấu hình HGB nhỏ so với mức biến thiên giữa fold; không thể kết luận rằng kilomet không quan trọng hoặc một cách điền luôn tốt hơn.

Theo MAE CV, cấu hình được chọn là HGB không dùng kilomet. Trên test đã xem, MAE thăm dò 152,999 triệu đồng; nhóm có kilomet hợp lệ 156,639 triệu (8.243 tin), nhóm không có kilomet hợp lệ 132,983 triệu (1.499 tin). Hai nhóm có đặc điểm giá khác nhau; chênh lệch sai số không phải tác động nhân quả của việc thiếu kilomet.

Khi che kilomet đã biết trong từng fold validation, MAE ước lượng kilomet trung bình qua 5 fold là khoảng 43.349 km với trung vị chung và 35.719 km với phương pháp theo tuổi. Đây chỉ là phép thử thay thế: các tin có kilomet được che có thể khác các tin thực sự không có kilomet đủ điều kiện.

Với mô hình có kilomet tốt nhất theo CV (HGB giữ NaN), hoán vị kilomet gốc cùng trạng thái thiếu làm MAE tăng trung bình 17,387 triệu đồng trên mẫu 2.000 tin test và 3 lượt hoán vị. Chỉ số mô tả tầm quan trọng dự đoán trong mô hình này, không phải tác động nhân quả của kilomet; hoán vị có thể tạo tổ hợp tuổi–km không thực tế. Mô hình được chọn không sử dụng kilomet nên phép hoán vị chung tuổi + kilomet của nó chỉ phản ánh biến tuổi.

## 2. RQ1: độ nhạy và mô tả nhóm

Trong dataset có 40.916 tin có kilomet đủ điều kiện phân tích và 7.748 tin không đủ điều kiện. Nhóm sau bao gồm giá trị thiếu, 0 chưa xác minh, mâu thuẫn hoặc cần rà soát, không đồng nghĩa tất cả đều thiếu kilomet gốc. Tuổi trung vị hai nhóm là 5 và 7 năm; giá rao trung vị là 510 và 388 triệu đồng. Có 261 tin zero-unverified tuổi 0–1 năm; chưa khẳng định đây là số 0 thật.

OLS trên cùng tập train có xét nhóm nghi trùng: trên cùng 31.639 tin kilomet đủ điều kiện, liên hệ tuổi là −7,475%/năm khi có log kilomet và −7,633%/năm khi bỏ kilomet; trên cùng 37.644 tin thuộc mẫu rộng, lần lượt là −7,500% với cờ thiếu và −7,661% khi bỏ kilomet. Đây là liên hệ có điều kiện với giá rao, không phải đo khấu hao nhân quả. So sánh và khoảng tin cậy HC3 đầy đủ, cùng chẩn đoán 2–4 điểm leverage gần 1, xem [báo cáo RQ1](BAO_CAO_THU_NGHIEM_RQ1_KILOMET.md).

## 3. Độ nhạy với 57 tin giá đã duyệt

Trong tập chia có 43 tin giá đã duyệt ở train và 14 tin ở test. Với RQ1, loại các tin train này làm hệ số tuổi của bốn công thức thay đổi khoảng −0,0076 đến −0,0155 điểm phần trăm; giữ cố định tập hãng đã chọn trước khi lọc.

Với RQ2, giữ nguyên cấu hình đã chọn bằng CV và đánh giá trên cùng 9.728 tin test sau khi loại 14 tin đã duyệt: mô hình fit train ban đầu có MAE 152,752 triệu, mô hình fit lại sau loại 43 tin train có MAE 153,337 triệu. Kết quả này không chứng minh việc giữ hay loại tin tốt hơn nói chung: quyết định giá là tạm thời, và test đã được xem qua. MAPE tương ứng là 20,036% và 20,085%; MAPE nhạy với giá rao thấp.

## 4. Tái lập và đường dẫn

- RQ1: `car_data/mileage_rq1_sensitivity.py`; kiểm tra giá: `car_data/mileage_rq1_price_sensitivity.py`.
- RQ2: `car_data/mileage_rq2_experiment.py`; kết quả đầy đủ ở `data/analysis/used-cars-v1-cefc90b244c173b6/mileage_rq2_experiments/20261221T061530_369980Z/results.json`.
- RQ1: `data/analysis/used-cars-v1-cefc90b244c173b6/mileage_plan_experiments/rq1/20261221T061248_412608Z/summary.json`; kiểm tra giá ở `rq1_price_sensitivity/20261221T061654_873845Z/summary.json`.
- Xem [báo cáo RQ1](BAO_CAO_THU_NGHIEM_RQ1_KILOMET.md) và báo cáo RQ2 riêng để biết lệnh chạy, kiểm tra hash và các tệp đầu ra.

Các kết quả chỉ mang tính thăm dò trên giá rao bán trong dữ liệu hiện có. Tin nghi trùng chưa xác minh hết, cơ chế kilomet không đủ điều kiện chưa biết và các quyết định giá chưa bao phủ toàn bộ dấu hiệu đáng nghi.
