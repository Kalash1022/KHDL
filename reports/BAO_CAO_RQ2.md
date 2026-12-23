# RQ2: Đánh giá mô hình dự đoán giá rao

> **Kết quả lịch sử — dataset gốc 48.664 tin.** Phạm vi chính đã chọn là tập 48.607 tin sau rà soát giá; xem [kết quả trên tập chính](BAO_CAO_RQ1_RQ2_TAP_RA_SOAT_GIA.md) và [đối chiếu phạm vi](PHAM_VI_KET_QUA_CHINH.md). Chênh lệch H2 dưới đây không tự áp dụng cho tập đã lọc.

## 1. Câu hỏi và kết luận

**Câu hỏi:** Mô hình học máy dự đoán giá rao ô tô cũ chính xác đến đâu so với cách dùng giá trung vị của nhóm xe tương tự?

Trên phép chia gốc của dataset `used-cars-v1-cefc90b244c173b6`, HistGradientBoosting có **MAE 151,56 triệu đồng**, so với **162,30 triệu đồng** của baseline; MAPE lần lượt là **20,05%** và **34,79%**. Chênh lệch MAPE là **14,74 điểm phần trăm**, đạt ngưỡng 5 điểm phần trăm của giả thuyết H2 trên phép thử này.

Kết quả không đồng nghĩa mô hình tốt hơn baseline trong mọi trường hợp. MdAPE của mô hình là **10,94%**, cao hơn **8,71%** của baseline; baseline cũng có MAE thấp hơn trong hai nhóm giá rao từ 1 tỷ đồng. Ngoài ra, tập test đã được sử dụng trong các phân tích bổ sung và rà soát nghi trùng, nên kết quả này không phải là đánh giá độc lập mới. Có thể còn nhầm giá thuê, trả trước hoặc các tin trùng trong dữ liệu.

## 2. Dữ liệu và phương pháp

- Dataset có **48.664 tin được giữ**, chia theo nhóm thành **38.907 train** và **9.757 test**. Đây là số tin, không khẳng định là số xe độc lập.
- Baseline dự đoán theo trung vị, lần lượt lùi từ nhóm hãng–dòng–năm về hãng–dòng, hãng và trung vị toàn tập train khi nhóm không đủ 10 tin.
- So sánh Ridge, HistGradientBoosting và XGBoost bằng MAE trung bình trong 5 fold theo nhóm trên train. HistGradientBoosting được chọn; các bảng dưới dùng mô hình và dự đoán gốc đã lưu.
- Các phép xử lý thiếu của mô hình được học trên train. Dự đoán lại từ mô hình đã lưu và baseline xây dựng từ train đã được đối chiếu với từng dòng dự đoán lưu sẵn; giá thực, tập chia và hash dataset cũng được kiểm tra.
- Các bảng nhóm và rà soát sai số ở đây là **phân tích mô tả sau khi đã xem test**, không dùng để khẳng định độ chính xác trên tập mới. Chỉ hiển thị nhóm có ít nhất 100 tin; các nhóm khác không vì thế được xem là chính xác.

## 3. Kết quả tổng thể

| Cách dự đoán | MAE (triệu đồng) | MAPE | MdAPE | R² trên log giá |
|---|---:|---:|---:|---:|
| Trung vị theo nhóm | 162,30 | 34,79% | 8,71% | 0,781 |
| HistGradientBoosting | 151,56 | 20,05% | 10,94% | 0,901 |

MAE là trung bình chênh lệch tuyệt đối theo đơn vị tiền; MAPE là trung bình tỷ lệ sai số tuyệt đối trên giá rao; MdAPE là trung vị của tỷ lệ sai số tuyệt đối. MAPE có thể tăng rất mạnh khi giá trong dữ liệu quá nhỏ. Do trung bình nhạy với các sai số lớn còn trung vị phản ánh điểm giữa của phân phối, một phương pháp có MAPE thấp hơn vẫn có thể có MdAPE cao hơn.

