# Thống kê rà soát giá trên toàn bộ dataset

## Phạm vi và kết luận

Đã quét toàn bộ **48.664 tin đang được giữ** trong dataset `used-cars-v1-cefc90b244c173b6`. Trong các tin đã được đối chiếu thủ công đến lúc này, có **57 tin riêng biệt được đề xuất tạm loại** theo chính sách giá đang thảo luận. Đây **không phải tổng số cuối cùng**: kết quả quét chứa nhiều dấu hiệu chưa được đối chiếu thủ công, có thể báo nhầm hoặc bỏ sót. Không có tin nào thực sự bị loại bởi báo cáo này.

Trước đó pipeline đã loại **15.837** trong **64.501 quan sát đầu vào**; 15.837 này không nằm trong 48.664 tin được quét và không cộng vào 57 tin đề xuất tạm loại bổ sung.

Đã ghép 48.664 tin với bản thô lưu cùng nguồn, mã tin, thời gian crawl, snapshot và dòng nguồn; đối chiếu mã băm observations và tệp raw. **48.225** mô tả có trong `raw_json`; **439** mô tả còn lại được khôi phục từ bản HTML/JSON đã lưu cùng quan sát, kiểm tra hash và metadata. Đọc được mô tả không có nghĩa mô tả luôn chứa đủ thông tin về giá. Không kiểm tra lại các trang hiện tại.

## 1. Kết quả quét tự động

Các số trong bảng là **dấu hiệu cần xem**, không phải số tin sẽ bị loại. Các nhóm có thể giao nhau:

| Dấu hiệu tìm kiếm hoặc cờ đã có | Số tin |
|---|---:|
| Nhắc đến cho thuê, thuê xe hoặc giá thuê | 90 |
| Nhắc đến trả trước, trả góp, góp tiếp hoặc nhận nợ | 5.427 |
| Nhắc đến khoản thanh toán theo kỳ gần một từ chỉ giá, thuê hoặc trả | 80 |
| Có cờ tự động cũ `price_conflict_description` | 692 |
| Có cờ tự động cũ `price_ambiguous_description` | 35 |
| Có cờ cũ giá thấp cần kiểm tra | 524 |

Có **6.656 tin riêng biệt** có ít nhất một trong các dấu hiệu trên; **42.008 tin** không khớp những dấu hiệu được sử dụng. Không cộng các dòng trong bảng vì một tin có thể có nhiều dấu hiệu. Không thể nói 42.008 tin kia chắc chắn sạch: cách diễn đạt khác hoặc thiếu thông tin có thể làm phép tìm bỏ sót. Không phát hiện giá thiếu, bằng 0 hoặc âm trong 48.664 tin đã giữ.

Số lượng theo nguồn:

| Nguồn | Tin đã quét | Tin có ít nhất một dấu hiệu |
|---|---:|---:|
| Bonbanh | 22.143 | 2.581 |
| Chợ Tốt | 20.275 | 2.489 |
| Oto | 6.246 | 1.586 |

Danh sách ứng viên và dấu hiệu riêng của mỗi tin: [candidates.csv](../data/analysis/used-cars-v1-cefc90b244c173b6/price_review_scan/candidates.csv). Đây là tập tìm kiếm rộng; ví dụ quảng cáo trả góp thường vẫn là tin bán có giá hợp lệ.

## 2. Những tin đã đối chiếu thủ công

Kết quả thủ công hiện gồm 34 tin của đợt trước, toàn bộ 90 tin khớp từ khóa thuê và một mẫu ngẫu nhiên cố định 40 trong 692 tin mang cờ mâu thuẫn cũ. Sau khi bỏ trùng, đã xem **154 tin riêng biệt**; không phải 154 tin đều cần loại.

Trong số đó có **57 tin riêng biệt được đề xuất tạm loại**, phân loại theo bằng chứng trong bản lưu:

| Lý do đề xuất tạm loại | Số tin |
|---|---:|
| Nội dung chỉ cho thuê | 17 |
| Giá lưu là khoản trả trước hoặc khoản trả người bán khi còn nợ | 4 |
| Giá bán trong mô tả khác giá lưu, cần đối chiếu | 27 |
| Có cả bán và cho thuê, chưa rõ giá lưu ứng với giao dịch nào | 5 |
| Hình thức thuê/góp chưa rõ giá bán toàn bộ | 2 |
| Nội dung là dịch vụ/tìm xe, không phải một tin bán xe cụ thể | 2 |
| **Tổng số tin riêng biệt** | **57** |

Trong phép chia mô hình gốc, 57 tin gồm **43 train và 14 test**. Danh sách có mã quan sát, đường dẫn và bằng chứng: [reviewed_proposed_exclusion_subset.csv](../data/analysis/used-cars-v1-cefc90b244c173b6/price_review_scan/reviewed_proposed_exclusion_subset.csv). Nhãn “mâu thuẫn” có nghĩa hai giá được ghi khác nhau, **không xác định giá nào đúng**; việc tạm loại là giả định để kiểm soát rủi ro theo chính sách đề xuất.

Đối với 90 tin có dấu hiệu thuê, 17 tin chỉ cho thuê; trong đó 8 đã biết từ đợt 34 tin, 9 tin được tìm thêm. Các tin còn lại có thể đồng thời chào bán hoặc chỉ nhắc đến thuê trong bối cảnh khác. Xem [rental_manual_review_90.csv](../data/analysis/used-cars-v1-cefc90b244c173b6/price_review_scan/rental_manual_review_90.csv). Chẳng hạn Oto **23447500** có giá bán trong mô tả **460 triệu**, khớp giá lưu, dù cũng chào thuê; không xếp tin này vào nhóm giá mâu thuẫn.

Trong mẫu **40/692** cờ mâu thuẫn cũ, có 23 tin mô tả một giá bán khác giá lưu và 1 tin có giá lưu là khoản trả trước; 16 tin còn lại gồm giá mô tả khớp nhưng bộ trích cũ hiểu sai đơn vị, giá phụ kiện, hoặc có nhiều mức trong đó có mức khớp. Xem [conflict_sample_40_manual.csv](../data/analysis/used-cars-v1-cefc90b244c173b6/price_review_scan/conflict_sample_40_manual.csv). Đây chỉ là mẫu của nhóm có cờ, không suy tỷ lệ thành số tin cần loại của toàn bộ dataset.

Ví dụ cờ sai: mô tả ghi giá **2 tỷ 679**, khớp giá lưu, nhưng bộ trích cũ chỉ lấy **2 tỷ**; một tin khác nêu giá trị dàn loa và bị nhận nhầm là giá xe. Vì vậy không thể kết luận **692 tin** đều phải loại.

## 3. Giới hạn và tái lập

Quét từ khóa là bước tìm kiếm, không xác nhận bản chất giá; số 6.656 không phải số loại hay cận trên của số loại. Số 57 chỉ là tập con có lý do tạm loại từ các phần đã rà soát, không khẳng định số loại cuối cùng bằng 57. Cần tiếp tục đối chiếu những tin chưa xem và đánh giá khả năng bỏ sót; thông tin trên trang đã có thể thay đổi kể từ lần crawl.

Dữ liệu gốc, tập chia và mô hình giữ nguyên. Không cài quy tắc lọc vào pipeline, không tạo dataset mới. Các tệp được ghi riêng trong `data/analysis/<dataset_id>/price_review_scan/`. Chạy lại phép quét bằng `python -m reports.scan_price_candidates`; tệp tổng hợp thủ công có thể tái tạo bằng `python -m reports.compile_price_manual_reviews`. Hai lệnh này chỉ tạo báo cáo rà soát.
