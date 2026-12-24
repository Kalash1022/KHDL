# Đối chiếu và phản biện báo cáo — Nhóm 16

Bản gốc là `D:\DATA\Bao_cao_cuoi_ky_Nhom16\BAO_CAO_CUOI_KY_KHDL.pdf` (19 trang). Bản V2, script và đầu ra phân tích nằm trong thư mục hiện tại. Dataset, split, các model và báo cáo gốc chỉ được đọc.

| Phát biểu / phần gốc | Nguồn đối chiếu và phạm vi | Trạng thái | Thay đổi trong V2 |
|---|---|---|---|
| 64.501 đầu vào → 48.664 giữ → loại thêm 57 → 48.607 | PDF gốc tr. 2, 5; manifest dataset và danh sách loại | Các mốc 48.664/57/48.607 được xác minh bằng ID và hash; 64.501 đối chiếu theo báo cáo/manifest | Giữ, phân biệt hai bước xử lý |
| 38.879 train, 9.728 test | Split và membership `20261220T151559_563401Z`; dataset sau loại | Đã kiểm tra hash, phân hoạch và nhóm không giao; 5 fold bao phủ train | Làm rõ validation là các fold trên train; test đã xem |
| Quãng đường 40.865 đủ điều kiện; 7.742 chưa đủ | `thong_ke_mo_ta.csv`, tập chính 48.607 | Đã tính mới; nhóm sau không đồng nghĩa toàn bộ là sai | Tách giá trị nguồn, quan sát, EDA ước lượng, imputation fold; vẽ theo nguồn/tuổi |
| 2.827 giá trị ước lượng EDA | `observations.csv` dataset gốc | Đếm lại dataset gốc được 2.827; trong view đã lọc cũng còn 2.827, nhưng ước lượng tạo trước chính sách giá | Giữ xuất xứ, không dùng như đo thực hay input OLS |
| Mối liên hệ tuổi −7,482%, km −0,179% | `filtered_research/.../results.json`, OLS trên 31.604 train | Fit lại đúng mẫu và hệ số; chuyển đổi khoảng tin cậy kilomet từ hệ số log1p | Giữ kết quả gốc, giải thích liên hệ có điều kiện và giới hạn HC3 |
| Dạng hàm tuổi trong H1 | `ols_sensitivity.csv`, `ols_do_doc_tuoi.csv`, train | Phân tích mới: so sánh tuyến tính/bình phương cùng mẫu; thêm hãng–dòng và bỏ tạm 4 leverage gần 1 | H1 hỗ trợ xu hướng âm trong mẫu, chưa chứng minh tuyến tính phổ quát; không chuyển PDP thành kiểm định OLS |
| HGB trung vị 156,88 triệu, HGB không km 156,06 triệu trên validation | `filtered_research/.../results.json` và `filtered_model_comparison/.../results.json` | Hash cả fit/validation khớp từng fold; cùng tham số cây, biến phân loại và cùng dữ liệu; nhánh không km loại cả km và cờ tương ứng | Đưa cả 6 cấu hình vào bảng, kèm SD và chênh lệch cặp fold; không tuyên bố trung vị tốt nhất toàn bộ |
| HGB NaN so với trung vị | `filtered_hgb_nan/.../results.json` | Hash ID và cấu hình cây khớp; pipeline số khác | Nhấn mạnh khác biệt không chỉ có một thao tác điền khuyết |
| HGB trung vị tốt hơn baseline ở MAPE test | `test_predictions.csv` đã kiểm tra hash và ghép ID 1–1, 9.728 test | MAPE 19,8064% so với 34,3067%; chênh 14,5003 điểm; test đã xem | Diễn giải thăm dò; tách chọn theo MAE validation, ngưỡng H2, và mặc định dashboard |
| Không km là cấu hình MAE validation thấp nhất trong 6 cấu hình xét | 5 fold đã lưu, cùng ID; test từ `paired_test_predictions.csv` | MAPE test 20,0849% so với baseline 34,3067%, chênh 14,2218 điểm | Nêu cả hai cấu hình; không gán hồi tố quy tắc chọn là tiền đăng ký, không chọn theo test |
| Thứ hạng tổng và phân khúc | `test_sai_so_phan_nhom.csv`, `test_baseline_fallback.csv` | Tính lại trên test đã xem: HGB trung vị thắng theo lỗi tuyệt đối ở 46,40%; đóng góp các mức giá cộng lại = 9,51 triệu | Bổ sung bảng, phân bố sai số và nhóm tuổi/hãng/nguồn; không khẳng định nhân quả |
| Ảnh dashboard | `dashboard_model_check.png`, chụp 23/12/2026 từ lần kiểm tra trước | Ảnh chụp giao diện thực tế; dataset gốc 48.664 ở bộ chọn, khối thí nghiệm ghi phạm vi 48.607 | Chú thích đúng thời điểm và hai phạm vi; không triển khai lại dashboard |

