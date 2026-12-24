# Hướng dẫn sử dụng và tái lập

## Tệp bàn giao

- `BAO_CAO_KHDL_RASOAT_V2.pdf`: báo cáo mới đã biên dịch, giữ nhận diện HUST.
- `BAO_CAO_KHDL_RASOAT_V2.tex`, `assets/`, `hinh/`: nguồn LaTeX và hình dùng trong báo cáo.
- `phan_tich_v2.py`: script phân tích bổ sung; đầu vào chỉ đọc, toàn bộ đầu ra ghi tại `--output`.
- `ket_qua/`: dữ liệu mô tả, OLS, kiểm tra fold, metric, phân tích lỗi, baseline fallback và provenance JSON.
- `DOI_CHIEU_VA_PHAN_BIEN.md`: đối chiếu phát biểu, phạm vi, trạng thái xác minh và giới hạn.
- `nhat_ky.txt`: nhật ký lượt phân tích; `hinh/dashboard_20261223.png` là ảnh chụp thực tế có sẵn từ 23/12/2026, không được script tự tạo.

`pdp_hgb_48607.pdf` được kế thừa từ báo cáo gốc đã tính trên train; mã tính PDP và manifest gốc nằm tại `D:\DATA\Bao_cao_cuoi_ky_Nhom16\tinh_pdp.py` và `pdp_manifest.json`. Script V2 không giả định đã tính lại PDP.

## Môi trường và đầu vào

Môi trường lượt chạy: Python 3.11.9; NumPy 2.4.6, pandas 3.1.2, scikit-learn 1.9.1, statsmodels 0.15.0, matplotlib 3.11.2, joblib 1.6.0 và XGBoost 3.2.0. Chi tiết và hash nguồn được lưu trong `ket_qua/phien_ban_va_nguon.json`. Chỉ nạp joblib từ nguồn tin cậy.

Ở máy này, `--project-root` trỏ bản checkout KHDL `D:\DATA\.local-backup\khdl-main-kiem-thu-20261223`; `--data-dir` là `D:\DATA\data`. Phải có dataset `used-cars-v1-cefc90b244c173b6`, thư mục split `data/analysis/.../duplicate_group_sensitivity/20261220T151559_563401Z`, policy `.../price_policy_versions/price-policy-v1-29aa9dcabe7fe87e`, và ba thư mục `reports/filtered_research`, `reports/filtered_model_comparison`, `reports/filtered_hgb_nan` theo ID trong script. Có thể tải/chuẩn bị các tệp này từ kho dữ liệu đã được cấp quyền; bản clone chỉ có mã không đủ để tái lập.

Ví dụ chạy ở máy này vào **thư mục đầu ra mới**, không ghi đè kết quả đã bàn giao:

```powershell
& 'D:\DATA\.venv\Scripts\python.exe' -u `
  'D:\DATA\Bao_cao_phan_tich_v2_20261224\phan_tich_v2.py' `
  --project-root 'D:\DATA\.local-backup\khdl-main-kiem-thu-20261223' `
  --data-dir 'D:\DATA\data' `
  --output 'D:\DATA\Bao_cao_phan_tich_v2_tai_lap_moi'
```

Thay đường dẫn bằng bản checkout và dữ liệu tương ứng trên máy khác; đặt `--output` bên ngoài thư mục project và thư mục dữ liệu. Script kiểm tra hash dataset, tập loại, split, mã nguồn, kết quả và tệp dự đoán trước khi tính; khác phiên bản sẽ dừng để tránh trộn thí nghiệm. Script tạo hình EDA và CSV mới, không tạo ảnh dashboard hay PDP đã lưu. Số học dấu phẩy động có thể thay đổi nhẹ theo thư viện và hệ thống.

Để biên dịch lại báo cáo PDF, giữ nguyên `assets/` và `hinh/`, chạy trong thư mục bàn giao:

```powershell
xelatex -interaction=nonstopmode -halt-on-error BAO_CAO_KHDL_RASOAT_V2.tex
xelatex -interaction=nonstopmode -halt-on-error BAO_CAO_KHDL_RASOAT_V2.tex
```

Nếu mục lục/tham chiếu còn cảnh báo đã thay đổi, chạy thêm lần nữa. Cần phông Times New Roman, Arial, Consolas và gói LaTeX được sử dụng trong source.

## Phạm vi chạy

EDA và OLS độ nhạy được tính mới; model baseline được nạp từ tệp đã xác minh hash để kiểm tra fallback. Metric của sáu cấu hình theo fold được tổng hợp từ kết quả đã lưu và xác minh ID; không huấn luyện hay tối ưu lại trên test. Phân tích nhóm, tỷ lệ thắng và các trường hợp sai số lớn dùng dự đoán test đã xem, chỉ có tính thăm dò. Xem file đối chiếu để biết giới hạn và đầu vào chưa có.
