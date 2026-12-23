# RQ1: Tuổi xe và các yếu tố liên hệ với giá rao

> **Kết quả lịch sử — dataset gốc 48.664 tin.** Phạm vi chính đã chọn là tập 48.607 tin sau rà soát giá; xem [kết quả trên tập chính](BAO_CAO_RQ1_RQ2_TAP_RA_SOAT_GIA.md) và [đối chiếu phạm vi](PHAM_VI_KET_QUA_CHINH.md).

## Câu hỏi và kết luận

**Câu hỏi:** Trong các tin rao xe ô tô cũ đã thu thập, tuổi xe liên hệ như thế nào với giá rao sau khi xét một số đặc điểm khác? Những nhóm thông tin nào quan trọng đối với mô hình dự đoán?

**Kết luận:** Trong mẫu và dưới mô hình OLS đã chọn, xe nhiều hơn một năm tuổi có giá rao thấp hơn khoảng **7,43%**, khi giữ cố định các biến còn lại trong công thức; khoảng tin cậy 95% theo HC3 là **[−7,60%; −7,26%]**. Đây là mối liên hệ giữa các tin rao khác nhau, không phải mức khấu hao theo thời gian của một chiếc xe và không chứng minh nguyên nhân.

Kết quả thăm dò theo các đoạn tuổi cho thấy chưa nên kết luận tỷ lệ này giống nhau ở mọi tuổi. Với mô hình dự đoán HistGradientBoosting, nhóm **hãng + dòng** và **tuổi + kilomet** có mức tăng sai số lớn nhất khi xáo trộn trong mẫu test được chọn. Thứ tự này mô tả sự phụ thuộc của mô hình, không chứng minh thứ tự các nguyên nhân quyết định giá.

## 1. Dữ liệu và phạm vi

- Dataset `used-cars-v1-cefc90b244c173b6` gồm 48.664 tin được giữ sau xử lý; 38.907 tin thuộc tập train của phép chia gốc.
- OLS chính dùng **31.666 tin train** có kilomet qua sàng lọc và thuộc hãng có ít nhất 300 tin trong toàn bộ tập train. Ngưỡng hãng được xác định trước khi chọn các dòng có kilomet. Các tin trùng chưa phát hiện và các trường thiếu có thể làm mẫu này khác thị trường thực tế.
- Biểu đồ tính log của giá rao trung vị theo từng tuổi, dùng **toàn bộ train**, bao gồm cả tin thiếu kilomet, trong khoảng tuổi 0–25; chỉ vẽ tuổi có từ 30 tin. Chẳng hạn tuổi 0 có 891 tin, tuổi 25 có 66 tin. Tuổi xe là chênh lệch năm quan sát và năm sản xuất, nên tuổi 0 không nhất thiết có nghĩa xe mới.
- Giá là **giá rao**, không phải giá giao dịch. Mỗi dòng là một tin; một chiếc xe có thể xuất hiện nhiều lần.

## 2. Mối liên hệ giữa tuổi xe và giá

Mô hình OLS trên tập train dùng công thức:

```text
log(giá rao) = hệ số chặn + β_tuổi × tuổi xe + β_km × log(1 + km)
               + hiệu ứng hãng + nhiên liệu + hộp số + kiểu dáng + xuất xứ
```

Hệ số tuổi là **−0,0772**. Để đổi từ hệ số trên thang log sang tỷ lệ giá, tính `100 × (exp(−0,0772) − 1)`, được khoảng **−7,43%**. Khoảng tin cậy HC3 được đổi theo cùng công thức. Ước lượng là chênh lệch có điều kiện giữa các tin khác tuổi, dưới giả định của mô hình; công thức không kiểm soát đầy đủ dòng xe, phiên bản hay tình trạng thực tế.

Ước lượng trong mô hình có tương tác tuổi × hãng cho năm hãng có nhiều tin nhất trong mẫu OLS:

| Hãng | Số tin | Chênh lệch ước tính mỗi năm tuổi | Khoảng tin cậy 95% HC3 |
| --- | ---: | ---: | ---: |
| Toyota | 6.559 | −4,97% | [−5,20%; −4,74%] |
| Ford | 3.285 | −8,03% | [−8,82%; −7,25%] |
| Hyundai | 3.130 | −7,37% | [−7,72%; −7,03%] |
| Mercedes Benz | 3.092 | −12,83% | [−13,19%; −12,47%] |
| Kia | 3.036 | −8,56% | [−8,88%; −8,23%] |

Các hệ số theo hãng đến từ mô hình tương tác, khác mô hình OLS tổng thể. Không diễn giải bảng này thành bảng xếp hạng tốc độ mất giá của các hãng: danh mục dòng xe, phiên bản, thời điểm và chất lượng mẫu có thể khác nhau. Khoảng HC3 xử lý phương sai sai số không đồng nhất theo mô hình, không tự xử lý các tin trùng hay sai lệch chọn mẫu.

## 3. Kiểm tra giả thuyết H1 về dạng đường

Log của giá rao trung vị giảm nhìn chung theo tuổi nhưng đường không có độ dốc đều; ví dụ đoạn 0–5 năm tương đối phẳng hơn và số tin ở tuổi cao giảm. Biểu đồ này **chưa điều chỉnh** khác biệt hãng, dòng và các đặc điểm khác; không nên lấy mức giảm giữa hai điểm làm mức mất giá theo thời gian.

