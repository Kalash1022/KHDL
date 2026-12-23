# Car Data Lab — Đồ án Khoa học dữ liệu

Đồ án môn **Khoa học dữ liệu** của Nhóm 16, HUST: thu thập tin rao ô tô, chuẩn hóa, kiểm tra chất lượng, khám phá dữ liệu và thử nghiệm mô hình dự đoán giá rao bằng dashboard tiếng Việt. Giá dự đoán chỉ dùng tham khảo và không phải giá giao dịch.

## Chạy sau khi clone

```powershell
git lfs install
git clone https://github.com/Kalash1022/KHDL.git
cd KHDL
git lfs pull
python -m venv .venv
& '.\.venv\Scripts\python.exe' -m pip install -r requirements.txt
& '.\.venv\Scripts\python.exe' -m pip install -r requirements-models.txt
& '.\.venv\Scripts\python.exe' -m car_data dashboard
```

Mở **http://127.0.0.1:8501/**. Repo kèm dữ liệu thô, dữ liệu đã xử lý, các dataset có phiên bản và kết quả EDA trong `data/`; có thể xem giao diện và chạy notebook ngay sau khi clone. Dashboard kiểm tra manifest và hash CSV rồi xuất dữ liệu cho giao diện (`mode: verified_source_datasets`). Vào **Thu thập dữ liệu** để crawl và xử lý dữ liệu mới trên máy.

`requirements-models.txt` cố định các thư viện của môi trường Python 3.11 đã dùng để lưu các mô hình trên tập 48.607 tin; mô hình joblib có thể không tương thích với phiên bản scikit-learn khác. Chỉ nạp mô hình từ nguồn tin cậy. Xem hướng dẫn và phạm vi test tại [báo cáo HGB NaN](reports/BAO_CAO_HGB_NAN_TAP_RA_SOAT_GIA.md).

Dữ liệu được mô tả tại [data/README.md](data/README.md). Cần cài Git LFS để tải `data/raw/all_sources.csv`; chạy `git lfs pull` nếu bản clone chỉ chứa tệp con trỏ LFS. Checkpoint SQLite đang chạy, tệp khóa và log được giữ cục bộ; bản clone có dữ liệu lịch sử để phân tích nhưng cần tạo checkpoint mới cho lần crawl mới. Repo riêng tư cần tài khoản GitHub được cấp quyền để clone. Nếu dùng riêng bản giao diện tĩnh mà không có dataset nguồn, dashboard vẫn hỗ trợ snapshot JSON đóng gói (`mode: packaged_snapshot`).

Các ví dụ dưới đây dùng thư mục làm việc hiện tại `D:\DATA`; nếu clone ở nơi khác, chạy từ thư mục gốc của bản clone.

## 1. Cài đặt

Mở PowerShell:

```powershell
cd D:\DATA
python -m venv .venv
& '.\.venv\Scripts\python.exe' -m pip install -r requirements.txt
```

Yêu cầu Python 3.11 trở lên. Requests/Beautiful Soup phục vụ crawler; NumPy/Matplotlib phục vụ tiền xử lý và EDA. Để chạy notebook trong VS Code, chọn kernel của `.venv`; cài thêm `ipykernel` nếu VS Code yêu cầu.

## 2. Xem dữ liệu hiện có

```text
data/raw/                 # CSV raw cùng các HTML/JSON và metadata nguồn
data/processed/           # CSV chuẩn hóa của crawler
data/datasets/used-cars-v1-d803ce41bc150544/
  observations.csv        # 719 mẫu xe cũ 4–9 chỗ
  excluded.csv            # 304 quan sát bị loại và các lý do
  manifest.json           # Phiên bản, chính sách và hash
  quality.json / quality.md
  inputs/                 # Nguồn đóng băng để tái lập/kiểm tra hash
```

Tổng 1.023 quan sát raw, 719 mẫu hợp lệ sau lọc/loại trùng; 29 hãng, 158 dòng xe, 25 khu vực. Đây là bản sao dataset lịch sử của dự án gốc; ID/hash được giữ nguyên. Giá là giá rao bán, không phải giá giao dịch. Nhãn/số liệu nguồn được giữ để truy vết; không sửa trực tiếp CSV đã đóng phiên bản.