Trong 9.757 tin test gốc, **46,95%** có sai số tương đối tuyệt đối không quá 10%, và **73,48%** không quá 20%. Phân vị 90 của sai số tương đối tuyệt đối là **37,21%**. Một phần trăm số tin có sai số tuyệt đối lớn nhất đóng góp **22,72%** tổng sai số tuyệt đối. Các tỷ lệ này chỉ mô tả mẫu test đã xem.

## 4. Sai số theo khoảng giá

| Giá rao | Số tin | Giá trung vị (triệu) | MAE mô hình (triệu) | MAE baseline (triệu) | MAPE mô hình | MdAPE mô hình |
|---|---:|---:|---:|---:|---:|---:|
| Dưới 500 triệu | 4.928 | 317 | 46,68 | 93,12 | 23,94% | 10,30% |
| 500 triệu–dưới 1 tỷ | 3.044 | 665 | 92,92 | 98,77 | 13,27% | 9,89% |
| 1 tỷ–dưới 2 tỷ | 1.068 | 1.298 | 274,25 | 262,68 | 19,90% | 14,50% |
| Từ 2 tỷ | 717 | 3.290 | 938,66 | 757,94 | 22,36% | 15,68% |

Ở hai nhóm từ 1 tỷ, MAE của mô hình cao hơn baseline. Chênh lệch tuyệt đối thường lớn hơn ở nhóm giá cao; các nhóm khác nhau về hãng, dòng, phiên bản và quy mô mẫu, nên bảng không chứng minh một nguyên nhân cụ thể.

Theo tuổi, MAE/MAPE của mô hình lần lượt là **196,88 triệu / 20,54%** cho xe 0–5 năm (4.633 tin), **125,32 triệu / 16,84%** cho 6–10 năm (3.049 tin), **121,78 triệu / 18,91%** cho 11–15 năm (1.067 tin), và **54,16 triệu / 28,78%** cho từ 16 năm (1.008 tin). Nhóm xe cũ hơn có giá trung vị thấp hơn, vì vậy MAE thấp không có nghĩa sai số tương đối cũng thấp.

Phân nhóm theo nguồn, hãng và tình trạng kilomet được lưu trong `rq2_extended.json` và hiển thị trên dashboard. Đây là những nhóm quan sát với cơ cấu giá khác nhau, không dùng để xếp hạng chất lượng các nguồn.

## 5. Rà soát các trường hợp sai số lớn

Đã tạo danh sách 30 tin có sai số tuyệt đối lớn nhất và 30 tin có sai số tương đối lớn nhất, sau khi gộp các tin xuất hiện ở cả hai danh sách; đã xem tiêu đề một số trường hợp tiêu biểu. Danh sách truy vết nằm trong `large_errors_review.csv`; sai số lớn **không tự chứng minh giá nguồn sai**.

- Một tin Lamborghini Urus 2022 có giá lưu 14,8 tỷ đồng và dự đoán khoảng 1,77 tỷ. Xe hiếm, phiên bản và đặc điểm chưa được mã hóa đầy đủ là các khả năng cần tìm hiểu; chưa kết luận nguyên nhân hoặc giá rao sai.
- Các tin có tiêu đề cho thuê với giá lưu 15–18 triệu đồng và một tin ghi trả trước 15 triệu xuất hiện trong nhóm sai số tương đối rất lớn. Tiêu đề là dấu hiệu đáng nghi về mục tiêu dự đoán, nhưng cần đối chiếu nội dung và giá lưu trước khi sửa dữ liệu.
- Hai tin Mercedes G63 cùng năm, cùng giá và cùng dự đoán xuất hiện trong nhóm sai số tuyệt đối lớn; có thể là các tin tương tự hoặc trùng, chưa xác nhận là cùng xe.

