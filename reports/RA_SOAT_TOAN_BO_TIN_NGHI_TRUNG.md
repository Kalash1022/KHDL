# Sàng lọc toàn bộ dữ liệu để tìm tin nghi trùng

## Phạm vi

Đợt sàng lọc tự động này xét dataset `used-cars-v1-cefc90b244c173b6` và nguồn raw được lưu cùng dataset:

- **48.664 tin được giữ lại** trong `observations.csv`.
- **15.837 tin bị loại** trong `excluded.csv`, được kiểm tra riêng, tổng cộng **64.501 tin**. Các tin bị loại vẫn giữ nguyên lý do loại; không phải mọi tin bị loại đều là tin trùng.

Hash của hai tệp đầu vào và snapshot raw được đối chiếu với manifest trước khi quét. Không xóa hoặc gộp tin; dataset và kết quả huấn luyện không bị thay đổi.

Đây là **sàng lọc tự động**, không phải đối chiếu thủ công tất cả tin và không chứng minh tất cả tin trùng đã được tìm thấy. Kết quả là *cặp tin nghi vấn*: một tin có thể xuất hiện trong nhiều cặp, nên số cặp không phải số xe trùng hoặc số tin cần xóa. Mô tả giống nhau có thể do người bán sao chép hoặc dùng nội dung mẫu.

## 1. Rà soát lại 220 nhóm ban đầu

Quy tắc cũ chỉ xét các tin khác nguồn, cùng hãng, dòng xe, năm, nhiên liệu, địa điểm và số km quan sát chính xác, với km dương và không tròn đến hàng nghìn. Trong 48.664 tin được giữ lại, **5.672 tin** đủ điều kiện này; 42.992 tin còn lại không được quy tắc cũ so sánh.

Toàn bộ **220 nhóm, 578 tin và 707 cặp** của quy tắc cũ đã được đối chiếu tự động bằng mô tả lưu khi crawl:

| Kết quả đối chiếu mô tả | Số cặp |
| --- | ---: |
| Tương đồng cao, cần xác minh | 233 |
| Có đoạn tương đồng, cần xem thêm | 118 |
| Chưa đủ bằng chứng từ mô tả | 356 |

Có 7 tin không có mô tả để so sánh. Có 186 cặp được gắn ít nhất một cảnh báo về trường dữ liệu, tiêu đề hoặc giá; cảnh báo có thể do cách ghi hay cách chuẩn hóa, chưa phải lỗi đã xác nhận. Đợt kiểm tra trước đã xem kỹ mẫu 50 nhóm; 39 cặp có ghi chú bằng chứng từ mẫu được giữ trong bảng kết quả. Bảng cũ [rà soát mẫu](RA_SOAT_MAU_TIN_NGHI_TRUNG.md) vẫn được giữ để đối chiếu.

- `candidate_review_all_groups.csv`: tổng hợp đủ 220 nhóm.
- `candidate_review_all_pairs.csv`: đủ 707 cặp, kết quả đối chiếu và cảnh báo.
- `candidate_review_all_records.csv`: thông tin từng tin, không chép lại mô tả gốc.

## 2. Quét bổ sung bằng mô tả

Đối với **48.664 tin được giữ lại**, bộ quét đối chiếu dữ liệu gốc của toàn bộ tin; **43.538 tin có mô tả đủ dài** theo tiêu chí của bộ quét. Bộ quét so sánh các mô tả trong cùng nhóm hãng/dòng xe, năm không chênh quá hai năm khi cả hai năm đã biết, và tìm thêm URL chuẩn hóa trùng nhau. Các đoạn quảng cáo quá phổ biến không được dùng đơn lẻ để đề xuất cặp.

- Có **12.336 cặp ứng viên** theo URL/mô tả; **12.176 cặp** trong số đó nằm ngoài cùng nhóm cũ.
- Có **174 cặp ngoài nhóm cũ** được ưu tiên vì cùng năm, cùng số km không tròn và mô tả tương đồng. Chúng vẫn chưa được xác minh là cùng xe.
- Các cặp có thể chỉ dùng chung mẫu quảng cáo; cặp dùng tên hãng/dòng khác nhau, mô tả ngắn, thiếu hoặc bị sửa nhiều vẫn có thể bị bỏ sót.

Tệp `duplicate_scan_additional_pairs.csv` ghi từng cặp, liên kết, mức tương đồng và cột ưu tiên. Không xuất nội dung mô tả hoặc thông tin liên hệ ra bảng này.