## 3. Chạy crawler mới

```powershell
cd D:\DATA
& '.\.venv\Scripts\python.exe' -m car_crawler crawl --source all --parallel --resume-latest --delay 0.5
& '.\.venv\Scripts\python.exe' -m car_crawler runs
```

Có ba nguồn `bonbanh`, `chotot`, `oto` (Oto.com.vn), cùng spider JSON-LD mẫu. **Cả ba nguồn mặc định không giới hạn số URL, độ sâu phân trang hay hàng đợi**. `--source all --parallel` chạy đồng thời ba nguồn; mỗi worker có downloader, rate limiter, kết nối SQLite và nhật ký riêng. `--resume-latest` tiếp tục checkpoint mới nhất của từng nguồn, giữ các tin đã lưu; nếu chưa có checkpoint sẽ tạo mới. Bỏ `--parallel` để chạy lần lượt; chọn `--source bonbanh`, `--source chotot` hoặc `--source oto` để chạy riêng.

Độ trễ mặc định **0,5 giây mỗi nguồn**, có thể tăng bằng `--delay`. Crawler vẫn tuân thủ robots.txt, bao gồm thời gian chờ dài hơn nếu website yêu cầu; retry có thời gian chờ và dừng nguồn bị chặn. `Ctrl+C` yêu cầu cả ba worker dừng, lưu checkpoint và xuất CSV. Tiến độ ba nguồn được ghi tại `data/checkpoints/parallel-progress.json`.

SQLite lưu kết quả sau từng URL; CSV được tổng hợp sau mỗi 250 URL và khi dừng hoặc kết thúc. Với dữ liệu lớn, chu kỳ này giảm thời gian ghi lại toàn bộ CSV. Tiến độ trên giao diện lấy từ SQLite nên CSV đang crawl có thể chưa chứa những tin vừa tải; CSV cuối phiên được xuất đầy đủ.

URL được chuẩn hóa và loại trùng trước khi tải; các URL khác nhau cùng ID tin chỉ được xếp hàng một lần trong checkpoint đó. Khi tiếp tục checkpoint, tin đã tải không được tải lại. Nếu hai trang trong cùng nhánh trả về đúng cùng tập ID, crawler ngừng mở rộng nhánh phân trang đó và ghi `REPEATED LISTING` vào nhật ký. Cùng một xe đăng bằng ID khác hoặc trên hai website vẫn là hai tin; chưa có định danh xe để gộp chắc chắn các trường hợp này.

Nguồn `oto` bắt đầu từ `https://oto.com.vn/mua-ban-xe`, đọc trang chi tiết và phân trang `/p2`, `/p3`, … đến trang cuối hoặc khi nhánh lặp nội dung. Crawler cũng đọc danh sách hãng/dòng xe được website công bố để mở rộng độ phủ khi danh sách tổng lặp ở các trang sâu. Phạm vi là các tin tìm được từ danh sách công khai; tin đã gỡ, URL lỗi hoặc bị robots/website chặn có thể không thu thập được. Giá lấy từ giá rao hiển thị; giá “Liên hệ” hoặc che số không được thay bằng giá ẩn của biểu mẫu vay. Số chỗ lấy từ trường rõ ràng `numberOfSeat` hoặc nhãn số chỗ; thiếu thì để trống. CSV thô/chuẩn hóa được lưu ở `data/raw/oto_<run_id>.csv` và `data/processed/oto_<run_id>.csv`. Dùng **Xử lý dữ liệu** trên giao diện hoặc `prepare-data --run-id RUN_ID` để tạo dataset; xe mới, thiếu số chỗ hoặc giá không hợp lệ vẫn lưu trong raw và được ghi lý do loại khi tạo dataset.

Chợ Tốt đọc thêm mười nhóm giá được công bố trên danh sách gốc vì số tin ở tiêu đề có thể lớn hơn mức 10.000 trong dữ liệu danh sách tổng. Các nhóm giá được phân trang độc lập; ID tin đã có được bỏ qua trước khi tải chi tiết. Oto đọc cả các hãng trong mục mở rộng và dòng xe của chúng, không chỉ các hãng phổ biến.

