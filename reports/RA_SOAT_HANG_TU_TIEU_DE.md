# Rà soát bổ sung hãng từ tiêu đề

Dataset: `used-cars-v1-cefc90b244c173b6`, `observations.csv` SHA-256 `8485e7f57efce5b7163676631ad3347f2fc27cc8f69c1f578a38d1b170a65044`.

Đã rà soát 31 quan sát có nhãn gốc “Hãng khác”. Có 19 tiêu đề nêu rõ tên hãng, được bổ sung vào **bản hiển thị dashboard**; 12 quan sát giữ nhãn “Hãng khác”. Đây là thông tin từ người đăng tin, không phải xác minh giấy tờ hay xác nhận độc lập tình trạng xe. Các quan sát có thể vẫn là tin trùng hoặc không phù hợp mục tiêu phân tích.

| Tên theo tiêu đề | Số tin |
|---|---:|
| SRM | 6 |
| Dongben | 2 |
| Thaco | 2 |
| Kenbo | 2 |
| Vinaxuki, Maxus, Teraco, Beijing, Bestune, Ford, Omoda | Mỗi hãng 1 |

Mỗi quyết định, tiêu đề, URL, tên gốc và lý do giữ lại được ghi trong `RA_SOAT_HANG_TU_TIEU_DE.csv`. Không gán Toyota cho xe có “kiểu dáng Toyota”, hoặc Isuzu cho xe chỉ ghi “máy Isuzu”: tên động cơ hay kiểu dáng không đủ xác định thương hiệu. Sự khác biệt về động cơ hoặc kiểu dáng cũng không đủ kết luận xe dựng từ phế liệu; các trường hợp này cần đối chiếu tin, nhãn hiệu, số khung và giấy tờ khi có thể.

Trường hợp “Bestune Xiaomi” chưa được bổ sung vì tiêu đề có thể nhầm tên; nhà phân phối dùng tên [Bestune Xiaoma](https://bestune.vn/wp-content/uploads/2025/12/TSKT-Xiaoma.pdf). SRM và Dongben được giữ theo tên trong từng tiêu đề, không tự gộp; [SRM mô tả X30 là phiên bản nâng cấp của Dongben X30](https://www.srm.com.vn/dong-xe-tai-van-srm-x30-da-dung-co-uu-diem-khac-biet/). Hai nguồn này hỗ trợ hiểu tên dòng xe, không xác thực từng tin.

Dashboard chuẩn hóa các biến thể MINI, Rolls-Royce, Lynk & Co, BAIC và Unicode “Hãng khác”. CSV xuất từ dashboard có `brand_original` và `brand_review_method`, chi tiết tin hiển thị hai trường này khi có thay đổi. Quyết định theo tiêu đề chỉ áp dụng đúng dataset, hash, ID quan sát và tiêu đề đã rà soát; không tự suy diễn cho tin mới.

Dataset gốc, đầu ra EDA/báo cáo đã lưu và mô hình đã huấn luyện không thay đổi. Do đó, số liệu theo hãng trong bản hiển thị mới có thể khác kết quả đã lưu. Thống kê chất lượng và kết quả huấn luyện hiện tại vẫn theo dataset gốc; muốn dùng hãng đã bổ sung cho phân tích hoặc huấn luyện chính thức cần tạo phiên bản dữ liệu, đánh giá và chạy lại riêng.

Tái tạo danh sách và quyết định từ đúng file đầu vào:

```powershell
& 'D:\DATA\.venv\Scripts\python.exe' -m car_data.brand_title_review --datasets D:\DATA\data\datasets
```
