# Lời dẫn gợi ý — Báo cáo cuối kỳ Khoa học dữ liệu

Nhóm có thể dùng lời dẫn này cho khoảng 8–10 phút và điều chỉnh theo thời lượng giảng viên giao. Nội dung bám theo 15 slide; không cần đọc nguyên văn.

## 1. Giới thiệu đề tài

Nhóm 16 trình bày đồ án phân tích các yếu tố liên hệ với giá rao và xây dựng mô hình dự đoán giá rao ô tô cũ. Mục tiêu là xây dựng một quy trình từ dữ liệu thô tới kết quả có thể khám phá trên dashboard.

## 2. Thành viên nhóm

Nhóm gồm Lê Quang Lợi, Ngô Thanh Thảo và Nguyễn Thị Khánh Vân. Mã sinh viên của từng thành viên được ghi trên slide.

## 3. Bài toán và câu hỏi nghiên cứu

Nhóm nghiên cứu hai câu hỏi: những đặc điểm như tuổi xe liên hệ với giá rao như thế nào, và các mô hình dự đoán có cải thiện so với baseline trung vị hay không. Với giả thuyết H2, nhóm đặt mốc cải thiện MAPE ít nhất 5 điểm phần trăm. Giá rao là giá người bán đăng, không phải giá đã giao dịch.

## 4. Quy trình dữ liệu

Nhóm thu thập 64.501 quan sát đầu vào, chuẩn hóa và lọc để tạo dataset 48.664 tin. Sau khi đối chiếu các trường hợp giá đáng nghi, nhóm tạm loại 57 tin đã duyệt, còn 48.607 tin trong phạm vi báo cáo chính. Việc loại này không đồng nghĩa những tin còn lại chắc chắn đều đúng.

## 5. Nguồn và giá

Trong tập chính có 22.142 tin Bonbanh, 20.227 tin Chợ Tốt và 6.238 tin Oto.com.vn. Giá rao trung vị là 490 triệu đồng. Biểu đồ giá chỉ hiển thị tới 2 tỷ để dễ quan sát; vẫn có 3.539 tin trên mức này. Số lượng theo nguồn không phải thị phần thị trường.

## 6. Kilomet

Có 40.865 tin có kilomet đủ điều kiện và 7.742 tin chưa đủ điều kiện. Nhóm giữ lại giá trị nguồn và cờ lý do. EDA có thêm 2.827 giá trị ước lượng bằng trung vị nhóm, được tạo trên dataset gốc và đánh dấu riêng. Khi huấn luyện, mô hình dùng một trung vị khác được học từ phần train cùng cờ thiếu; không dùng giá trị ước lượng của EDA làm dữ liệu train.

## 7. Khám phá theo tuổi xe

Giá rao trung vị nhìn chung thấp hơn ở nhóm xe nhiều tuổi. Tuy vậy, đây là so sánh giữa những tin khác nhau, mỗi nhóm khác về dòng, cấu hình và tình trạng. Không nên coi biểu đồ là đường mất giá theo thời gian của một chiếc xe.

## 8. Thiết kế đánh giá

Sau rà soát giá, nhóm có 38.879 tin train và 9.728 tin test; trên train dùng 5 fold theo nhóm để hạn chế tin nghi trùng đã biết xuất hiện ở cả hai phía. Tiền xử lý được học trong từng fold train. Tuy nhiên, tập test đã được xem trong quá trình phát triển và có thể vẫn còn các tin nghi trùng chưa được nhận diện, nên kết quả test chỉ có tính thăm dò.

## 9. Kết quả RQ1

Hồi quy OLS dùng 31.604 tin train thỏa điều kiện kilomet. Khi xét các biến trong mô hình, thêm một năm tuổi liên hệ với giá rao thấp hơn khoảng 7,48%; khoảng tin cậy HC3 là từ âm 7,65% đến âm 7,31%. Đây là liên hệ thống kê có điều kiện, không chứng minh tuổi xe gây ra mức chênh lệch đó hay chứng minh mức khấu hao của một xe cụ thể. Trong phép xáo trộn nhóm biến cũ trên 48.664 tin, hãng cùng dòng và tuổi cùng kilomet là hai nhóm có vai trò lớn với HGB. Chưa nên chuyển thứ hạng này sang tập 48.607 tin khi chưa chạy lại.

## 10. So sánh 5 fold

Nhóm so sánh baseline trung vị, Ridge, HistGradientBoosting và XGBoost trên cùng các fold. MAE trung bình lần lượt là 183,73; 185,82; 156,88 và 165,77 triệu đồng. HistGradientBoosting thấp nhất theo MAE trong bốn cấu hình thử. Tuy nhiên, baseline tốt nhất theo MdAPE, vì vậy thứ hạng tùy thước đo.

## 11. Kết quả test đã xem

Trên 9.728 tin test, HGB có MAE 152,82 triệu và MAPE 19,81%; baseline tương ứng 162,34 triệu và 34,31%. MAE là sai số tuyệt đối trung bình, RMSE nhấn mạnh sai số lớn, MAPE là sai số phần trăm trung bình và MdAPE là trung vị sai số phần trăm. Baseline có MdAPE thấp nhất, còn XGBoost có RMSE thấp nhất trong bảng này.

## 12. H2 và các phân khúc giá

MAPE của HGB thấp hơn baseline 14,50 điểm phần trăm, vượt mốc 5 điểm đã đề xuất, nhưng chưa thể xác nhận H2 trên tập độc lập vì test đã được xem. Ở các nhóm giá từ 1 tỷ, HGB có MAE cao hơn baseline trong phép thử này; nhóm giá cao cũng có sai số tuyệt đối lớn hơn. Cần đánh giá thêm dữ liệu mới và các xe hiếm.

## 13. Dashboard

Dashboard cho phép lọc tin, xem EDA, kiểm tra chất lượng và tham khảo mô hình. Để xem phạm vi 48.607 tin, bật lựa chọn tạm loại các tin giá đã rà soát. Các kết quả cũ trên 48.664 tin được ghi riêng. Giá dự đoán là tham khảo giá rao tại bối cảnh dữ liệu, không phải dự báo tương lai.

## 14. Kết luận và hạn chế

Đồ án đã kết nối quy trình dữ liệu, phân tích và mô hình vào dashboard. Kết quả RQ1 cho thấy liên hệ âm giữa tuổi và giá rao; HGB đạt MAE validation thấp nhất trong bốn cấu hình. Các hạn chế chính gồm dữ liệu thiếu, khả năng trùng, sai lệch chọn mẫu và test đã xem. Bước tiếp theo là đánh giá trên dữ liệu độc lập mới theo thời gian.

## 15. Trao đổi

Nhóm xin cảm ơn thầy cô và các bạn. Nhóm sẵn sàng trả lời câu hỏi.