Nếu chỉ muốn chạy thử một phần, thêm `--max-pages 30`. Tham số này đếm URL danh sách, chi tiết và URL lỗi, không phải số xe hay số trang phân trang; trong chế độ đồng thời, hạn mức áp dụng riêng cho mỗi nguồn. Bỏ tham số để crawl không giới hạn.

Bản này khởi tạo SQLite/checkpoint mới khi chạy; không sao chép hàng đợi của dự án gốc. Muốn resume, dùng ID do **bản D:\DATA** tạo:

```powershell
& '.\.venv\Scripts\python.exe' -m car_crawler crawl --resume SNAPSHOT_ID --delay 0.5
```

Với checkpoint cũ của cả ba nguồn, lệnh tiếp tục tự bỏ các giới hạn URL/độ sâu và đọc lại trang danh sách từng bị giới hạn để tìm các liên kết còn thiếu. Oto đọc lại danh sách gốc để tìm các nhánh hãng/dòng xe. Các tin chi tiết đã lưu được giữ nguyên. Có thể thêm `--retry-failed` ở chế độ một nguồn để thử lại URL lỗi; không dùng cách này để vượt chặn truy cập.

## 4. Chuẩn hóa và kiểm tra chất lượng

```powershell
& '.\.venv\Scripts\python.exe' -m car_data prepare-data
```

Lệnh dùng raw snapshot hiện có, chỉ giữ xe `used` 4–9 chỗ và xuất dataset có phiên bản mới ở `data/datasets/`. Package đã tách nên hash phần xử lý thay đổi; dataset mới có thể có ID khác dù số dòng giống bản 719 mẫu đã sao chép. Không ghi đè dataset cũ.

Sau khi xử lý **toàn bộ** raw, có thể gộp thành một CSV và xóa các CSV raw riêng lẻ:

```powershell
& '.\.venv\Scripts\python.exe' -m car_data compact-raw --dataset-id DATASET_ID
```

Lệnh kiểm tra manifest, các CSV dataset, báo cáo chất lượng đã hoàn tất và bản lưu các CSV raw trước, tạo `data/raw/all_sources.csv`, xác minh nội dung và không trùng khóa `(source, listing_id)`, rồi mới xóa các CSV raw cũ. Mỗi tin giữ quan sát mới nhất đủ điều kiện đã dùng trong dataset; tin không đủ điều kiện giữ quan sát raw mới nhất. File gộp giữ mã đợt crawl, nguồn gốc dòng và thời điểm xuất hiện đầu tiên để vẫn xử lý lại hoặc chọn `--run-id`. Các bản đầu vào trong dataset, HTML/JSON phản hồi và checkpoint được giữ; bước dọn CSV chỉ kiểm tra lại các bản lưu CSV. Báo cáo nằm ở `data/processed/raw_consolidation.json`. Không dùng dataset tạo với `--run-id` để gộp toàn bộ raw. Sau các đợt crawl tiếp theo, chạy lại `prepare-data` rồi `compact-raw` nếu muốn tiếp tục giữ một CSV raw.

Dùng ID vừa được in:

```powershell
& '.\.venv\Scripts\python.exe' -m car_data quality --dataset-id DATASET_ID
```

Hoặc xem lại dataset mẫu có sẵn:

```powershell
& '.\.venv\Scripts\python.exe' -m car_data quality --dataset-id used-cars-v1-d803ce41bc150544
```

Quy tắc chính: giá VND, kilomet km, tuổi xe tại thời điểm quan sát UTC+7; thiếu kilomet khác kilomet 0; dung tích xe điện không áp dụng. Một quan sát có thể có nhiều lý do loại. Cờ kilomet thấp chỉ để rà soát, không tự nhân với 1.000. Nhóm tin dựa trên nguồn/ID, chưa xác nhận mọi trường hợp cùng xe đăng lại.