Để kiểm tra rộng hơn, một bộ lọc đơn giản tìm cụm “cho thuê”, “thuê xe”, “trả trước” và dạng không dấu trong **tiêu đề**. Nó gắn cờ **24 tin train và 10 tin test**. Trong 10 tiêu đề test, có 4 tiêu đề ghi cho thuê, 1 tiêu đề ghi trả trước 15 triệu với giá lưu 15 triệu; 5 tiêu đề còn lại nhắc trả trước nhưng giá lưu khác khoản trả trước. Đây là rà soát tiêu đề lưu sẵn, chưa xác minh lại từng trang hoặc kết luận 10 giá đều sai. Bộ lọc có thể bỏ sót hoặc gắn cờ nhầm; danh sách đầy đủ ở `suspect_target_titles.csv`.

Sau đó đã đối chiếu từng tin với mô tả thô lưu cùng lần crawl. Kết quả và bằng chứng cho từng tin được ghi trong [báo cáo xác minh 34 tin](XAC_MINH_34_TIN_GIA_THUE_TRA_TRUOC.md): 8 tin cho thuê, 3 tin có giá lưu là khoản trả trước hoặc khoản trả người bán khi còn nợ, 2 tin có giá mâu thuẫn mô tả, 1 tin bán hoặc cho thuê chưa rõ giá, 3 tin khớp giá trong mô tả và 17 tin chưa xác nhận giá tổng. Đây vẫn chỉ là đối chiếu bản lưu, không phải xác minh trang hiện tại.

Nếu **chỉ tạm bỏ 10 tin được gắn cờ khỏi test**, mô hình gốc đạt MAE **151,42 triệu**, MAPE **18,46%** trên 9.747 tin; baseline lần lượt **162,19 triệu** và **33,35%**. Đây là phân tích thăm dò được đặt ra sau khi xem dữ liệu, test đã thay đổi và 24 tin train gắn cờ vẫn được giữ khi huấn luyện. Không coi các số này là kết quả chính, bằng chứng rằng những tin còn lại đúng, hay đánh giá sau khi làm sạch và huấn luyện lại.

## 6. Tin nghi trùng và giới hạn

Đã đối chiếu thủ công 72 cặp ưu tiên xuyên train/test; 33 cặp có bằng chứng mạnh về nội dung hoặc hình ảnh dùng lại nhưng danh tính xe chưa được xác nhận độc lập. Khi giữ nguyên test gốc và huấn luyện lại sau khi loại 33 tin train liên quan, MAE đổi từ **151,56** xuống **151,21 triệu đồng**. Việc chọn cặp dựa vào phép chia gốc nên đây chỉ là kiểm tra độ nhạy sau quan sát. Kết quả chia tập lại sử dụng test khác và không cho phép quy mọi thay đổi điểm cho việc xử lý trùng. Chi tiết: [báo cáo so sánh](BAO_CAO_SO_SANH_TACH_TRUNG.md).

Giá rao không phải giá giao dịch; dữ liệu được thu thập trong thời gian ngắn, có thể không đại diện thị trường và còn thiếu kilomet, phiên bản, tình trạng hoặc tin trùng. Để có đánh giá độc lập hơn cần xác minh các tin nghi giá thuê/trả trước, xây dựng quy tắc mục tiêu và ghép nhóm trước khi chia, sau đó đánh giá trên dữ liệu chưa sử dụng; không khẳng định tập mới hiện đã có sẵn.

## 7. Tệp và cách tái lập

Kết quả tại `data/analysis/used-cars-v1-cefc90b244c173b6/rq2_extended/`: `rq2_extended.json` chứa chỉ số và hash đầu vào; `rq2_error_overview.png` là biểu đồ; hai CSV chứa các trường hợp cần đối chiếu. Dashboard chỉ hiển thị báo cáo mở rộng khi hash mô hình, tập chia, dự đoán và kết quả gốc khớp.

Từ PowerShell tại `D:\DATA`:

```powershell
& '.\.venv\Scripts\python.exe' -m car_data rq2-review --dataset-id used-cars-v1-cefc90b244c173b6
```

Lệnh tính lại các tệp trong `rq2_extended/`, không huấn luyện lại hoặc chỉnh sửa dataset và mô hình gốc.
