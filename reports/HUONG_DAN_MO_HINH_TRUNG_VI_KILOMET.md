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

Mỗi lần chạy tạo một thư mục kết quả mới, không ghi đè kết quả cũ. Để đưa vào dashboard, cần một bước tích hợp riêng và đánh giá trước khi thay thế mô hình đang sử dụng.