Crawler lưu mô tả của Bonbanh, Chợ Tốt và Oto.com.vn trong `raw_json.description`. Bước chuẩn hóa dùng mô tả để bổ sung **kilomet, số chỗ, dung tích, nhiên liệu, hộp số và năm sản xuất** còn thiếu, khi có phát biểu rõ nghĩa. Hỗ trợ ví dụ `đã đi 60.000 km`, `odo 11 vạn`, `odo 3v8` (= 38.000 km); số trần như `odo 38`, quãng đường bảo hành/bảo dưỡng, khoảng giá trị và phát biểu không rõ nghĩa được bỏ qua. Kilomet 0 của xe cũ có thể được bổ sung từ mô tả rõ ràng; số dương đã có được giữ khi mâu thuẫn và gắn cờ. Không suy ra số chỗ từ số cửa, không tự điền giá bán hay tên xe từ nội dung quảng cáo.

`prepare-data` cũng đọc mô tả từ HTML/JSON đã lưu nếu raw cũ chưa có mô tả. Chỉ dùng bản lưu cùng URL và thời điểm quan sát; các tệp này được đóng băng và ghi hash trong manifest. Dataset mới có `description_audit.csv`: ID quan sát, trường dữ liệu, giá trị trước/sau, đoạn mô tả và nguồn đối chiếu. Dashboard hiển thị ghi chú **Bổ sung từ mô tả**, **Mâu thuẫn với mô tả** hoặc **Mô tả có nhiều giá trị** trong chi tiết tin. Bổ sung thành công không được tính là một lỗi cần rà soát. Dataset cũ giữ nguyên; chạy lại `prepare-data` hoặc **Xử lý dữ liệu** để áp dụng vào phiên bản mới.

Rà soát giá được thực hiện trong `car_crawler/pipelines/price.py` qua hàm `assess_price()`, áp dụng cho cả crawler mới và `prepare-data`. Giá dưới 10 triệu hoặc trên 100 tỷ VND cần xác minh; đây là ngưỡng kiểm tra của đồ án, không phải giới hạn thị trường. Chỉ sửa tự động khi một mô tả ghi rõ duy nhất một giá bán tổng phù hợp. Giá cọc, trả góp, tiền thuê theo tháng và chi phí phụ kiện không được coi là giá bán xe. Giá chưa xác minh được giữ trong raw và `excluded.csv` với lý do `price_needs_review`; xe hỏng/bán xác giá thấp rõ ràng được giữ và gắn cờ. Giá trong ngưỡng mâu thuẫn với mô tả được giữ nguyên và gắn cờ để đối chiếu.

Dataset mới có `price_audit.csv`: giá trước/sau, giá ghi nguyên bản, đoạn bằng chứng, lý do và nguồn quan sát. Tệp này được ghi hash trong manifest; dashboard hiển thị nhãn tiếng Việt cho các cờ giá và ghi chú khi giá được sửa từ mô tả. Khi website đã sửa giá, lưu một quan sát crawl mới cho đúng ID tin và xử lý lại; các dataset và bằng chứng cũ được giữ để truy vết.

## 5. Thống kê và biểu đồ

```powershell
& '.\.venv\Scripts\python.exe' -m car_data eda --dataset-id used-cars-v1-d803ce41bc150544
```

Kết quả ở `data/analysis/<dataset_id>/`: CSV thống kê số, dữ liệu thiếu, độ phủ theo nhóm, biểu đồ phân bố giá và tuổi xe so với giá. EDA không điền thiếu hoặc huấn luyện mô hình; tương quan không chứng minh quan hệ nhân quả.

Mở **`notebooks/01_Car_Data_Exploration.ipynb`** để xem dữ liệu, thống kê và biểu đồ theo từng bước. Notebook đọc bản dữ liệu tại D:\DATA; không tự crawl khi Run all.

## 6. Mã tiền xử lý

`car_data/preprocessing.py` có lớp `Preprocessor`: điền median, cờ thiếu, chuẩn hóa và one-hot (MISSING/OTHER/UNKNOWN). Đây là phần tách từ bản gốc; dùng NumPy, không chứa thuật toán dự đoán giá.