Để kiểm tra bổ sung có điều chỉnh, so sánh hai OLS có cùng biến kiểm soát và cùng **31.499 tin train tuổi 0–25**: một mô hình dùng một hệ số tuổi, mô hình kia dùng đường gấp khúc liên tục tại 5 và 15 năm. Trong mô hình gấp khúc, liên hệ ước tính có điều kiện là:

| Khoảng tuổi | Chênh lệch giá ước tính cho thêm một năm tuổi | Khoảng tin cậy 95% HC3 |
| --- | ---: | ---: |
| 0–5 năm | −2,71% | [−3,19%; −2,22%] |
| 5–15 năm | −8,45% | [−8,64%; −8,25%] |
| 15–25 năm | −8,65% | [−9,21%; −8,09%] |

Trên cùng 5 fold theo nhóm trong tập train, MAE trung bình trên **thang log giá** là **0,2858** cho đường thẳng và **0,2834** cho đường gấp khúc. Chênh lệch nhỏ; hai mốc 5 và 15 được chọn sau khi xem dữ liệu và tập train đã được phân tích trước đó. Danh mục biến phân loại được dựng từ toàn bộ mẫu train trước khi chia fold; không dùng dữ liệu test cho phép so sánh này. Vì vậy đây là kiểm tra thăm dò, không phải kiểm định độc lập xác nhận một tỷ lệ giảm không đổi hoặc một ngưỡng thị trường.

**Nhận định H1:** dữ liệu có xu hướng giá rao thấp hơn ở nhóm xe nhiều tuổi hơn, nhưng chưa đủ cơ sở khẳng định log giá giảm theo một đường thẳng hay giá giảm cùng một tỷ lệ ở mọi tuổi.

## 4. RQ1b: Các yếu tố liên quan đến dự đoán

Permutation importance được tính từ mô hình HistGradientBoosting gốc trên 2.000 tin lấy từ test, xáo trộn mỗi nhóm 3 lần. Số dưới đây là **mức MAE tăng trung bình khi xáo trộn nhóm**, tính bằng triệu đồng; không phải tỷ lệ giá thay đổi khi đặc điểm thay đổi.

| Nhóm biến | MAE tăng trung bình, triệu đồng |
| --- | ---: |
| Hãng + dòng | 347,52 |
| Tuổi xe + kilomet | 232,63 |
| Kiểu dáng | 58,79 |
| Hộp số | 46,92 |
| Xuất xứ | 36,07 |
| Nhiên liệu | 15,94 |

Kiểm tra chéo trên OLS: bỏ **hãng** làm R² trong mẫu train giảm khoảng **0,2069**; bỏ đồng thời **tuổi + log kilomet** làm R² giảm khoảng **0,1663**. Cả hai cách đều cho thấy các thông tin về xe và tuổi/sử dụng có vai trò đáng kể trong mô hình tương ứng. Tuy nhiên, nhóm OLS chỉ có *hãng*, còn permutation có *hãng + dòng*; OLS đo thay đổi R² trong train, permutation đo tăng MAE trên một mẫu test. Không so sánh trực tiếp giá trị hay coi chúng là cùng một bảng xếp hạng.

Tuổi, kilomet, hãng và dòng có tương quan. Xáo trộn có thể tạo những tổ hợp xe không thực tế và làm độ quan trọng thay đổi; khoảng tin cậy cho permutation chưa được ước lượng. Biểu đồ phụ thuộc từng phần (PDP) gốc cũng là mô tả mô hình, không phải dự đoán nhân quả khi thay đổi riêng tuổi hoặc kilomet.

## 5. Hạn chế và tái lập

Mẫu thu thập trong thời gian ngắn, có khả năng còn tin trùng, thiếu kilomet và có giá rao chưa phản ánh giá bán. Các yếu tố chưa quan sát như phiên bản, tình trạng và vùng thị trường có thể ảnh hưởng kết quả. Kết quả thăm dò này dùng tập chia/mô hình gốc; thí nghiệm cách ly 33 liên kết nghi trùng được trình bày riêng trong [báo cáo so sánh](BAO_CAO_SO_SANH_TACH_TRUNG.md).

Tệp kết quả nằm trong `data/analysis/used-cars-v1-cefc90b244c173b6/rq1_extended/`:

- `rq1_extended.json`: hệ số, khoảng tin cậy, kết quả từng fold, độ quan trọng và hash nguồn.
- `age_median_train.csv`: số lượng và trung vị theo tuổi trong tập train.
- `rq1_extended.png`: biểu đồ tổng hợp RQ1.

Từ PowerShell tại `D:\DATA`, chạy lại phần phân tích này bằng:

```powershell
& '.\.venv\Scripts\python.exe' -m car_data rq1-review --dataset-id used-cars-v1-cefc90b244c173b6
```

Lệnh tính lại và ghi đè các tệp trong `rq1_extended/`, không huấn luyện lại mô hình dự đoán hoặc thay đổi dataset. Notebook `notebooks/02_Price_Analysis_Modeling.ipynb` đọc các tệp kết quả đã tạo.
