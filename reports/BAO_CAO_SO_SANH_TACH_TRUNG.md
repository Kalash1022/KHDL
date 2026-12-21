# So sánh mô hình sau khi cách ly tin nghi trùng

## Câu hỏi và phạm vi

Thí nghiệm kiểm tra liệu việc hạn chế các tin có bằng chứng mạnh về nội dung rao dùng lại ở cả tập huấn luyện và tập kiểm tra có làm thay đổi kết quả mô hình dự đoán giá rao hay không. Nguồn là dataset `used-cars-v1-cefc90b244c173b6`, gồm 48.664 bản ghi; dữ liệu gốc không bị thay đổi.

Từ kết quả [rà soát 72 cặp ưu tiên](XAC_MINH_72_CAP_TRAIN_TEST.md), 33 cặp có bằng chứng mạnh được dùng làm liên kết bổ sung. Đây là giả định thận trọng để chia tập, không khẳng định chắc chắn các tin nói về cùng xe. Giữ nguyên các nhóm nghi vấn của lần chạy trước và nối thêm 33 liên kết này theo quan hệ bắc cầu. Không thêm 39 cặp còn lại làm liên kết mới; trong kết quả này, 39 cặp đó không nằm chung nhóm.

Đây **không phải rà soát xong toàn bộ tin trùng**. Các tin chưa nhận diện vẫn có thể đi qua ranh giới train/test. Vì 72 cặp đã được chọn để rà soát dựa trên tập chia cũ, thí nghiệm và cả phép chia mới dưới đây là **phân tích thăm dò**, không phải đánh giá trên tập độc lập hoàn toàn chưa được xem xét.

## Phép thử 1: giữ nguyên test để so sánh

Giữ nguyên 9.757 bản ghi test cũ. Trong 38.907 bản ghi train cũ, tạm loại 33 bản ghi thuộc các nhóm có liên hệ với test theo quy tắc trên; còn 38.874 bản ghi để huấn luyện lại. Việc loại này chỉ áp dụng cho thí nghiệm, không xóa bản ghi khỏi dataset. Mô hình dùng lại loại và siêu tham số đã chọn trước đó là **HistGradientBoosting**; không chọn lại theo điểm test.

| Chỉ số trên cùng 9.757 tin test | Mô hình cũ | Huấn luyện lại sau khi cách ly | Chênh lệch mới − cũ |
| --- | ---: | ---: | ---: |
| MAE, triệu đồng | 151,56 | 151,21 | −0,35 |
| MAPE | 20,05% | 19,98% | −0,076 điểm phần trăm |
| MdAPE | 10,94% | 10,72% | −0,21 điểm phần trăm |
| R² trên log giá | 0,90114 | 0,90091 | −0,00023 |

Trong thí nghiệm này, chỉ số toàn tập thay đổi ít và không có dấu hiệu xấu đi rõ rệt. Điều đó **không chứng minh không có rò rỉ**, không xác định được tác động của các tin trùng còn bỏ sót và không chứng minh việc cách ly gây ra mức chênh lệch. Trên riêng 26 tin test xuất hiện trực tiếp trong 33 cặp được rà soát, MAE thay đổi từ khoảng 147,32 lên 147,66 triệu đồng; tập con này rất nhỏ, được chọn sau khi xem dữ liệu và không đại diện cho toàn bộ test.

## Phép thử 2: chia lại theo nhóm và huấn luyện lại

Dùng `GroupShuffleSplit`, seed 42, để các bản ghi có cùng nhóm được giữ trong cùng tập; sau đó dùng 5-fold `GroupKFold` trên train và chỉ chọn mô hình bằng MAE trung bình của các fold. Đã kiểm tra không có nhóm nào cùng xuất hiện ở train/test hoặc ở hai phía train/validation của một fold.

Tập mới có **38.922 tin train và 9.742 tin test**. So sánh baseline trung vị, Ridge, HistGradientBoosting và XGBoost; HistGradientBoosting có MAE trung bình trên 5 fold thấp nhất và được chọn. XGBoost được chạy với CUDA; HistGradientBoosting chạy CPU.

| Chỉ số | Test cũ, mô hình cũ | Test mới, mô hình chọn từ CV mới |
| --- | ---: | ---: |
| Số tin test | 9.757 | 9.742 |
| MAE, triệu đồng | 151,56 | 154,91 |
| MAPE | 20,05% | 21,18% |
| MdAPE | 10,94% | 10,65% |
| R² trên log giá | 0,90114 | 0,89540 |

Hai cột dùng **hai tập test khác nhau**, có 1.988 bản ghi chung; phần còn lại có thành phần khác và có thể từng được dùng khi huấn luyện hoặc xem xét trước đây. Vì vậy không thể quy phần chênh lệch điểm số chỉ cho việc xử lý tin nghi trùng, cũng không coi test mới là test độc lập chưa từng được dùng.

## Kết luận và việc cần làm tiếp

Trên cùng test cũ, phép cách ly 33 dòng train làm các chỉ số tổng thể thay đổi ít. Kết quả này giúp thu hẹp lo ngại đối với **các liên kết đã kiểm tra trong phép thử**, không loại bỏ nguy cơ từ những tin trùng khác. Cần đánh giá trên dữ liệu mới hoặc tập kiểm tra thực sự chưa được sử dụng, với chính sách xác định nhóm định trước. Những mâu thuẫn về năm, nhiên liệu và đơn vị km/Miles trong báo cáo rà soát phải được xác minh riêng trước khi sửa dữ liệu.

Dashboard vẫn dùng mô hình cũ; không tự động thay thế mô hình phục vụ dự đoán bằng một trong các mô hình thăm dò này.

## Tệp và lệnh

Kết quả lần chạy: `data/analysis/used-cars-v1-cefc90b244c173b6/duplicate_group_sensitivity/20261220T151559_563401Z/`.

- `results.json`, `rq2_metrics.json`: cấu hình, hash, điểm 5-fold và test mới.
- `fixed_test_metrics.json`, `fixed_test_predictions.csv`, `fixed_test_removed_train.csv`: so sánh trên cùng test và danh sách dòng train tạm loại.
- `group_membership.csv`, `reviewed_evidence_edges.csv`, `split.json`: dữ liệu truy vết nhóm, liên kết đã dùng và tập chia mới.
- `model.joblib`, `fixed_test_refit.joblib`: mô hình thí nghiệm, không tự nạp lên dashboard.

Chạy lại từ `D:\DATA`:

```powershell
& '.\.venv\Scripts\python.exe' -m car_data duplicate-sensitivity --dataset-id used-cars-v1-cefc90b244c173b6 --device cuda
```

Thay `cuda` bằng `cpu` nếu không có GPU phù hợp. Mỗi lần chạy tạo một thư mục kết quả riêng; lệnh kiểm tra hash dataset, kết quả cũ và bảng rà soát trước khi chạy.
