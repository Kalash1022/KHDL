# Khám phá dữ liệu ô tô

Chạy từ thư mục gốc của bản clone KHDL, với Python 3.11 trở lên:

```powershell
python -m venv .venv
& '.\.venv\Scripts\python.exe' -m pip install -r requirements.txt
& '.\.venv\Scripts\python.exe' -m car_data eda --dataset-id used-cars-v1-d803ce41bc150544
```

Lệnh kiểm tra fingerprint của manifest, hash các CSV và đầu vào lưu trữ trước khi phân tích. Dataset đầu vào được giữ nguyên; kết quả được ghi tại `data/analysis/<dataset_id>/`.

Kết quả gồm thống kê số, dữ liệu thiếu, độ phủ hãng/dòng xe/năm/khu vực/nhiên liệu/kiểu dáng, biểu đồ phân bố giá và tuổi xe so với giá. Giá tính bằng VND; thiếu kilomet khác kilomet bằng 0. Không điền thiếu và không huấn luyện mô hình. Giá là giá rao bán; tương quan không chứng minh quan hệ nhân quả.

Có thể mở [notebook](../notebooks/01_Car_Data_Exploration.ipynb) với kernel đã cài requirements và IPython. Notebook tự tìm thư mục dự án từ thư mục hiện tại; không cần đặt bản clone tại D:/DATA. Notebook dùng dataset lịch sử 719 mẫu và không tự crawl.

Báo cáo tiến độ của nhóm được giữ trong [reports/](../reports/). Đây là các tài liệu có sẵn của dự án, không phải báo cáo mới sinh cho từng lần chạy EDA.