Nếu sau này dùng cho một bài toán học máy, phải chia tập rồi mới `fit` tiền xử lý trên Train; chỉ `transform` Validation/Test. Không coi dataset mẫu đã dùng trong dự án gốc là Test chưa xem cho dự án đó.

## 7. Giao diện trực quan Car Data Lab

Dashboard có sáu trang: **Tổng quan**, **Khám phá dữ liệu**, **Phân tích EDA**, **Chất lượng dữ liệu**, **Mô hình và kết quả** và **Thu thập dữ liệu**. Giao diện dùng dữ liệu thật từ các thư mục `data/datasets/`, không cần cài thêm thư viện frontend.

Trong **Mô hình và kết quả**, chọn dataset có báo cáo để xem RQ1 mở rộng, các khoảng tin cậy và kiểm tra độ nhạy với tin nghi trùng. Phần so sánh trên cùng tập test gốc và phần chia tập lại được trình bày riêng; chức năng ước lượng vẫn dùng mô hình gốc. Báo cáo bổ sung chỉ được hiển thị nếu thông tin dataset, tập chia và các tệp liên quan khớp với kết quả gốc. Biểu đồ của mô hình có nút phóng to, thu nhỏ và mở rộng.

Phần RQ2 bổ sung phân tích sai số theo giá, tuổi, hãng, nguồn và kilomet, kèm sàng lọc tiêu đề nghi giá thuê/trả trước; các cờ cần kiểm tra thủ công. Xem [báo cáo RQ2](reports/BAO_CAO_RQ2.md). Có thể tạo lại báo cáo từ các dự đoán gốc bằng `python -m car_data rq2-review --dataset-id <dataset_id>`; lệnh kiểm tra dữ liệu, mô hình và dự đoán trước khi phân tích, không huấn luyện lại.

Form ước lượng cho phép chọn mô hình được chọn ban đầu hoặc Ridge và XGBoost nếu hai mô hình này đã được huấn luyện lại cho đúng dataset. Có thể tạo lại bằng `python -m car_data fit-alternatives --dataset-id <dataset_id> --device cuda` (hoặc `--device cpu`). Lệnh dùng đúng tập train, cấu hình và phiên bản thư viện gốc; không đánh giá lại trên test hay thay thế mô hình gốc. XGBoost lưu với thiết bị dự đoán CPU để có thể dùng trên máy không có GPU. Bảng cross-validation là kết quả so sánh cũ; chỉ mô hình gốc có chỉ số test trong báo cáo.

Chạy từ thư mục dự án:

```powershell
cd D:\DATA
& '.\.venv\Scripts\python.exe' -m car_data dashboard
```

Nếu đang dùng môi trường Python đã có của dự án gốc trên máy này:

```powershell
& 'D:\ML\car-crawler\.venv\Scripts\python.exe' -m car_data dashboard
```

Sau đó mở **http://127.0.0.1:8501/**. Giữ terminal chạy; nhấn `Ctrl+C` để dừng. Nếu cổng đã được dùng, chọn cổng khác:

```powershell
& 'D:\ML\car-crawler\.venv\Scripts\python.exe' -m car_data dashboard --port 8502
```

Khi có dataset nguồn, mỗi lần khởi động lệnh kiểm tra fingerprint manifest và hash của `observations.csv` / `excluded.csv`, rồi xuất JSON vào `dashboard/dist/data/`. Bước này không kiểm tra lại toàn bộ HTML lưu trữ và không thay đổi dataset nguồn. Khi chưa có dataset nguồn, dashboard dùng các snapshot JSON đóng gói sau khi kiểm tra cấu trúc, ID và số dòng; không âm thầm dùng snapshot để bỏ qua lỗi hash của dataset nguồn. Dataset tạo bằng giao diện sẽ tự cập nhật vào bộ chọn; nếu tạo bằng lệnh `prepare-data` ở terminal khác, khởi động lại dashboard để xuất lại danh sách.

**Crawl ngay trên giao diện:**

