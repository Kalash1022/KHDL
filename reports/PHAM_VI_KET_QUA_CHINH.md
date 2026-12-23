# Phạm vi kết quả chính: 48.607 tin

Quyết định của nhóm ngày 22/12/2026: sử dụng **48.607 tin sau rà soát giá** làm phạm vi chính để trình bày EDA, RQ1 và RQ2. Đây là phạm vi phân tích, không có nghĩa toàn bộ tin đã được xác minh là đúng hoặc là 48.607 chiếc xe riêng biệt.

## Xác định dữ liệu

- Dataset gốc: `used-cars-v1-cefc90b244c173b6`, **48.664 tin** trong `observations.csv`; SHA-256 `8485e7f57efce5b7163676631ad3347f2fc27cc8f69c1f578a38d1b170a65044`.
- Tập dẫn xuất: `data/analysis/used-cars-v1-cefc90b244c173b6/price_policy_versions/price-policy-v1-29aa9dcabe7fe87e/observations.csv`, **48.607 tin**; SHA-256 `5cf03423f45e833544ef163a036fa210cbbd24d77a2e78c81af8cfa189e01ae0`.
- Danh sách **57 quan sát tạm loại**: `exclusions.csv` trong cùng thư mục; SHA-256 `e31f8c4432391309958193ed5428643f533c1d04378f3b1f2cebb51bf0a114b6`. Các quyết định chỉ áp dụng cho đúng những quan sát đã duyệt.
- Tập dẫn xuất là CSV phân tích có manifest riêng, **không phải dataset mới do `prepare-data` tạo**. Dataset gốc và kết quả cũ được giữ lại.

## Dùng kết quả nào khi trình bày

| Kết quả | Phạm vi | Cách sử dụng |
|---|---|---|
| `BAO_CAO_RQ1_RQ2_TAP_RA_SOAT_GIA.md` | 48.607 tin | Nguồn chính hiện có cho EDA, OLS RQ1 và so sánh hai cấu hình HistGradientBoosting. |
| `BAO_CAO_SO_SANH_MO_HINH_48607.md` | 48.607 tin | So sánh baseline, Ridge, HistGradientBoosting và XGBoost trên cùng tập train, fold và test đã xem. |
| `HUONG_DAN_MO_HINH_TRUNG_VI_KILOMET.md` | Train/test thuộc tập 48.607 tin | Nguồn mô tả mô hình HGB dùng trung vị kilomet train + cờ thiếu. |
| `BAO_CAO_RQ1.md`, `BAO_CAO_RQ2.md`, `BAO_CAO_PHAN_TICH_MO_HINH.md` | Dataset gốc 48.664 tin | Kết quả lịch sử/tham khảo, không trình bày như kết quả đã lọc. |
| `BAO_CAO_THU_NGHIEM_KM_RQ2.md`, `BAO_CAO_TONG_HOP_THU_NGHIEM_KILOMET.md` | Thử nghiệm chính trên 48.664 tin; có mục độ nhạy giá riêng | Tham khảo về xử lý kilomet; xem rõ phạm vi từng bảng. |
| `BAO_CAO_SO_SANH_TACH_TRUNG.md` | Dataset gốc 48.664 tin, các phép chia ghi trong báo cáo | Tham khảo về tin nghi trùng và kiểm tra độ nhạy. |

Trên dashboard, chọn dataset gốc `used-cars-v1-cefc90b244c173b6` rồi bật **Tạm loại các tin giá đã rà soát** ở phần bộ lọc để xem EDA với 48.607 tin trước các bộ lọc khác. Nhãn phía trên bộ lọc cho biết phạm vi hiện tại là dataset gốc hay tập đã rà soát. Tại **Mô hình và kết quả**, dùng khối **RQ1 và RQ2 · Tập đã rà soát giá** và **RQ2 · So sánh bốn phương pháp**. Các kết quả gốc nằm riêng trong mục **Kết quả lịch sử · dataset gốc**. Khi xem EDA theo hãng, lưu ý dashboard có bản hiển thị hãng chuẩn hóa/bổ sung từ tiêu đề; dataset và các báo cáo đã lưu không tự thay đổi theo phần hiển thị đó.

## Những giới hạn phải ghi kèm

- Dataset gốc là giá **rao bán**, không phải giá giao dịch. Các tin chưa được xác minh hết; còn tin nghi giá và nghi trùng trong tập giữ lại.
- Kết quả OLS thể hiện liên hệ có điều kiện trong mẫu, không chứng minh quan hệ nhân quả hoặc mức khấu hao thực của một xe.
- Sau lọc giá, phép chia đã dùng có 38.879 train và 9.728 test. Tập test và thông tin nhóm nghi trùng đã từng được xem; kết quả test là **thăm dò**, không phải đánh giá trên tập độc lập mới.
- Đã so sánh baseline, Ridge, XGBoost và HGB trên tập 48.607 tin trong `BAO_CAO_SO_SANH_MO_HINH_48607.md`; không dùng các chỉ số cũ của tập 48.664 tin làm chỉ số tập này.
- Trên test 48.607 tin đã xem, chênh lệch MAPE giữa baseline và HGB đạt ngưỡng H2 đề xuất, nhưng đây là phân tích thăm dò; chưa xác nhận H2 trên một tập test độc lập mới. Kết quả H2 của phép thử 48.664 tin gốc vẫn là kết quả riêng.
- Kilomet ước lượng theo nhóm dùng cho EDA được tính trên dataset gốc trước lọc giá, không phải kilomet quan sát và không dùng để fit mô hình. Trung vị trong mô hình dự đoán được học riêng từ train/fold.
