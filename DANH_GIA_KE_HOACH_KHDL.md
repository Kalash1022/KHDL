# Đánh giá kế hoạch phát triển đồ án Khoa học dữ liệu

Kế hoạch phù hợp với hướng phát triển dự án cho môn Khoa học dữ liệu, nhưng phạm vi hiện tại hơi lớn và có một số giả định cần sửa trước khi bắt đầu. Nhóm nên giữ trọng tâm là **phân tích dữ liệu và dự đoán giá rao**, còn so sánh giữa nguồn và phát hiện bất thường làm phần mở rộng nếu đủ thời gian.

Theo mô tả học phần IT4930 của HUST, môn học hướng tới quy trình từ đặt giả thuyết, thu thập và tiền xử lý dữ liệu đến phân tích, đánh giá và đưa ra phán đoán. Vì vậy, hướng đề xuất trong plan nhìn chung phù hợp. Chưa có căn cứ để xác nhận riêng tỷ lệ điểm 40% và lịch báo cáo tuần 14–15; nhóm nên đối chiếu với đề cương hoặc yêu cầu của giảng viên lớp mình. [Nguồn: chương trình đào tạo SoICT HUST](https://soict.hust.edu.vn/wp-content/uploads/CTDT-CNKT-TaiNang-2025.03.30.pdf#page=39).

## 1. Đánh giá mức độ phù hợp với dự án

| Nội dung trong plan | Đánh giá |
|---|---|
| Thu thập dữ liệu ba nguồn | **Đã có** crawler và dữ liệu đã lưu. |
| Chuẩn hóa, lọc dữ liệu, lưu vết | **Đã có** và là một điểm mạnh của dự án. |
| Dashboard và EDA cơ bản | **Đã có**, nhưng cần trả lời câu hỏi nghiên cứu cụ thể hơn. |
| Phân tích giá theo tuổi xe, hãng, km | **Phù hợp**, có thể thực hiện từ dữ liệu hiện tại. |
| Dự đoán giá | **Khả thi**, nhưng hiện chưa có mô hình và quy trình đánh giá. |
| So sánh giá giữa nguồn/người bán | **Có thể làm có điều kiện**, vì dữ liệu thiếu và khó xác nhận cùng một xe. |
| Phát hiện bất thường bằng mô hình | **Nên làm sau**, cần mô hình và kiểm tra thủ công. |

Điểm mạnh của dự án là đã có dữ liệu thật, nhiều nguồn, quy trình xử lý tự động và lưu được các trường hợp cần rà soát. Phần còn thiếu để bài báo cáo có chiều sâu là **chọn câu hỏi rõ ràng, đưa ra kết quả phân tích, kiểm tra mức độ đáng tin cậy và giải thích giới hạn**.

Con số “đã hoàn thành 60%” trong plan là ước lượng, không phải số đo đã được kiểm chứng.

## 2. Số liệu trong plan đang dùng dataset cũ

Plan nêu bộ **48.690 tin**, nhưng dataset đã xử lý mới nhất đang dùng là:

```text
Dataset: used-cars-v1-cefc90b244c173b6
Đầu vào: 64.501 quan sát
Giữ lại: 48.664 tin
Bị loại: 15.837 quan sát
```

Số **48.690** thuộc một phiên bản dataset cũ khác. Hai con số không nhất thiết sai, nhưng nhóm cần **chọn một dataset và dùng nhất quán** trong notebook, báo cáo và thuyết trình.

Nên dùng bộ `used-cars-v1-cefc90b244c173b6`, vì bộ này đã có thêm các trường rà soát kilomet và giá. Trước khi phân tích, cần ghi rõ ID dataset, thời gian thu thập, số mẫu và các bước lọc tiếp theo.

## 3. Những điểm cần sửa trước khi triển khai

### 3.1. Không khẳng định các tin ghép lại là “cùng một xe”

Plan đề xuất ghép tin giữa các website dựa trên hãng, dòng, năm, km, tỉnh và mức chênh giá. Đây có thể là **cách tìm ứng viên trùng**, nhưng chưa đủ để chứng minh đó là cùng một chiếc xe.

Hai chiếc xe khác nhau vẫn có thể cùng đời, cùng tỉnh, cùng số km gần giống và giá tương đương. Ngược lại, một xe đăng trên hai trang có thể có giá hoặc km khác nhau.

- Không nên khẳng định plan đã có “khoảng 2.700 cụm cùng xe” nếu chưa có kết quả ghép và kiểm tra độc lập.
- Gọi kết quả là **“cặp tin nghi ngờ cùng xe”**.
- Nếu dùng cho phân tích quan trọng, lấy một mẫu để kiểm tra thủ công qua ảnh, mô tả hoặc thông tin khác khi có thể.
- Báo cáo tỷ lệ ghép đúng trên mẫu đã kiểm tra và giới hạn của phương pháp.

Không nên coi phân tích các cặp ghép tự động là “bằng chứng sạch nhất” trước khi đánh giá chất lượng ghép.

### 3.2. Tránh để giá rao ảnh hưởng đến cách chia train/test

Plan đề xuất ghép cụm nếu giá chênh không quá khoảng 5%. Nhưng **giá là biến mục tiêu cần dự đoán**. Nếu dùng giá để quyết định nhóm trước khi chia tập, quy trình đánh giá có thể bị ảnh hưởng; các tin của cùng xe với giá chênh hơn 5% cũng dễ rơi vào hai tập khác nhau.

Nên ưu tiên tạo nhóm bằng thông tin định danh hoặc dấu hiệu không dùng giá khi khả thi; sau đó kiểm tra thủ công chất lượng nhóm. Nếu vẫn dùng giá cho một phân tích ghép tin riêng, cần giải thích rõ giới hạn và không mặc định xem cách chia đó đã loại hết rò rỉ.

### 3.3. Không điền kilomet bằng trung vị tính trên toàn bộ dữ liệu trước khi chia tập

Dataset hiện tại có cột `mileage_estimated`, được tính theo nhóm trên toàn bộ tập phục vụ tham khảo EDA. **Không nên dùng trực tiếp cột này để huấn luyện và đánh giá**, vì giá trị ước lượng có thể đã sử dụng thông tin từ các dòng sau này nằm trong tập test.

Đối với mô hình:

1. Chia train/test trước.
2. Chỉ học quy tắc điền thiếu từ tập train, hoặc từ phần train của từng fold.
3. Áp dụng quy tắc đã học lên validation/test.
4. Nên giữ thêm cờ thể hiện kilomet ban đầu bị thiếu hoặc cần rà soát.

Module [`car_data/preprocessing.py`](car_data/preprocessing.py) có cơ chế `fit` trên tập train, nhưng khi tích hợp mô hình cần bảo đảm nó sử dụng **trường kilomet đã qua sàng lọc**, thay vì vô tình dùng lại giá trị nguồn đang bị nghi ngờ.

### 3.4. Nhãn người bán chưa đủ để kết luận “đại lý so với cá nhân”

Kiểm tra dataset mới nhất cho kết quả:

| Nguồn | Được gắn `dealer` | Thiếu nhãn người bán |
|---|---:|---:|
| Bonbanh | 12.386 | 9.757 |
| Chợ Tốt | 12.787 | 7.488 |
| Oto.com.vn | 0 | 6.246 |

Trong dataset này, chưa thấy nhóm được gắn nhãn `individual`. Vì vậy, hiện chưa thể kết luận “giá đại lý cao hơn giá cá nhân” chỉ bằng cách so `dealer` với giá trị trống. Giá trị trống nghĩa là **chưa biết**, không chứng minh người bán là cá nhân.

Hướng trong plan dùng nhãn `dealer`, `unlabeled`, `unavailable` là hợp lý, nhưng cần kiểm tra lại dữ liệu nguồn trước. Nếu không xác minh được nhãn cá nhân, nên đổi câu hỏi thành:

> Giá rao của tin được nhận diện là đại lý có khác tin chưa xác định loại người bán không?

Cần nói rõ đây không phải so sánh đại lý với cá nhân.

### 3.5. Dùng từ “liên quan đến giá”, tránh khẳng định nguyên nhân

Plan có các cụm như “yếu tố quyết định giá” và “mỗi năm tuổi làm giá giảm”. Với dữ liệu tin rao tại một giai đoạn, mô hình chủ yếu cho biết **mối liên hệ thống kê**, chưa chứng minh tác động nhân quả hay theo dõi thực tế một chiếc xe mất giá qua từng năm.

Nên viết:

> Trong mẫu tin rao, tuổi xe có mối liên hệ như thế nào với giá rao sau khi xét thêm một số đặc điểm khác?

Nếu hồi quy `log(giá)` theo tuổi, công thức `1 − exp(β)` có thể được dùng để diễn giải **mức chênh tỷ lệ ước tính ứng với thêm một năm tuổi**, tùy giả định của mô hình. Không nên gọi ngay đó là tỷ lệ khấu hao thực tế của từng chiếc xe.

### 3.6. Chia theo thời gian là tốt, nhưng dữ liệu hiện có thời gian khá ngắn

Plan đề xuất đánh giá thêm bằng cách chia theo thời gian. Đây là ý tốt để xem mô hình hoạt động trên dữ liệu xuất hiện sau đó.

Tuy nhiên, trong dataset mới, thời gian crawl trải từ khoảng **tháng 11 đến ngày 10/12/2026**, tức chỉ vài tuần. Vì vậy:

- Có thể dùng làm **kiểm tra bổ sung**.
- Chưa đủ để kết luận mô hình ổn định qua nhiều mùa hoặc nhiều năm.
- Cần xem kỹ `first_seen_at` và tránh để các tin nghi trùng xuất hiện ở cả hai phía mốc thời gian.

## 4. Đánh giá từng câu hỏi nghiên cứu

### RQ1 — Tuổi xe, hãng và kilomet liên quan thế nào đến giá?

**Nên giữ.** Đây là câu hỏi phù hợp, có thể trình bày trực quan và giải thích tốt trong môn học.

Nên bắt đầu bằng:

- Giá trung vị theo nhóm tuổi xe.
- So sánh trong một số dòng xe phổ biến có đủ mẫu.
- Biểu đồ số km và giá, có xử lý các giá trị km nghi vấn.
- Sau đó mới dùng hồi quy làm phân tích bổ sung.

Việc so sánh xe Nhật, Hàn và Mỹ có thể làm, nhưng phải chú ý khác biệt về dòng xe, phân khúc, mức độ phổ biến và chất lượng dữ liệu. Không nên rút kết luận chung chỉ dựa trên vài hãng hoặc nhóm ít mẫu.

### RQ2 — Dự đoán giá rao

**Nên giữ nếu giảng viên yêu cầu hoặc nhóm muốn có phần dự đoán.** Có thể bắt đầu đơn giản:

1. **Baseline:** dự đoán bằng trung vị giá của nhóm tương tự.
2. **Một mô hình tuyến tính:** Ridge hoặc Linear Regression.
3. **Một mô hình phi tuyến:** Random Forest hoặc HistGradientBoosting.

Đánh giá trên tập test bằng:

- **MAE**, theo triệu đồng: dễ giải thích nhất.
- **MdAPE hoặc MAPE**: thể hiện sai số tương đối; MAPE cần thận trọng với các giá rao rất thấp.
- Có thể bổ sung **R²**, nhưng phải ghi rõ tính trên thang giá gốc hay thang log.

Tập test cần được giữ riêng khi chọn đặc trưng và điều chỉnh mô hình. Không nhất thiết phải chạy quá nhiều thuật toán để bài tốt.

### RQ3 — So sánh giữa nguồn, khu vực, người bán

**Nên thu hẹp.** So sánh theo nguồn hoặc khu vực có thể làm ở mức mô tả, sau đó kiểm soát một số đặc điểm xe nếu đủ thời gian.

Phần người bán nên trì hoãn cho đến khi làm rõ nhãn. Không nên khẳng định chênh lệch giữa đại lý và cá nhân từ dữ liệu đang thiếu như hiện tại.

### RQ4 — Phát hiện giá bất thường

**Phù hợp làm mở rộng.** Dự án đã có sẵn các quy tắc rà soát giá, nên có thể so sánh:

```text
Cách hiện tại: rà soát bằng quy tắc và bằng chứng mô tả
Cách mở rộng: rà soát bằng sai lệch so với dự đoán mô hình
```

Phần dư lớn chỉ cho thấy **mô hình dự đoán lệch nhiều**, không tự chứng minh giá tin rao sai. Muốn đánh giá, nhóm cần kiểm tra thủ công một mẫu và thống nhất thế nào là “bất thường”.

Nếu chọn mẫu bị gắn cờ và không bị gắn cờ với tỷ lệ khác tỷ lệ thực trong toàn bộ dữ liệu, cần tính toán có trọng số hoặc trình bày rõ cách lấy mẫu khi ước lượng các chỉ số chung. Thử nghiệm lỗi giả lập cũng chỉ đo khả năng phát hiện **những lỗi được giả lập**, không đại diện đầy đủ cho lỗi thực tế.

## 5. Kế hoạch triển khai đề xuất

### Mức cần hoàn thành

1. Chốt dataset và mô tả nguồn dữ liệu, phạm vi, số mẫu.
2. Trình bày quy trình làm sạch và các hạn chế.
3. Đặt 2–3 câu hỏi cụ thể.
4. Làm EDA trả lời từng câu hỏi bằng bảng, biểu đồ và nhận xét.
5. Viết kết luận, giới hạn và hướng phát triển.

### Mức nên làm thêm

6. Chia dữ liệu train/test hợp lý.
7. So sánh baseline với 1–2 mô hình dự đoán.
8. Báo cáo MAE và sai số theo một vài nhóm xe.
9. Giải thích những trường hợp mô hình dự đoán sai.

### Mức mở rộng nếu còn thời gian

10. So sánh giữa nguồn/khu vực có kiểm soát.
11. Thử phát hiện giá bất thường bằng phần dư.
12. Thêm kết quả mô hình vào dashboard.

Chưa cần ưu tiên ngay việc tạo nhiều lệnh CLI, bảng giá xe mới lớn, 1.000 lần bootstrap, nhiều kiểm định thống kê và form dự đoán. Những phần đó hữu ích, nhưng chỉ nên làm khi câu hỏi và cách đánh giá đã vững.

## 6. Tên đề tài đề xuất

> **Phân tích dữ liệu và dự đoán giá rao bán ô tô cũ tại Việt Nam từ tin đăng trực tuyến**

Tên này phù hợp với dữ liệu thực tế: dự án có **giá rao**, chưa có giá giao dịch; đồng thời vẫn bao gồm EDA và mô hình nếu nhóm quyết định triển khai.

**Đánh giá chung:** plan có hướng đi tốt và tận dụng được dự án hiện tại, nhưng cần cập nhật đúng dataset, giảm phạm vi và sửa các giả định về ghép xe, nhãn người bán và chia tập. Nếu làm chắc phần dữ liệu → EDA → mô hình cơ bản → đánh giá và giới hạn, đồ án sẽ thuyết phục hơn việc triển khai cả bốn RQ nhưng chưa kiểm chứng đầy đủ.
