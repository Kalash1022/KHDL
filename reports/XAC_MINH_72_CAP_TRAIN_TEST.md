# Xác minh 72 cặp tin nghi trùng giữa train và test

## Phạm vi và nguồn bằng chứng

Rà soát 72 cặp ưu tiên từ `duplicate_scan_additional_pairs.csv` có một tin ở tập train và một tin ở tập test theo `split.json`. Đây là một tập con ưu tiên, **không phải mọi cặp có thể trùng giữa hai tập**. Có 119 tin khác nhau; các cặp có thể dùng chung một tin.

Đã đọc mô tả gốc lưu trong snapshot khi crawl, kiểm tra các trường dữ liệu và xem trực tiếp một ảnh đại diện cho mỗi tin khi ảnh còn truy cập được. Có 112/119 ảnh tải được; 7 ảnh trả về HTTP 404, ảnh thiếu liên quan đến 6 cặp. Chín bảng ảnh phục vụ kiểm tra nằm trong `.local-backup/cross-split/`, đặt tên `photos_01.jpg` đến `photos_09.jpg`; cột `photo_sheet` trong bảng kết quả chỉ bảng ảnh tương ứng. Ảnh là nội dung công khai tại thời điểm truy cập, có thể đã thay đổi hoặc bị xóa về sau.

Kết luận trong bảng là bằng chứng từ thông tin rao và ảnh; **không phải xác thực độc lập danh tính chiếc xe**. Người đăng có thể dùng lại hình hoặc mô tả. Vì vậy, không coi một biển số chỉ xuất hiện trong văn bản sao chép là xác nhận pháp lý.

## Kết quả

| Kết quả đối chiếu | Số cặp |
| --- | ---: |
| Hai mô tả ghi cùng biển số | 6 |
| Các cặp còn lại có ảnh đại diện trông như cùng khung hình và mô tả giống nhau | 27 |
| Ảnh có khác biệt đáng chú ý, cần kiểm tra thêm | 2 |
| Chưa đủ cơ sở để kết luận dựa trên ảnh đại diện và mô tả | 37 |

Tổng cộng có **33 cặp có bằng chứng mạnh cho thấy nội dung rao được dùng lại**: 6 cặp theo thông tin biển số trong mô tả và 27 cặp còn lại theo ảnh cùng khung hình cùng mô tả. Trong cả 72 cặp, 32 cặp có ảnh trông như cùng khung hình; số này bao gồm 5 trong 6 cặp có thông tin biển số giống nhau. Cách phân loại dựa vào quan sát ảnh thu nhỏ, không phải so sánh ảnh bằng mã băm. Không có cặp nào được xác nhận độc lập về danh tính xe.

72 cặp liên quan tới **56 bản ghi test**. Riêng 33 cặp có bằng chứng mạnh liên quan **26 bản ghi test và 32 bản ghi train**; đây là số bản ghi khác nhau, không phải số xe hay số mẫu cần xóa. Những cặp này làm tăng mức độ đáng quan tâm về rò rỉ thông tin, nhưng chưa thể định lượng ảnh hưởng đến MAE/MAPE của mô hình mà chưa thực hiện cách đánh giá bổ sung.

## Một số trường hợp đáng chú ý

- **Cặp 42:** hai tin Toyota Innova Cross có cùng biển số được ghi trong mô tả; ảnh đại diện trông như cùng khung hình. Đây là bằng chứng mạnh về nội dung rao được dùng lại, nhưng chưa xác thực xe ngoài đời.
- **Cặp 7:** hai tin Ford Explorer có mô tả tương đồng và ảnh đại diện trông như cùng khung hình, dù ở hai nguồn khác nhau.
- **Cặp 2:** hai tin VinFast VF8 có mô tả và số km giống nhau nhưng ảnh đại diện một xe trắng, một xe tối màu. Không thể mặc định chúng là cùng xe; cũng không thể loại trừ ảnh minh họa hoặc đăng nhầm.
- **Cặp 6:** trường năm dữ liệu đều là 2026 nhưng một mô tả ghi sản xuất 2025; cần kiểm tra năm gốc.
- **Cặp 36:** tiêu đề ghi 2026, mô tả ghi sản xuất 2025 và đăng ký 2026; trường năm trong dataset là 2025. Không suy ra trường năm của dataset sai chỉ từ tiêu đề.
- **Cặp 41:** nhiên liệu hai bản ghi lần lượt là xăng và dầu; cần kiểm tra nguồn gốc trường nhiên liệu.
- **Cặp 45:** mô tả cùng biển số nhưng năm đăng ký được ghi khác nhau trong hai tin; cần kiểm tra thêm.
- **Các cặp 17, 19, 20, 29, 68–71:** một số mô tả ghi đơn vị `Miles` trong khi trường số km gốc đã thu thập ghi `km`. Cần xác minh đơn vị, không tự chuyển đổi khi chưa có nguồn chắc chắn.

## Tệp kết quả và giới hạn

- `data/analysis/used-cars-v1-cefc90b244c173b6/modeling/cross_split_72_manual_review.csv`: 72 cặp, URL từng tin, phía train/test, kết quả xem ảnh, loại bằng chứng và lưu ý từng cặp. CSV dùng UTF-8 có BOM.
- `data/analysis/used-cars-v1-cefc90b244c173b6/modeling/cross_split_72_manual_review_summary.json`: tổng số và hash của tệp đầu vào/kết quả.
- Quy tắc chọn cặp và các danh sách ứng viên rộng hơn được mô tả tại [báo cáo sàng lọc toàn bộ](RA_SOAT_TOAN_BO_TIN_NGHI_TRUNG.md).

Không thay đổi dataset, nhãn chia tập, mô hình hoặc các chỉ số đã công bố. Sau khi quyết định chính sách xử lý tin có bằng chứng mạnh, có thể tạo một phép đánh giá độ nhạy riêng: giữ cùng nhóm những cặp được chọn một cách bảo thủ, chia lại tập và huấn luyện lại; báo cáo đây là kết quả mới, cùng các hạn chế về ghép nhầm và bỏ sót.
