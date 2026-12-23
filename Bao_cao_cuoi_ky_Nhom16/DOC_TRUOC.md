# Bộ báo cáo cuối kỳ — Nhóm 16

- `BAO_CAO_CUOI_KY_KHDL.pdf`: báo cáo chính 19 trang; tệp `.tex` và các thư mục `chi_tiet`, `assets`, `figures` là nguồn để biên dịch.
- `SLIDE_BAO_CAO_CUOI_KY_NHOM_16.pptx`: 16 slide, chữ chỉnh sửa được; biểu đồ là hình ảnh.
- `SLIDE_BAO_CAO_CUOI_KY_NHOM_16.pdf`: bản xem nhanh tạo từ cùng nội dung với PPTX.
- `LOI_DAN_THUYET_TRINH.md`: lời dẫn gợi ý cho từng slide.
- `pdp_48607.csv`, `pdp_manifest.json`, `tinh_pdp.py`: số liệu, hash và mã tính lại PDP. Biểu đồ trong `figures/pdp_hgb_48607.pdf` và `.png`.
- `build_slides.py`: nguồn tạo slide PPTX/PDF, sử dụng PPTX hiện có làm mẫu cùng các ảnh trong `assets` và `figures`.

## Phạm vi và bằng chứng

Tập chính có 48.607 tin sau khi tạm loại 57 quan sát giá đã rà soát, với 38.879 train và 9.728 test. Test đã xem nên kết quả và H2 chỉ mang tính thăm dò. Các kết quả cũ trên tập 48.664 tin được ghi riêng. Giá là giá rao, không phải giá giao dịch. PDP phản ánh dự đoán mô hình trên tập train, không chứng minh quan hệ nhân quả.

Đường dẫn tương đối từ gốc repository KHDL:

- `reports/filtered_research/20261221T144206_599471Z/`: nghiên cứu RQ1, phép so sánh có và không có kilomet.
- `reports/filtered_model_comparison/20261222T150612_293292Z/`: so sánh các mô hình trên tập chính, bao gồm HGB trung vị.
- `reports/filtered_hgb_nan/20261223T042812_051826Z/`: thí nghiệm và mô hình HGB giữ NaN.
- `reports/BAO_CAO_RQ1_RQ2_TAP_RA_SOAT_GIA.md`, `reports/BAO_CAO_HGB_NAN_TAP_RA_SOAT_GIA.md`: giải thích kết quả gốc.
- `pdp_manifest.json` trong thư mục báo cáo: dấu vết phiên bản dữ liệu, split, mô hình và kết quả PDP.

Giao diện và màu slide kế thừa mẫu HUST. Để chạy lại cần có các báo cáo, model và dữ liệu đúng phiên bản; bản clone không kèm dữ liệu hoặc model sẽ không tự tái tạo được kết quả. Chỉ nạp joblib từ nguồn tin cậy.

## Chạy lại PDP

Tại thư mục gốc repository, chuẩn bị `data` và cài `requirements.txt`, `requirements-models.txt`; môi trường tham chiếu Python 3.11.9, scikit-learn 1.9.1, XGBoost 3.2.0. Ví dụ PowerShell khi thư mục báo cáo nằm trong gốc repo:

```powershell
.\.venv\Scripts\python.exe Bao_cao_cuoi_ky_Nhom16\tinh_pdp.py --project-root . --data-dir data --output-dir Bao_cao_cuoi_ky_Nhom16
```

Script kiểm tra hash và tính PDP trên train, không đánh giá lại test. Muốn biên dịch lại PDF báo cáo, chạy XeLaTeX hai lần trong thư mục báo cáo và cần phông Times New Roman, Arial, Consolas:

```powershell
xelatex -interaction=nonstopmode -halt-on-error BAO_CAO_CUOI_KY_KHDL.tex
xelatex -interaction=nonstopmode -halt-on-error BAO_CAO_CUOI_KY_KHDL.tex
```

Kiểm tra tên học phần, thông tin lớp, giảng viên và thời lượng theo yêu cầu thực tế. Trước khi trình chiếu, mở PPTX trong PowerPoint để kiểm tra phông và bố cục; bản PDF tạo từ cùng nội dung có thể khác đôi chút về hiển thị.