Đã quét bổ sung cả 15.837 tin bị loại: 14.457 tin trong số này có mô tả đủ điều kiện. Tệp `duplicate_scan_excluded_pairs.csv` có **8.880 cặp ứng viên liên quan ít nhất một tin bị loại**, gồm 1.492 cặp giữa tin được giữ và tin bị loại, 7.388 cặp gồm hai tin bị loại. Trong đó 191 cặp được ưu tiên xem trước; toàn bộ vẫn chưa xác minh. Các cặp này không nằm trong bảng 12.336 cặp chỉ gồm tin được giữ lại.

## 3. Quét bổ sung bằng số km

So sánh tin có cùng hãng, dòng, năm và địa điểm sau chuẩn hóa, cả cùng nguồn và khác nguồn. Các cặp có km bằng nhau hoặc chênh tối đa **1.000 km và 3% của số nhỏ hơn** được đưa vào danh sách; không dùng giá để loại cặp. Ngưỡng này là lựa chọn để tìm ứng viên, không phải quy tắc xác định cùng xe.

Với 48.664 tin được giữ lại, **40.916 tin** có đủ trường cần thiết; **7.748 tin** không so sánh được bằng quy tắc này. Thu được **24.847 cặp**: 16.462 cặp cùng số km tròn đến hàng nghìn, 1.350 cặp cùng km không tròn và 7.035 cặp có km gần nhau. Số km tròn phổ biến nên nhiều cặp có thể là xe khác nhau. Tệp `candidate_mileage_all.csv` có đường dẫn tin, mức chênh km, cờ khác nhiên liệu/hộp số và cờ cặp thuộc hai tập train/test.

Trong số này, 7.737 cặp nằm ở hai tập train/test. Đây chỉ là **nguy cơ rò rỉ cần kiểm tra**, không chứng minh mô hình đã bị rò rỉ: cùng thông số và số km có thể là hai xe khác nhau. Bộ quét mô tả có 72 trong 174 cặp ưu tiên mới nằm ở hai tập; nên xem các cặp này trước khi kết luận về chất lượng đánh giá mô hình.

Đối với 15.837 tin đã bị loại, 6.531 tin có đủ trường cho cách quét km và 9.306 tin không đủ. Tệp `candidate_mileage_excluded.csv` có **5.709 cặp liên quan ít nhất một tin bị loại**: 3.931 cặp giữa tin bị loại và tin được giữ, 1.778 cặp gồm hai tin bị loại. Cột trạng thái cho biết bên nào bị loại.

Các danh sách từ quét mô tả và quét km có phần giao nhau; không cộng các số cặp để suy ra tổng số xe trùng.

## Cách dùng kết quả

Các bảng nằm trong `data/analysis/used-cars-v1-cefc90b244c173b6/modeling/`. Mở bằng VS Code hoặc Excel; CSV dùng UTF-8 có BOM. Nên ưu tiên `duplicate_scan_additional_pairs.csv`, lọc `priority = review_first` và `in_original_candidate_group = False`; sau đó đối chiếu từng cặp với ảnh hoặc thông tin nhận dạng đáng tin cậy. Nếu đường dẫn không còn hoạt động, cần giữ trạng thái chưa xác nhận.

Không loại, gộp hoặc thay đổi tập train/test chỉ vì hai tin xuất hiện trong bảng ứng viên. Sau khi xác minh được một quy tắc xử lý phù hợp, cần tạo phiên bản dữ liệu mới và huấn luyện, đánh giá lại mô hình; không chỉnh sửa ngầm kết quả hiện có.

## Chạy lại các phép quét

Từ PowerShell trong `D:\DATA`:

```powershell
& '.\.venv\Scripts\python.exe' -m car_data.duplicate_scan --dataset-id used-cars-v1-cefc90b244c173b6
& '.\.venv\Scripts\python.exe' -m car_data.duplicate_scan --dataset-id used-cars-v1-cefc90b244c173b6 --include-excluded
& '.\.venv\Scripts\python.exe' -m car_data.duplicate_mileage_audit --dataset-id used-cars-v1-cefc90b244c173b6
& '.\.venv\Scripts\python.exe' -m car_data.duplicate_mileage_audit --dataset-id used-cars-v1-cefc90b244c173b6 --include-excluded
```

Các lệnh ghi đè **tệp kết quả quét tương ứng**; chúng không ghi đè dataset hay các bảng rà soát thủ công trước đó. Các kết quả phụ thuộc phiên bản dataset và ngưỡng nêu trên.