1. Mở **Thu thập dữ liệu** hoặc `http://127.0.0.1:8501/#crawl`.
2. Chọn **Cả 3 nguồn · chạy đồng thời** hoặc một nguồn, chọn độ trễ (0,5–60 giây), rồi bấm **Bắt đầu crawl**. Các nguồn đều không giới hạn URL. Chế độ cả ba tự tiếp tục checkpoint mới nhất của mỗi nguồn và hiển thị số tin/URL chờ/trạng thái riêng.
3. Xem số tin đã lưu, URL đang chờ, URL lỗi và nhật ký. **Dừng và lưu** giữ checkpoint; **Chọn tiếp tục** trong lịch sử nạp lại lần crawl để chạy tiếp. Các CSV sao chép từ dự án cũ không có checkpoint chỉ dùng để xử lý dữ liệu.
4. Sau khi crawl kết thúc, chọn xử lý tất cả dữ liệu thô cũ và mới hoặc một lần crawl cụ thể, rồi bấm **Xử lý dữ liệu**.
5. Khi hoàn tất, dataset xuất hiện trong bộ chọn. Bấm **Mở dataset để phân tích** để chuyển sang phiên bản đó.

Kết quả xử lý ghi rõ số quan sát đầu vào, tin được giữ và quan sát bị loại. Nếu không giữ được tin nào, giao diện cảnh báo **Chưa có tin hợp lệ** và dẫn đến lý do loại. Chợ Tốt dùng giá trị số chỗ đã giải mã trong `carseats`; các CSV cũ có trường này trong `attributes_raw` cũng được đọc khi xử lý lại. Số chỗ thiếu hoặc ghi “Khác” vẫn được giữ là chưa xác định.

Mỗi lúc chỉ chạy một tác vụ trong cùng thư mục dữ liệu; tác vụ crawl đồng thời gồm ba worker. Có thể đổi sang trang phân tích khác khi tác vụ chạy; giữ tiến trình dashboard hoạt động. **Dừng và lưu** yêu cầu các worker dừng và có thể cần chờ yêu cầu mạng hiện tại kết thúc trước khi xuất CSV. Dữ liệu crawl được lưu tại `data/raw/` và `data/processed/`; dataset có phiên bản nằm tại `data/datasets/`. Biểu đồ dashboard được tính từ dataset; lệnh `car_data eda` vẫn dùng để xuất báo cáo CSV/PNG riêng vào `data/analysis/`.

Các chức năng:

