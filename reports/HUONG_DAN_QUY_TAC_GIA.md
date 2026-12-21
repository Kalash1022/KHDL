# Xem trước và áp dụng chính sách giá

Chính sách phục vụ phân tích giá **rao bán toàn bộ xe**. Bản quy tắc hiện dùng 57 quyết định đã đối chiếu thủ công, gắn với đúng từng `observation_id`, nguồn, mã tin, URL, giá và mã băm dataset. Quyết định đó không tự áp dụng cho tin được crawl lại ở thời điểm khác. Tin có giá thiếu, không hữu hạn hoặc không dương cũng được đề xuất loại. Giá và bằng chứng cũ không bị sửa.

Các từ khóa thuê, trả góp, giá thấp hoặc cờ mâu thuẫn cũ **chỉ tạo hàng chờ rà soát**, không tự loại. Một tin chỉ nhắc trả góp không mặc định có giá sai. Tin không có cờ cũng chưa được xác nhận là sạch. Các trường hợp mâu thuẫn giá được tạm loại, không tự chọn giá thay thế. Muốn áp dụng cho dataset khác cần rà soát và cung cấp scan cùng kết quả duyệt có mã băm khớp; lệnh sẽ báo lỗi nếu thiếu hoặc không khớp.

## Xem trước

Trong PowerShell, tại `D:\DATA`:

```powershell
& '.\.venv\Scripts\python.exe' -m car_data price-policy-preview --dataset-id used-cars-v1-cefc90b244c173b6
```

Lệnh ghi `data/analysis/<dataset_id>/price_policy_preview/decisions.csv` và `summary.json`, không sửa dữ liệu. Mỗi dòng có quyết định, lý do, giá, đường dẫn tin, dấu hiệu, nguồn bằng chứng và đoạn bằng chứng nếu có. `proposed_exclude` là đề xuất tạm loại, `needs_review` là chưa đủ bằng chứng quyết định, còn `retain_unverified` không có nghĩa là đã xác minh sạch.

## Tạo tập dẫn xuất, chỉ khi chủ động yêu cầu

```powershell
& '.\.venv\Scripts\python.exe' -m car_data price-policy-apply --dataset-id used-cars-v1-cefc90b244c173b6
```

Lệnh chạy lại phần xem trước, kiểm tra mã băm, sau đó ghi một thư mục phiên bản dưới `data/analysis/<dataset_id>/price_policy_versions/`, gồm:

- `observations.csv`: các hàng được giữ nguyên từ dataset đầu vào; không chọn lại dữ liệu gốc và không thay bằng phiên bản cũ của cùng tin.
- `exclusions.csv`: các quan sát được tạm loại cùng giá, lý do và bằng chứng.
- `manifest.json`: mã băm đầu vào, tập bằng chứng, mã quy tắc, đầu ra và số lượng.

Lệnh không ghi đè phiên bản dẫn xuất đã tồn tại; nếu chạy lại cùng đầu vào và quy tắc, lệnh báo phiên bản đã có. Đây là **tập CSV dẫn xuất riêng**, không phải dataset do `prepare-data` tạo. Dataset gốc, dữ liệu thô, phép chia tập, mô hình và dashboard không tự thay đổi. Không được coi số tin còn lại là đã sạch hoàn toàn; các tin trong hàng chờ vẫn được giữ lại.
