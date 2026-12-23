# Lời dẫn báo cáo cuối kỳ — Nhóm 16

Thời lượng gợi ý 8–10 phút, điều chỉnh theo yêu cầu giảng viên. Số thứ tự khớp với slide.

1. **Mở đầu.** Nhóm trình bày quá trình phân tích yếu tố liên hệ và dự đoán giá rao ô tô cũ.
2. **Thành viên.** Giới thiệu Lê Quang Lợi, Ngô Thanh Thảo và Nguyễn Thị Khánh Vân theo thông tin trên slide.
3. **Mục tiêu.** RQ1 nghiên cứu mối liên hệ giữa đặc điểm xe và giá rao; RQ2 đánh giá sai số dự đoán so với baseline. Giá rao không nhất thiết là giá giao dịch.
4. **Dữ liệu.** Từ 64.501 quan sát, dataset gốc có 48.664 tin. Sau rà soát và tạm loại 57 tin giá, tập chính gồm 48.607 tin.
5. **Nguồn và giá.** Ba nguồn gồm Bonbanh, Chợ Tốt và Oto.com.vn. Giá rao trung vị là 490 triệu; biểu đồ giá cắt tại 2 tỷ nên còn các tin giá cao ở ngoài hình.
6. **Kilomet.** Có 40.865 tin có km đủ điều kiện và 7.742 tin chưa đủ điều kiện. Giá trị ước lượng trên EDA được đánh dấu; mô hình dùng cách xử lý thiếu riêng trong pipeline.
7. **Khám phá.** Tuổi xe trung vị là 6 năm. Giá trung vị nhìn chung giảm ở nhóm xe nhiều tuổi hơn; đây là so sánh giữa các nhóm xe khác nhau, không phải theo dõi một xe.
8. **Chia tập.** Có 38.879 train và 9.728 test; dùng 5 fold theo nhóm trên train để hạn chế rò rỉ. Test và một phần bằng chứng đã được xem nên kết quả chỉ thăm dò.
9. **OLS.** Trên 31.604 tin train đủ điều kiện, thêm một năm tuổi liên hệ với giá thấp hơn khoảng 7,48% sau khi điều chỉnh các biến của mô hình. Không kết luận nguyên nhân hay mức khấu hao cá nhân.
10. **PDP mới.** Đường tuổi dùng toàn bộ 38.879 tin train; đường kilomet dùng 32.635 tin có km quan sát. Hai HGB cho xu hướng khá gần nhau. PDP là trung bình dự đoán khi thay một biến, có thể tạo tổ hợp xe ít thực tế, không chứng minh nhân quả.
11. **Validation.** So sánh năm cấu hình trên cùng 5 fold: HGB trung vị có MAE 156,88 triệu và HGB NaN 157,05 triệu; MAPE tương ứng 19,32% và 19,27%. Một phép thử khác không dùng km đạt 156,06 triệu nên lựa chọn mặc định không chứng minh nó tối ưu trong mọi cấu hình.
12. **Test.** HGB trung vị có MAE 152,82 triệu và HGB NaN 153,24 triệu; MAPE đều làm tròn thành 19,81%. Baseline có MdAPE thấp nhất và XGBoost có RMSE thấp nhất trong bảng. Test đã được xem trước.
13. **H2 và phân khúc.** MAPE HGB trung vị thấp hơn baseline 14,50 điểm phần trăm trên test đã xem, vượt mốc 5 điểm nhưng chưa xác nhận độc lập. Trên nhóm giá 1–2 tỷ, Ridge có MAE thấp nhất trong các phương án.
14. **Dashboard.** Người dùng có thể chọn HGB trung vị, HGB NaN, Ridge, XGBoost hoặc baseline; baseline cần năm sản xuất và không dùng km. Bộ lọc tập chính tạm loại 57 tin; các giá trị km ước lượng trong EDA được đánh dấu.
15. **Kết luận và hạn chế.** HGB trung vị và NaN cho kết quả gần nhau. Còn giới hạn về trùng tin, dữ liệu thiếu và tính đại diện; cần tập dữ liệu mới độc lập để xác nhận H2.
16. **Kết thúc.** Cảm ơn thầy cô và các bạn, mời đặt câu hỏi.
