# Car Data Lab

Dashboard tiếng Việt cho đồ án Khoa học dữ liệu ô tô của Nhóm 16. Gồm Tổng quan, Khám phá dữ liệu, EDA, Chất lượng dữ liệu và Thu thập dữ liệu. Các trang phân tích dùng chung dataset và bộ lọc.

## Chạy trên máy

Từ thư mục gốc `D:\DATA`:

```powershell
& 'D:\ML\car-crawler\.venv\Scripts\python.exe' -m car_data dashboard
```

Mở `http://127.0.0.1:8501/`. Có thể thay Python bằng môi trường `.venv` riêng của dự án đã cài requirements. Sau khi clone, dùng `& '.\.venv\Scripts\python.exe' -m car_data dashboard` từ thư mục gốc. Không cần Node.js để chạy dashboard; Node chỉ dùng cho kiểm thử JavaScript và công cụ đóng gói.

Repo kèm dữ liệu nguồn tại `data/` và các snapshot JSON tại `dist/data/`. Dashboard kiểm tra manifest/hash rồi xuất lại JSON khi khởi động; dữ liệu nguồn không hợp lệ sẽ báo lỗi. Nếu chỉ sao chép giao diện cùng JSON mà không có dataset nguồn, chế độ dự phòng được CLI ghi rõ là `packaged_snapshot`; không tạo raw CSV hoặc checkpoint giả. `--export-only` hoạt động với dataset nguồn đi kèm repo.

Vào **Thu thập dữ liệu** để chọn **Cả 3 nguồn · chạy đồng thời** hoặc Bonbanh/Chợ Tốt/Oto.com.vn riêng. Cả ba đều không giới hạn URL, độ sâu hay hàng đợi, delay mặc định 0,5 giây mỗi nguồn. Chế độ đồng thời tự tiếp tục checkpoint mới nhất của từng nguồn; số tin, URL chờ và trạng thái từng nguồn được hiển thị riêng. **Dừng và lưu** yêu cầu tất cả worker lưu và dừng. Khi tiếp tục checkpoint cũ, crawler đọc lại trang danh sách từng bị giới hạn và giữ các tin chi tiết đã lưu. Chọn **Xử lý dữ liệu** sau khi crawl kết thúc để tạo dataset từ tất cả CSV thô hoặc một lần crawl. Dataset sẽ tự xuất hiện trong bộ chọn; bấm **Mở dataset để phân tích** để chuyển phiên bản.

Giữ terminal chạy trong suốt tác vụ. Mỗi lúc chỉ chạy một tác vụ trong thư mục dữ liệu; dừng crawl sẽ lưu checkpoint sau khi yêu cầu mạng hiện tại kết thúc. Crawl không tự chạy khi mở trang. Nếu tạo dataset bằng terminal khác, khởi động lại dashboard để xuất lại danh sách và JSON. `--export-only` chỉ xuất dữ liệu; `--port 8502` đổi cổng.

## Xu hướng giá theo dòng xe

Trong **Phân tích EDA → Xu hướng theo dòng xe**, chọn tối đa ba dòng xe để xem giá rao trung vị theo khoảng tuổi và quãng đường. Bộ lọc chung áp dụng cho cả hai biểu đồ; điểm chỉ hiện nếu khoảng đó có ít nhất 20 tin có kilomet quan sát đủ điều kiện. Bảng bên dưới từng biểu đồ cho biết số tin trong từng khoảng. Biểu đồ có thể phóng to, mở rộng và tải PNG.

Với dataset `used-cars-v1-cefc90b244c173b6`, phạm vi mặc định là tập train đã rà soát giá của báo cáo: 38.879 tin trước bộ lọc. Dữ liệu đủ điều kiện mặc định hiển thị Ford Ranger, Toyota Innova và Toyota Fortuner như báo cáo. Có thể chuyển sang dataset hiện tại theo bộ lọc rà soát giá; phạm vi và số tin được ghi ngay trên biểu đồ. Với dataset khác, chỉ có phạm vi dataset hiện tại. Kilomet ước lượng không được coi là giá trị quan sát.

Phạm vi train được tải riêng khi mở tab và kiểm tra hash dataset, thứ tự ID và bitmap. Khi tệp xác minh không có hoặc không khớp, giao diện báo lỗi và vẫn cho phép chọn phạm vi dataset hiện tại. Để tạo lại tệp nhỏ này từ dataset, chính sách giá và split đã lưu đúng phiên bản:

```powershell
& '.\.venv\Scripts\python.exe' -m car_data.eda_trend_cohort
```