- Chọn dataset; lọc hãng, dòng xe, khu vực, nhiên liệu, năm sản xuất và giá theo triệu đồng.
- Thống kê cập nhật theo phần đang lọc; bảng hỗ trợ tìm kiếm không dấu, sắp xếp, phân trang và xem chi tiết.
- Histogram giá, biểu đồ phân tán tuổi/kilomet và giá, boxplot giá theo nhóm, biểu đồ độ phủ.
- Dataset tạo mới lưu `mileage_original`, `mileage_description`, trạng thái và `mileage_for_analysis`; 0 km chưa xác minh, kilomet mâu thuẫn hoặc có cờ rà soát không được tự dùng trong thống kê kilomet. Kilomet ước lượng chỉ lưu riêng cho giá trị thiếu/0, lấy trung vị nhóm cùng hãng, dòng, năm, nhiên liệu, hộp số với tối thiểu 10 tin đạt sàng lọc; không thay số nguồn và không tự đưa vào EDA. Tuổi 0–1 được xét riêng. Các ngưỡng 100.000 km/năm (tuổi ≥ 2) và 500.000 km (tuổi 0–1) là ngưỡng rà soát, không tự khẳng định dữ liệu lỗi.
- Số mẫu của trung vị là số tin, chưa xác minh một tin tương đương một xe; các tin đăng trên nhiều nguồn có thể khiến kết quả ước lượng bị lệch. Các giá trị ước lượng là tham khảo và không được xem là số kilomet đã xác nhận.
- Nhóm tham chiếu hiện loại các kilomet được đánh dấu cần rà soát, nhưng chưa loại mọi tin có cờ mâu thuẫn về năm, nhiên liệu hoặc hộp số. Cần kiểm tra thêm các cờ này nếu dùng giá trị ước lượng trong phân tích quan trọng.
- Trung vị thí điểm ghép cùng năm sản xuất; nếu bổ sung các đợt crawl từ những năm quan sát khác nhau, cần đánh giá lại và có thể nhóm theo tuổi xe tại thời điểm quan sát để tránh trộn những xe đã sử dụng trong thời gian khác nhau.
- Giá xe mới và thông số tham khảo được lưu trong `car_data/reference/new_car_specs.csv` và đóng băng trong dataset; nguồn thí điểm gồm một số phiên bản Toyota Vios, Veloz và Mitsubishi Xpander 2026. Chỉ đối chiếu khi hãng, dòng, phiên bản và năm khớp chính xác và ngày quan sát cách ngày tham khảo không quá 30 ngày. Giá cao hơn giá tham khảo chỉ được gắn cờ; không tự sửa. Bảng này chưa bao phủ các dòng xe còn lại.
- Tin có giá dưới 50 triệu được gắn cờ để kiểm tra tiền trả trước, xe hỏng hoặc giá thực; ngưỡng này không tự loại tin và không khẳng định giá sai.
- Tương tác biểu đồ: nút **+ / −**, **Ctrl + cuộn chuột**, kéo để di chuyển sau khi phóng, **Đặt lại** để khôi phục; **Mở rộng** để xem trong khung lớn. Histogram, scatter và boxplot giữ nhãn trục khi phóng; có thể chọn giãn riêng trục ngang/dọc. Khi biểu đồ được chọn bằng bàn phím, dùng `+`, `-`, phím mũi tên, `0` và `F`. PNG tải về giữ khung nhìn hiện tại; dữ liệu và thống kê không thay đổi theo thao tác phóng.
- Tải CSV của phần đang lọc và tải biểu đồ PNG.
- Xem lý do loại, trường bị trống, cờ kilomet thấp và các quan sát bị loại.
- Bắt đầu/tiếp tục/dừng crawl, theo dõi tiến độ và xử lý dữ liệu trực tiếp trên máy.

**Phạm vi số liệu:** luồng xử lý và biểu đồ lý do loại luôn tính trên toàn bộ dataset; chỉ số tin hợp lệ, EDA và cờ rà soát tính theo bộ lọc chung. Bảng quan sát bị loại có bộ lọc lý do riêng. Giao diện ghi rõ các phạm vi này. Các nhóm lý do loại có thể chồng lấp; thiếu kilomet khác 0 km; dung tích xe điện là không áp dụng.

Chỉ xuất dữ liệu cho giao diện, không chạy server:

```powershell
& 'D:\ML\car-crawler\.venv\Scripts\python.exe' -m car_data dashboard --export-only
```

Mã frontend nằm trong `dashboard/dist/`; `car_data/dashboard.py` đọc, kiểm tra và xuất dữ liệu, đồng thời cung cấp server chỉ lắng nghe `127.0.0.1`. `car_data/dashboard_jobs.py` quản lý các tác vụ nền và checkpoint. Bản giao diện tĩnh vẫn xem được dữ liệu nhưng chức năng crawl cần server Python cục bộ.

Kiểm thử phần dashboard:

```powershell
& 'D:\ML\car-crawler\.venv\Scripts\python.exe' -m unittest discover -s tests -v
node --test dashboard/tests/data-utils.test.mjs
node dashboard/tests/empty-dataset-qa.mjs
```

## Cấu trúc mã nguồn

```text
car_crawler/    # Spider, parser, engine, pipeline, SQLite checkpoint
car_data/       # prepare-data, quality, eda, dashboard và preprocessing
dashboard/      # Giao diện HTML/CSS/JS, dữ liệu JSON xuất và kiểm thử giao diện
notebooks/     # Thực hành Khoa học dữ liệu
data/          # Bản sao raw/processed/dataset, kết quả phát sinh riêng
EXPORT_MANIFEST.json  # Nguồn và hash các file đã sao chép
```

