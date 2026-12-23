# Mô hình giá sử dụng kilomet với trung vị và cờ thiếu

Mô hình HistGradientBoosting sử dụng `mileage_for_analysis` và các đặc trưng sẵn có. Nếu kilomet không đủ điều kiện phân tích, `SimpleImputer` điền trung vị học từ tập train; cờ thiếu cũng được đưa vào mô hình. Trung vị được tính lại riêng trong mỗi fold và train cuối; test sử dụng trung vị của train. Không thay kilomet nguồn và không sử dụng cột `mileage_estimated` tính toàn dataset.

## Kết quả

Dataset `used-cars-v1-cefc90b244c173b6`, split nhóm nghi trùng `20261220T151559_563401Z`. Loại 57 quan sát giá theo manifest của `price-policy-v1-29aa9dcabe7fe87e` (43 train, 14 test), sau khi kiểm tra hash và danh tính quan sát: **38.879 train**, **9.728 test**. Trung vị kilomet của train cuối: **65.000 km**. Trung bình MAE 5 fold: **156,88 triệu đồng**. Trên test đã xem, MAE thăm dò **152,82 triệu đồng**, MAPE **19,81%**; test này không phải đánh giá độc lập mới. Những tin nghi trùng và giá đáng nghi còn lại chưa được xác minh hết.

Kết quả được lưu riêng dưới `data/analysis/<dataset_id>/mileage_median_models/20261221T135513_020152Z/`, gồm `model.joblib`, `results.json` và `test_predictions.csv`. Không thay thế mô hình dashboard hay dataset gốc. `results.json` lưu hash dữ liệu, split, nhóm, tập loại giá, mã, mô hình và dự đoán. Lượt chạy đã được kiểm tra bằng cách nạp lại model và đối chiếu 200 dự đoán.

## Chạy lại

Trên Windows, từ thư mục chứa mã của nhánh này; thay đường dẫn môi trường Python và thư mục dữ liệu cho phù hợp. Cần dataset, tập chia và thư mục price-policy đúng hash; không cần sao chép raw hoặc HTML cho bước huấn luyện này.

```powershell
& 'D:\DATA\.venv\Scripts\python.exe' -m unittest tests.test_mileage_median_model tests.test_mileage_rq2_experiment tests.test_price_policy
& 'D:\DATA\.venv\Scripts\python.exe' -m car_data.mileage_median_model --data-dir D:\DATA\data --dataset-id used-cars-v1-cefc90b244c173b6 --split-dir D:\DATA\data\analysis\used-cars-v1-cefc90b244c173b6\duplicate_group_sensitivity\20261220T151559_563401Z --price-policy-dir D:\DATA\data\analysis\used-cars-v1-cefc90b244c173b6\price_policy_versions\price-policy-v1-29aa9dcabe7fe87e
```

Mỗi lần chạy tạo một thư mục kết quả mới, không ghi đè kết quả cũ.

## Dashboard

Chạy lệnh sau từ thư mục chứa mã của nhánh này. Bước khởi động đọc và xuất các dataset từ thư mục dữ liệu; với nhiều dữ liệu lần đầu có thể mất thời gian.

```powershell
& 'D:\DATA\.venv\Scripts\python.exe' -m car_data dashboard --data-dir D:\DATA\data --port 8501
```

Mở `http://127.0.0.1:8501/`, chọn dataset `used-cars-v1-cefc90b244c173b6`, rồi mở mục **Mô hình và kết quả**. Phần **Ước lượng giá rao** mặc định chọn mô hình kilomet trung vị khi phiên bản model, dataset, split và tập loại giá khớp. Người dùng có thể nhập km hoặc để trống; dashboard thông báo khi dùng trung vị. Mô hình gốc vẫn có trong danh sách và các bảng kết quả gốc vẫn được trình bày riêng. Nếu dùng cổng khác, thay `--port 8501` và địa chỉ tương ứng.

Dashboard không tự huấn luyện lại hoặc thay model gốc. Phiên bản trung vị chỉ xuất hiện với dataset và các tệp xác minh phù hợp; nếu thiếu hoặc tệp bị thay đổi, hãy khôi phục đúng dữ liệu, tập split, danh sách giá và model rồi tải lại dashboard.

## EDA và kilomet ước lượng

Vào **Phân tích EDA → Mối liên hệ**, chọn trục ngang **Kilomet đã đi**. Mặc định, biểu đồ chỉ vẽ kilomet quan sát đã qua sàng lọc. Bật **Hiển thị thêm kilomet ước lượng** để xem thêm các giá trị `mileage_estimated`: điểm tròn là quan sát, tam giác là ước lượng. Chú thích, số lượng từng nhóm, thông tin khi rê chuột và khi xuất PNG đều phân biệt hai loại. Bấm vào một điểm để xem kilomet nguồn, ước lượng và số tin dùng tính trung vị. Giá trị thiếu nhưng không có ước lượng không được vẽ.

Ước lượng EDA được tính riêng từ trung vị của các xe cùng hãng, dòng, năm, nhiên liệu và hộp số với ít nhất 10 quan sát phù hợp trong dataset gốc trước lọc giá; không phải số km đo được. Đây không phải trung vị 65.000 km của mô hình dự đoán, vốn chỉ được học từ train. Bảng thống kê mô tả kilomet vẫn dùng số quan sát qua sàng lọc dù bật hiển thị ước lượng; không ghi đè dữ liệu hay tự đưa ước lượng vào model. Với dataset hiện tại và không lọc, biểu đồ có 40.916 quan sát và thêm 2.827 ước lượng khi bật.

## Chọn tập đã rà soát giá

Tại các trang Tổng quan, Khám phá, EDA hoặc Chất lượng dữ liệu, bật **Tạm loại các tin giá đã rà soát** ở khu vực lọc. Dashboard kiểm tra hash dataset và bản dẫn xuất trước khi lọc 57 quan sát đã duyệt, còn **48.607 tin** trước các bộ lọc khác. Tắt tùy chọn để quay về dataset gốc 48.664 tin. Các số của pipeline nguồn và quan sát bị loại ở trang Chất lượng vẫn ghi cho toàn dataset gốc; tập rà soát giá là một phạm vi phân tích riêng, không sửa hoặc xóa dữ liệu.

Khi xem **Mô hình và kết quả**, mục **RQ1 và RQ2 · Tập đã rà soát giá** trình bày hồi quy và so sánh 5 fold trên cùng tập 48.607 tin; kết quả mô hình gốc ở khối riêng. Các kết quả được đối chiếu với hash dữ liệu, split, danh sách loại và dự đoán trước khi hiển thị. Phép chia và test đã từng được xem nên kết quả test là thăm dò. Báo cáo đầy đủ: `reports/BAO_CAO_RQ1_RQ2_TAP_RA_SOAT_GIA.md`.
