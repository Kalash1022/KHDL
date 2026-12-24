# Đối chiếu thay đổi và giới hạn

## Thay đổi từ bản V2

| Nội dung | V2 | Bản nộp |
|---|---|---|
| Phạm vi | Tập 48.607; test đã xem | Giữ nguyên, thêm chi tiết 57 tin theo manifest và giải thích 33/72 cặp ưu tiên chỉ thuộc phép chia cũ. |
| Chia nhóm | Kiểm tra hash và dùng `validate_split` | Xuất trực tiếp số giao ID/nhóm sau lọc cho train/test và từng fold; năm fold bao phủ đúng mỗi ID train một lần, 30 tổ hợp cấu hình-fold. |
| OLS | Có các hệ số và KTC HC3 | Tính lại, đối chiếu hạng và leverage; bốn điểm gần 1 khiến KTC HC3 của đặc tả gốc và thêm dòng không đáng tin. Trình bày KTC của phép bỏ tạm bốn điểm và giữ hệ số cùng giới hạn. |
| RQ2 | MAE, RMSE, MAPE, MdAPE, tỷ lệ dưới 10%/20% | Tính lại RMSE sáu cấu hình từ dự đoán từng ID, thêm ngưỡng 30%, MAPE so baseline, nhóm giá từ 500 triệu và kiểm tra đóng góp MAE từ số chưa làm tròn. |
| Mô hình | Có kết quả sáu cấu hình và chênh theo fold | Thêm bảng cấu hình được đối chiếu mã, phân biệt lựa chọn MAE validation, tiêu chí H2 theo MAPE và mặc định dashboard. |
| Hình và tài liệu | Hình EDA, PDP, ảnh dashboard, nguồn phương pháp | Tạo lại hình EDA với nhãn lớn hơn, đơn vị/nguồn rõ; giữ PDP, ảnh dashboard có sẵn. Bổ sung hai nghiên cứu xe cũ và sửa nhan đề Molnar theo nhà xuất bản. |
| Trình bày | Bản V2 14 trang | Bản nộp 15 trang, giữ bìa HUST, tên nhóm và mã sinh viên; sắp xếp mục kết luận liền mạch. |

## Bằng chứng và kết quả kiểm tra

- `ket_qua/kiem_tra_giao_nhom_truc_tiep.csv`: train/test và cả năm fold đều có 0 ID và 0 nhóm giao. Việc này chỉ liên quan nhóm đã nhận diện; không chứng minh mọi xe đăng lại được nhận ra.
- `ket_qua/ols_diagnostics_hc3.csv`: bốn điểm leverage gần 1 trong các đặc tả nguyên mẫu; sau bỏ tạm bốn điểm, leverage tối đa 0,2514. Các ma trận thiết kế được tính đều đủ hạng. Giá trị HC3 có thể hữu hạn mà vẫn bất ổn; vì vậy không dùng các khoảng gốc/thêm dòng như kết luận chắc chắn.
- `ket_qua/test_phan_phoi_sai_so.csv`: HGB trung vị MAE 152,8248 triệu, MAPE 19,8064%; baseline tương ứng 162,3396 triệu và 34,3067%. Test đã xem. HGB trung vị gần hơn baseline trên 46,40% tin, không có nghĩa HGB thắng trên đa số tin.
- Nhóm giá từ 500 triệu gồm 4.727 tin: MAE baseline 247,44 triệu, HGB 265,44 triệu. Đóng góp bốn nhóm theo số chưa làm tròn là 9,5148 triệu; 162,34 trừ 152,82 bằng 9,52 là hiệu các số đã làm tròn.
- RQ1/H1: có xu hướng âm có điều kiện trên mẫu OLS, không chứng minh khấu hao của một xe hoặc quan hệ nhân quả. Độ tăng R² khi thêm tuổi bình phương chỉ ở trong mẫu; chưa xác nhận dạng hàm chung.
- RQ2/H2: HGB không km có MAE validation nhỏ nhất trong sáu cấu hình đã xét; cả nó và HGB trung vị đạt ngưỡng chênh MAPE trên test đã xem. Kết quả H2 là thăm dò và không xác nhận độc lập. Không có bằng chứng rằng cả sáu cấu hình và quy tắc lựa chọn được đăng ký trước.
- `hash_nguon_truoc.json`, `hash_nguon_sau.json` và `ket_qua/bao_toan.json`: 80 tệp V2 được đối chiếu SHA-256, không thay đổi; trạng thái Git gốc không thay đổi. Hash dữ liệu, split, mã liên quan và kết quả đã lưu được script đối chiếu với manifest/kết quả gốc. Tồn tại bản sao mã và kết quả trong thư mục bàn giao.
- XeLaTeX biên dịch thành công từ bản nguồn sạch, 15 trang A4; không có cảnh báo tràn dòng, ký tự thiếu hay tham chiếu chưa xác định trong log cuối. Nội dung text của PDF tái biên dịch sạch khớp PDF bàn giao. Ảnh của 15 trang nằm trong `trang/` để kiểm tra.

## Hạn chế còn lại

1. Không có test độc lập chưa xem và chưa có phép đánh giá theo thời gian được khóa trước; không tối ưu/chọn lại theo test hiện tại.
2. Giá là giá rao, không phải giá giao dịch; dữ liệu là tin đăng, không có định danh độc lập của từng xe, không bảo đảm đã phát hiện hết trùng và không đại diện toàn thị trường.
3. HC3 không tự điều chỉnh phụ thuộc giữa các tin; thiếu kilomet và lựa chọn hãng đủ mẫu có thể gây thiên lệch mẫu OLS. Giá trị ước lượng EDA không phải số đo và không được thay vào OLS.
4. Các dự đoán out-of-fold theo từng tin không có đủ cho cả sáu cấu hình; CV dựa trên các metric và ID fold đã lưu, không giả tạo OOF.
5. Ảnh dashboard là ảnh chụp thật đã có ngày 23/12/2026; PDP là hình được kế thừa theo manifest trước, không tính lại trong lượt này. Một số nhãn trong hình PDP và ảnh dashboard khá nhỏ khi in; nên xem PDF ở mức phóng đại khi đọc chi tiết.
6. Bản làm việc ban đầu được tạo ngoài repo trong thư mục tạm; sau đó toàn bộ hồ sơ được sao chép vào D:\DATA\Bao_cao_IT4930_Nhom16_FINAL theo yêu cầu. Các kết quả kiểm tra trạng thái Git phản ánh thời điểm trước khi sao chép thư mục vào dự án.