Môi trường `.venv`, model, experiments, báo cáo BTL và lịch sử Git của dự án ML không được sao chép. Các lần crawl/xử lý tại D:\DATA chỉ ghi trong bản này, trừ khi bạn chủ động truyền `--data-dir` sang thư mục khác.

## Phân tích giá rao và mô hình

Cài các thư viện trong `requirements.txt`, rồi dùng dataset đã xử lý; không cần crawl lại. Chạy từ thư mục dự án:

```powershell
& '.\.venv\Scripts\python.exe' -m car_data model-analysis --dataset-id used-cars-v1-cefc90b244c173b6 --device cuda
& '.\.venv\Scripts\python.exe' -m car_data model-review --dataset-id used-cars-v1-cefc90b244c173b6
& '.\.venv\Scripts\python.exe' -m car_data rq1-review --dataset-id used-cars-v1-cefc90b244c173b6
& '.\.venv\Scripts\python.exe' -m car_data dashboard
```

Nếu máy không có GPU NVIDIA tương thích, thay `--device cuda` bằng `--device cpu`. CUDA chỉ áp dụng cho XGBoost; Ridge và HistGradientBoosting chạy CPU. XGBoost có thể cần driver NVIDIA phù hợp. Mô hình được chọn bằng MAE trung bình trên 5 fold, không nhất thiết là mô hình dùng GPU.

Pipeline kiểm tra hash của `observations.csv`, tách train/test với seed cố định, nhóm bảo thủ một số tin nghi trùng giữa nguồn, xử lý thiếu trong từng fold, so sánh baseline/Ridge/HistGradientBoosting/XGBoost, và đánh giá mô hình được chọn trên test. Kiểm tra nhạy cảm loại giá cực trị từ train và phép chia thời gian là phân tích thăm dò bổ sung, không dùng chọn lại mô hình. Các nhóm nghi trùng không chứng minh cùng một xe.

Mở `http://127.0.0.1:8501/#model` để xem kết quả và form ước lượng. File xuất nằm tại `data/analysis/<dataset_id>/modeling/`: `results.json`, `review_metrics.json`, `split.json`, mô hình `model.joblib`, các biểu đồ và mẫu `candidate_review_random.csv`. Mẫu nghi trùng **cần kiểm tra thủ công**, chưa phải nhãn xác minh. Chỉ nạp mô hình do dự án tạo hoặc từ nguồn tin cậy.

```powershell
& '.\.venv\Scripts\python.exe' -m car_data rq1 --dataset-id used-cars-v1-cefc90b244c173b6
& '.\.venv\Scripts\python.exe' -m car_data rq2 --dataset-id used-cars-v1-cefc90b244c173b6
```

Hai lệnh `rq1` và `rq2` đọc kết quả đã tạo; muốn huấn luyện lại chạy `model-analysis`. Lệnh `rq1-review` tính phần kiểm tra thăm dò dạng đường tuổi, khoảng tin cậy theo hãng và ghi kết quả tại `data/analysis/<dataset_id>/rq1_extended/`. Xem `reports/BAO_CAO_RQ1.md` và `reports/BAO_CAO_PHAN_TICH_MO_HINH.md`; notebook đọc kết quả là `notebooks/02_Price_Analysis_Modeling.ipynb`. Mức chênh giá theo tuổi là mối liên hệ trong mẫu, không phải khấu hao nhân quả; giá ước lượng không được dùng làm giá giao dịch hay quyết định mua bán.

Để chạy thí nghiệm cách ly các cặp tin có bằng chứng nghi trùng mạnh và so sánh trên cùng test cũ cùng một tập chia mới:

```powershell
& '.\.venv\Scripts\python.exe' -m car_data duplicate-sensitivity --dataset-id used-cars-v1-cefc90b244c173b6 --device cuda
```

Mỗi lần chạy có thư mục riêng dưới `data/analysis/<dataset_id>/duplicate_group_sensitivity/`; không thay thế dataset, mô hình hay kết quả cũ của dashboard. Các cặp được rà soát sau khi biết tập chia cũ nên đây là phân tích thăm dò; xem `reports/BAO_CAO_SO_SANH_TACH_TRUNG.md`.