Lệnh chỉ ghi `dashboard/dist/data/eda-train-used-cars-v1-cefc90b244c173b6.json`, không huấn luyện hay chỉnh sửa dataset. Cần đủ file đầu vào và hash khớp; lệnh dừng khi phát hiện không khớp.

## Cấu trúc

- `dist/index.html`: khung giao diện.
- `dist/styles.css`: kiểu dáng, responsive và hỗ trợ bàn phím.
- `dist/app.js`: trang, tương tác, bộ lọc, tải CSV/PNG.
- `dist/crawler-ui.js`: cấu hình crawl, gọi API, theo dõi tiến độ và cập nhật dataset.
- `dist/data-utils.js`: tính toán, lọc, sắp xếp và xuất CSV.
- `dist/charts.js`: biểu đồ SVG dựng từ dữ liệu.
- `dist/data/`: snapshot JSON được `car_data.dashboard` sinh ra.
- `tests/`: kiểm thử logic và kiểm thử trình duyệt cục bộ.
- `qa/`: ảnh kiểm tra và dữ liệu tạm; không đưa vào mã nguồn Sites.

Dataset đã đóng phiên bản được giữ nguyên; xử lý dữ liệu tạo phiên bản theo hash đầu vào và chính sách. Crawl cần server Python cục bộ; bản tĩnh chỉ xem dữ liệu và sẽ vô hiệu hóa các nút chạy. API chỉ nhận ba nguồn đã cấu hình hoặc `all`, delay 0,5–60 giây, có token và kiểm tra cùng origin. `max_pages: null` chạy không giới hạn; CLI/API vẫn hỗ trợ hạn mức số nguyên dương để kiểm tra ngắn. Crawler tuân thủ robots.txt và dừng nguồn bị chặn. `car_data/dashboard_jobs.py` quản lý tác vụ nền dùng chung khóa ghi với crawler CLI; tác vụ `all` có ba worker, mỗi worker giữ kết nối SQLite và nhật ký riêng. URL và ID tin được loại trùng trước khi tải; phân trang lặp cùng tập ID sẽ dừng nhánh đó. Oto còn đọc các danh sách hãng/dòng xe công khai để tìm thêm tin.

Chợ Tốt bổ sung mười danh sách theo nhóm giá công khai để mở rộng phần dữ liệu nằm ngoài giới hạn của danh sách tổng. Oto đọc cả hãng/dòng xe trong mục mở rộng. Các nhánh đều dùng chung cơ chế loại trùng ID tin trước khi tải chi tiết.

Giá là giá rao bán; một ID tin chưa được xác nhận là một xe duy nhất. Số liệu loại và luồng chuẩn bị là phạm vi toàn dataset, được ghi rõ tách khỏi phần tin đang lọc.

## Kiểm thử

```powershell
node --test dashboard/tests/data-utils.test.mjs
node --test dashboard/tests/data-loader.test.mjs
node dashboard/tests/loading-qa.mjs
node dashboard/tests/crawler-qa.mjs
node dashboard/tests/empty-dataset-qa.mjs
```

Chạy lệnh trên từ thư mục gốc dự án. Kiểm thử crawler trên trình duyệt dùng Chrome và backend giả lập tại localhost, không crawl website thật. Kiểm thử Python được hướng dẫn trong README ở gốc.

Nếu trang mở lâu, kiểm tra terminal vẫn đang chạy và truy cập đúng địa chỉ/cổng được in ra. Giao diện giới hạn mỗi lần đọc danh sách hoặc JSON dataset ở 10 giây, kể cả khi tải dở phần nội dung, rồi hiện lỗi và nút **Thử lại**. Đổi dataset sẽ hủy lượt tải trước. Nếu mã giao diện không tải được, trang cũng báo lỗi thay vì giữ vòng xoay; có thể mở địa chỉ bằng Chrome/Edge nếu trình duyệt nhúng trong VS Code gặp lỗi. Không cần crawl hoặc xử lý lại chỉ để mở giao diện.

Khi xử lý dữ liệu, thông tin rõ ràng trong mô tả có thể bổ sung trường còn thiếu; chi tiết tin ghi rõ các trường đã bổ sung. Mâu thuẫn và nhiều giá trị được hiển thị trong danh sách cần rà soát. Xem `data/datasets/<dataset_id>/description_audit.csv` để đối chiếu giá trị nguồn, giá trị mô tả và đoạn trích. Dữ liệu cũ đã xuất vẫn giữ nguyên cho đến khi tạo phiên bản mới.

## Trạng thái triển khai

Repo GitHub lưu mã nguồn, dữ liệu dự án và snapshot cho giao diện. Dashboard và crawler chạy cục bộ; chưa xuất bản website lên Sites. Cấu hình hosting cục bộ và dữ liệu thử nghiệm được loại khỏi Git.
