# RQ1 và RQ2 trên tập tin đã rà soát giá

**Phạm vi chính để trình bày của dự án: 48.607 tin.** Xem [quyết định phạm vi và đối chiếu các báo cáo](PHAM_VI_KET_QUA_CHINH.md). Các kết quả trong báo cáo này vẫn mang các giới hạn và điều kiện ghi bên dưới.

## 1. Phạm vi và nguồn dữ liệu

Tập phân tích là bản CSV dẫn xuất từ dataset `used-cars-v1-cefc90b244c173b6`: **48.607 tin**, sau khi tạm loại 57 tin đã đối chiếu về giá. Đây là bản nhìn phân tích, không phải một dataset mới do `prepare-data` tạo. Các quan sát gốc và các kết quả cũ được giữ nguyên. Danh sách loại chỉ áp dụng cho đúng quan sát đã duyệt; vẫn còn dấu hiệu giá và tin nghi trùng chưa được xác minh hết.

Giá trong báo cáo là **giá rao**, không phải giá giao dịch. Mẫu chỉ đại diện cho các tin thu thập được, không mặc định đại diện toàn bộ thị trường.

| Chỉ số | Tập đã rà soát giá |
| --- | ---: |
| Số tin | 48.607 |
| Giá rao trung vị | 490 triệu đồng |
| Tuổi xe trung vị | 6 năm |
| Kilomet quan sát đủ điều kiện phân tích | 40.865 tin |
| Không có kilomet đủ điều kiện phân tích | 7.742 tin |
| Có kilomet ước lượng lưu riêng | 2.827 tin |

Nhóm không có kilomet đủ điều kiện bao gồm cả giá trị nguồn bằng 0 chưa xác minh, mâu thuẫn hoặc cần rà soát, không đồng nghĩa tất cả đều thiếu kilomet gốc. Trong nhóm 48.607 tin có 22.142 tin Bonbanh, 20.227 tin Chợ Tốt và 6.238 tin Oto. Những con số ước lượng đã được tính trên dataset gốc trước khi lọc 57 tin; không coi là số đo và không dùng chúng trong thống kê kilomet quan sát hoặc hồi quy RQ1.

## 2. RQ1 — Những yếu tố có liên hệ với giá rao?

### EDA mô tả

Trong mẫu, Toyota có 10.024 tin với giá rao trung vị 420 triệu; Ford có 4.765 tin với trung vị 615 triệu; Mercedes Benz có 4.536 tin với trung vị 1.179 triệu. Giá và số lượng giữa các hãng còn phụ thuộc vào dòng xe, đời xe, độ phủ nguồn và nhiều yếu tố khác; các số này không chứng minh hãng là nguyên nhân của chênh lệch giá.

Dashboard cho phép xem phân bố giá, quan hệ giá–tuổi xe và giá–kilomet. Bật tùy chọn **Tạm loại các tin giá đã rà soát** để dùng cùng 48.607 tin. Khi chọn trục kilomet, có thể bật thêm điểm ước lượng: tròn là quan sát đủ điều kiện, tam giác là giá trị ước lượng. Bảng thống kê tiếp tục chỉ dùng kilomet quan sát.

### Hồi quy có kiểm soát

Mô hình OLS fit trên **31.604 tin train** thuộc các hãng có ít nhất 300 tin train và có kilomet đủ điều kiện. Mô hình dùng log giá, tuổi xe, `log1p(km)`, hãng, nhiên liệu, hộp số, kiểu dáng và xuất xứ; khoảng tin cậy 95% HC3.

| Chỉ số | Ước lượng | Khoảng tin cậy 95% |
| --- | ---: | ---: |
| Liên hệ giá rao theo một năm tuổi | −7,482% | [−7,651%; −7,314%] |
| Liên hệ khi km tăng 10%, từ mức 60.000 km | −0,179% | [−0,241%; −0,117%] |

