# Thử nghiệm RQ1: kilomet không đủ điều kiện phân tích

## Phạm vi và kết quả

Thử nghiệm giữ dataset `used-cars-v1-cefc90b244c173b6` gồm 48.664 tin và sử dụng tập chia đã lưu tại `duplicate_group_sensitivity/20261220T151559_563401Z`: 38.922 tin train, 9.742 tin test. Các mô hình OLS dưới đây chỉ fit trên train. Tập chia này đã được dùng trong phân tích trước và khác tập chia RQ1 cũ, vì vậy không thể quy khác biệt so với kết quả cũ chỉ cho cách xử lý kilomet. Kết quả là thăm dò, không chứng minh quan hệ nhân quả hay đo mức khấu hao của một chiếc xe theo thời gian.

Trong toàn bộ dataset, 40.916 tin có `mileage_for_analysis` hợp lệ, 7.748 tin không đủ điều kiện sử dụng kilomet trong phân tích. Nhóm thứ hai gồm giá trị 0 chưa xác minh, mâu thuẫn, cần rà soát và giá trị thiếu; không thể gọi toàn bộ là thiếu kilomet gốc.

| Nhóm kilomet | Số tin | Tuổi trung vị | Giá rao trung vị |
| --- | ---: | ---: | ---: |
| Đủ điều kiện | 40.916 | 5 năm | 510 triệu đồng |
| Không đủ điều kiện | 7.748 | 7 năm | 388 triệu đồng |

Đây là so sánh mô tả, không chứng minh lý do dữ liệu không đủ điều kiện. Tỷ lệ không đủ điều kiện trong từng nguồn là Bonbanh 20,16%, Chợ Tốt 10,33%, Oto 19,04%. Có 261 tin `zero_unverified` tuổi 0–1 năm, gồm 124 Bonbanh, 91 Chợ Tốt và 46 Oto; chưa đủ căn cứ để xác nhận những số 0 này là kilomet thật.

Các OLS có cùng biến kiểm soát hãng, nhiên liệu, hộp số, kiểu dáng và xuất xứ; chỉ giữ hãng có ít nhất 300 tin trong toàn bộ train. Đơn vị kết quả là thay đổi tương đối ước tính của giá rao khi chênh một năm tuổi, trong mô hình và điều kiện đang xét; khoảng tin cậy 95% dùng HC3.

| So sánh | Số tin | Liên hệ tuổi ước tính | Khoảng tin cậy HC3 95% |
| --- | ---: | ---: | ---: |
| Km đủ điều kiện, có log kilomet | 31.639 | −7,475% | [−7,644%; −7,305%] |
| Cùng 31.639 tin, bỏ biến kilomet | 31.639 | −7,633% | [−7,778%; −7,488%] |
| Mẫu rộng, bỏ biến kilomet | 37.644 | −7,661% | [−7,786%; −7,536%] |
| Cùng 37.644 tin, log kilomet và cờ thiếu | 37.644 | −7,500% | [−7,641%; −7,360%] |

Hai cặp dùng cùng mẫu giúp tách ảnh hưởng của việc có biến kilomet khỏi việc thay đổi mẫu; so sánh hai cặp có thêm khác biệt về đối tượng được chọn. Trong mẫu và các công thức này, hệ số tuổi tương đối gần nhau; điều đó không chứng minh kết quả độc lập với mọi giả định về kilomet. Trong mô hình có cờ thiếu, giá trị 0 của `log_mileage` là giá trị giữ chỗ toán học, không phải số kilomet thật và không được ghi đè vào dữ liệu gốc.

## Kiểm tra HC3 và nhóm hiếm

Mỗi công thức có 2–4 tin với leverage gần 1, vì một số mức phân loại rất hiếm. Leverage gần 1 có thể làm HC3 nhạy với sai số số học. Chỉ để kiểm tra, mỗi mô hình được chạy lại sau khi bỏ những tin tương ứng, không gộp nhãn phân loại; hệ số và hai đầu khoảng HC3 cho tuổi không đổi ở hơn 12 chữ số thập phân trong lần chạy này, và không còn tin leverage gần 1 sau khi bỏ. Điều đó không loại trừ các nguồn sai lệch khác như tin trùng hoặc thiên lệch chọn mẫu. Danh sách cùng số lượng từng mức nằm trong `near_unit_leverage_diagnostic.csv`; các tin này không bị xoá khỏi dataset hay kết quả chính.

## Tái lập

Từ PowerShell ở thư mục dự án:

```powershell
& '.\.venv\Scripts\python.exe' -m car_data.mileage_rq1_sensitivity
& '.\.venv\Scripts\python.exe' -m unittest tests.test_mileage_rq1_sensitivity tests.test_mileage_rq1_price_sensitivity -v
```

Mã kiểm tra hash dataset, hash phép chia và tính phân hoạch trước khi chạy. Mỗi lần chạy tạo thư mục thời gian mới dưới `data/analysis/used-cars-v1-cefc90b244c173b6/mileage_plan_experiments/rq1/`, không ghi đè kết quả hay mô hình cũ. Kết quả được báo cáo ở đây là thư mục `20261221T061248_412608Z`: `summary.json` ghi nguồn và giới hạn; `ols_comparison.csv` lưu hệ số, CI và kiểm tra leverage; các CSV còn lại lưu thống kê nhóm và nguồn.

## Kiểm tra thêm 57 tin giá đã duyệt

Trong 57 tin dự kiến loại vì vấn đề giá, 43 tin nằm trong train của phép chia này. Trong số đó, 40 tin thuộc mẫu hãng đủ điều kiện của OLS mẫu rộng, và 35 tin thuộc mẫu OLS có kilomet hợp lệ. Danh sách hãng được giữ cố định theo train trước khi loại, không chọn lại hãng dựa trên số lượng sau lọc.

| Mô hình | Trước khi loại | Sau khi loại | Chênh lệch |
| --- | ---: | ---: | ---: |
| Có kilomet, mẫu đủ điều kiện | −7,475% | −7,482% | −0,0076 điểm phần trăm |
| Bỏ kilomet, cùng mẫu đủ điều kiện | −7,633% | −7,648% | −0,0155 điểm phần trăm |
| Bỏ kilomet, mẫu rộng | −7,661% | −7,675% | −0,0135 điểm phần trăm |
| Mẫu rộng, kilomet và cờ thiếu | −7,500% | −7,513% | −0,0121 điểm phần trăm |

Thử nghiệm này chỉ cho thấy hệ số thay đổi ít với 43 quyết định đã duyệt trên train; nó không xác nhận mọi giá còn lại đều đúng, cũng không đánh giá sai số dự đoán hay quan hệ nhân quả. Có thể chạy lại độc lập bằng:

```powershell
& '.\.venv\Scripts\python.exe' -m car_data.mileage_rq1_price_sensitivity
```

Mã kiểm tra manifest và hash của danh sách 57 tin, tạo thư mục mới dưới `mileage_plan_experiments/rq1_price_sensitivity/`; số liệu trên ở thư mục `20261221T061654_873845Z`.