## Phản biện kết quả

- **RQ1:** Có bằng chứng về liên hệ âm có điều kiện theo OLS; hệ số nhạy với biến kiểm soát dòng xe và mẫu đủ điều kiện. Không suy ra mất giá của một chiếc xe.
- **H1:** Dấu âm được hỗ trợ trong đặc tả gốc; thêm bậc hai chỉ tăng R² trong mẫu khoảng 0,000006. Đây không phải xác nhận giả định tuyến tính cho mọi nhóm; chưa kiểm tra spline, dự báo ngoài mẫu hoặc mọi tương tác. AIC chỉ so sánh khi cùng mẫu.
- **RQ2:** Các metric và phân khúc xếp hạng khác nhau. HGB trung vị có MAE tốt hơn nhưng thua baseline trên 53,60% tin test; kích thước lỗi khác nhau khiến điều này không mâu thuẫn.
- **H2:** Cả hai chênh MAPE đều vượt 5 điểm phần trăm trên test đã xem; chưa được xác nhận độc lập. Không đồng nhất đã xem test với bằng chứng chắc chắn có rò rỉ nhãn, nhưng quy trình là hậu nghiệm và cần tập mới được khóa trước.
- **Tái lập:** Hệ số OLS, cấu trúc nhóm, hash dự đoán và bảng test được tính/đối chiếu; không huấn luyện lại 6 mô hình chỉ để nhắc lại kết quả cũ. Giá trị CV sử dụng kết quả fold đã lưu.
- **Chưa thể kết luận:** Không chứng minh quan hệ nhân quả, không biết chính xác giá giao dịch, không bảo đảm đã nhận diện mọi tin đăng lại hoặc mẫu đại diện toàn thị trường. HC3 không tự xử lý tương quan nhóm. `OTHER` gộp dòng hiếm nên thí nghiệm thêm dòng có giới hạn; R²/AIC trong mẫu không chứng minh chất lượng dự báo ngoài mẫu.

## Những tệp hoặc điều kiện còn thiếu

Không phát hiện thiếu đầu vào bắt buộc cho các phân tích đã nêu. Còn thiếu **tập kiểm tra độc lập chưa dùng khi phát triển**, nên không thể xác nhận H2 độc lập hoặc đo tổng quát hóa theo thời gian. Không có danh tính xe được xác thực hay giá giao dịch, nên không xác nhận đầy đủ trùng xe hoặc sai lệch giá rao so với giá bán. Danh sách top 30 sai số và các cờ bất thường chưa được đối chiếu thủ công từng tin với nguồn hiện tại; không gán chúng là sai.

Ảnh dashboard là ảnh thật đã lưu trong lần kiểm tra trước, không phải ảnh chụp mới trong lượt phân tích. Các mô hình và dự đoán theo từng tin **validation out-of-fold** không được lưu cho cả 6 phương án trong bộ kết quả hiện tại; bảng fold lấy metric đã lưu, không giả lập phân phối sai số từng tin validation. Có thể huấn luyện lại các fold vào thư mục mới nếu về sau cần dự đoán OOF.
