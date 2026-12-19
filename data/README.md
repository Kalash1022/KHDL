# Dữ liệu Car Data Lab

Repo riêng tư lưu dữ liệu dùng cho đồ án, gồm dữ liệu crawl thô, dữ liệu chuẩn hóa, các phiên bản dataset và báo cáo EDA. Các quan sát có thể trùng giữa nhiều lần crawl và nhiều phiên bản; không cộng số dòng của các dataset để coi là số xe duy nhất.

## Thư mục

| Thư mục | Nội dung |
| --- | --- |
| `raw/` | CSV chứa `raw_json`, HTML/JSON phản hồi và metadata tại thời điểm crawl. |
| `processed/` | CSV được chuẩn hóa từ từng lần crawl. |
| `datasets/<dataset_id>/` | `observations.csv`, `excluded.csv`, manifest, báo cáo chất lượng và đầu vào đã đóng băng trong `inputs/`. |
| `analysis/<dataset_id>/` | Các bảng thống kê, JSON và biểu đồ EDA đã xuất. |

Checkpoint SQLite, tệp khóa và log chạy chương trình được loại khỏi Git. Sau khi clone, có thể phân tích dữ liệu lịch sử ngay; các lần crawl mới sẽ tạo checkpoint trên máy đang chạy. CSV cũ không có checkpoint vẫn dùng được cho `prepare-data`.

## Các phiên bản đi kèm

| Dataset ID | Quan sát đầu vào | Tin được giữ | Quan sát bị loại |
| --- | ---: | ---: | ---: |
| `used-cars-v1-4019fae3059409d7` | 64.502 | 48.664 | 15.838 |
| `used-cars-v1-7162f99c40f68a4c` | 65.893 | 48.690 | 17.203 |
| `used-cars-v1-d803ce41bc150544` | 1.023 | 719 | 304 |
| `used-cars-v1-48cd25409c633d8a` | 1.112 | 790 | 322 |
| `used-cars-v1-fa6cc76e87f47f19` | 1.687 | 790 | 897 |
| `used-cars-v1-72398468a6e90f63` | 90 | 0 | 90 |
| `used-cars-v1-541bc9b8289f7894` | 90 | 75 | 15 |
| `used-cars-v1-671a57231cb3703e` | 24 | 13 | 11 |
| `used-cars-v1-913f246bef94e58f` | 1.801 | 1.119 | 682 |

Phiên bản `72398468a6e90f63` được giữ làm lịch sử của lỗi đọc số chỗ Chợ Tốt; cùng lần crawl đã được xử lý lại thành `541bc9b8289f7894`. Dataset rỗng có thể xem các quan sát và lý do bị loại trên trang Chất lượng dữ liệu.

Sau khi tạo và xác minh dataset `7162f99c40f68a4c`, các CSV raw riêng lẻ đã được gộp thành `raw/all_sources.csv`: 64.501 bản ghi duy nhất theo `(source, listing_id)`, loại 1.392 dòng trùng. File gộp được lưu bằng Git LFS; chạy `git lfs install` trước khi clone và `git lfs pull` từ thư mục repo để tải đủ nội dung. Các CSV raw đầu vào vẫn được đóng băng trong `datasets/used-cars-v1-7162f99c40f68a4c/inputs/raw/`; HTML/JSON phản hồi cũng được giữ để đối chiếu. Báo cáo gộp nằm ở `processed/raw_consolidation.json`.

## Dùng sau khi clone

Dataset `4019fae3059409d7` áp dụng rà soát giá và bổ sung lần kiểm tra nguồn ngày 10/12/2026 cho tin Mazda 626 mã `7113886`: giá hiện tại là 52 triệu VND. Tin Mazda 626 đời 2003 mã `7115124` là một tin khác, giá 57 triệu VND. Bảng đối chiếu lần kiểm tra nguồn nằm ở `processed/price_source_updates.csv`; các trường hợp sửa từ mô tả, mâu thuẫn và giá cần xác minh nằm trong `price_audit.csv` của dataset. Raw sau gộp tiếp tục giữ 64.501 khóa `(source, listing_id)` duy nhất; bộ đầu vào đóng băng có thêm một quan sát kiểm tra lại của cùng tin Mazda nên gồm 64.502 dòng.

Từ thư mục gốc, sau khi cài `requirements.txt`:

```powershell
& '.\.venv\Scripts\python.exe' -m car_data dashboard
& '.\.venv\Scripts\python.exe' -m car_data eda --dataset-id used-cars-v1-913f246bef94e58f
```

Để tạo một phiên bản từ các CSV thô đang có:

```powershell
& '.\.venv\Scripts\python.exe' -m car_data prepare-data
```

Giữ nguyên các tệp của dataset đã đóng phiên bản. Manifest chứa SHA-256 của CSV và đầu vào lưu trữ; `.gitattributes` tắt chuyển đổi xuống dòng trong `data/` để giữ đúng byte sau khi clone trên các hệ điều hành.

Giá là giá rao bán. Dữ liệu phản ánh mẫu thu thập tại thời điểm quan sát, không phải toàn bộ thị trường; một ID tin chưa được xác nhận tương ứng với một xe duy nhất. HTML/JSON thô có thể chứa thông tin liên hệ công khai trên website nguồn.