Đây là liên hệ có điều kiện của **giá rao trong mẫu** theo đặc tả mô hình, không chứng minh tuổi hay kilomet gây ra các mức thay đổi đó. Kết quả không phải mức khấu hao của một xe theo thời gian. Có 4 quan sát leverage gần 1; HC3 có thể nhạy với cấu trúc nhóm hiếm và không tự giải quyết tin trùng hoặc thiên lệch chọn mẫu. Không nên dùng hệ số để diễn giải xe thiếu kilomet thật.

## 3. RQ2 — Khả năng dự đoán giá

Dùng cùng phép chia đã xét nhóm tin nghi trùng: sau khi loại 43 tin giá khỏi train và 14 tin khỏi test còn **38.879 train**, **9.728 test**. Hai cấu hình HistGradientBoosting được fit trên cùng 5 fold; chỉ khác cách dùng kilomet. Phương án có km điền trung vị và thêm cờ thiếu, trong đó trung vị được học từ phần train của từng fold.

| Phương án | MAE 5 fold trung bình (triệu) | SD MAE giữa fold | MAPE 5 fold trung bình |
| --- | ---: | ---: | ---: |
| Có kilomet: trung vị train + cờ thiếu | 156,88 | 11,90 | 19,32% |
| Không dùng kilomet | 156,06 | 11,16 | 19,38% |

Các giá trị là trung bình không trọng số qua 5 fold; SD không phải khoảng tin cậy. Trên cùng 9.728 tin test đã xem trước đó:

| Phương án | MAE (triệu) | RMSE (triệu) | MAPE | MdAPE |
| --- | ---: | ---: | ---: | ---: |
| Có kilomet: trung vị train + cờ thiếu | 152,82 | 497,72 | 19,81% | 10,59% |
| Không dùng kilomet | 153,34 | 494,80 | 20,08% | 10,64% |

Theo MAE, không dùng kilomet thấp hơn khoảng 0,82 triệu ở CV; mô hình có kilomet thấp hơn khoảng 0,51 triệu trên test. Các khác biệt nhỏ và thay đổi theo chỉ số; không chứng minh phương án nào tốt hơn trên dữ liệu mới. Test và thông tin nhóm nghi trùng đã được xem trước đó nên chỉ có giá trị thăm dò. MAPE nhạy với giá rao thấp; RMSE nhạy với các sai số lớn.

Chọn mô hình có kilomet vì phù hợp mục tiêu phân tích và trải nghiệm nhập xe của đồ án, không phải vì đã chứng minh nó dự đoán tốt hơn. Đã chạy thêm so sánh baseline, Ridge, HGB và XGBoost trên cùng tập sau lọc; xem [báo cáo so sánh bốn phương pháp](BAO_CAO_SO_SANH_MO_HINH_48607.md). Kết quả Ridge, XGBoost và baseline trong báo cáo thử nghiệm cũ thuộc tập 48.664 tin và được giữ riêng.

## 4. Nguồn kết quả và tái lập

Kết quả máy đọc được: `reports/filtered_research/20261221T144206_599471Z/results.json`; dự đoán cặp trên cùng test: `paired_test_predictions.csv` trong cùng thư mục. File kết quả ghi hash dataset nguồn, bản dẫn xuất, danh sách loại, split, membership, mã và dự đoán; số train/validation và hash ID từng fold giúp đối chiếu cặp phép thử.

Từ thư mục làm việc của nhánh, với dữ liệu sẵn tại `D:\DATA\data`:

```powershell
& 'D:\DATA\.venv\Scripts\python.exe' -m car_data.filtered_research --data-dir D:\DATA\data --dataset-id used-cars-v1-cefc90b244c173b6 --split-dir D:\DATA\data\analysis\used-cars-v1-cefc90b244c173b6\duplicate_group_sensitivity\20261220T151559_563401Z --policy-dir D:\DATA\data\analysis\used-cars-v1-cefc90b244c173b6\price_policy_versions\price-policy-v1-29aa9dcabe7fe87e --output-root reports\filtered_research
```

Lệnh tạo thư mục thời gian mới, không ghi đè kết quả cũ. Bản dashboard và kết quả test không thay thế đánh giá trên một tập thu thập sau, chưa dùng trong các quyết định mô hình.
