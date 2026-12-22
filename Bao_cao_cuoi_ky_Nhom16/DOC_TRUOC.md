# Bộ báo cáo cuối kỳ — Nhóm 16

- `BAO_CAO_CUOI_KY_KHDL.pdf`: báo cáo 12 trang A4.
- `SLIDE_BAO_CAO_CUOI_KY_NHOM_16.pptx`: 15 slide; nội dung chữ là các hộp văn bản có thể chỉnh sửa, biểu đồ là hình ảnh.
- `SLIDE_BAO_CAO_CUOI_KY_NHOM_16.pdf`: bản xem trước 15 slide, tạo từ cùng nội dung với PPTX; cách hiển thị có thể thay đổi đôi chút khi mở PPTX bằng PowerPoint.
- `LOI_DAN_THUYET_TRINH.md`: lời dẫn gợi ý khoảng 8–10 phút, có thể điều chỉnh theo yêu cầu.
- `BAO_CAO_CUOI_KY_KHDL.tex`, `assets/` và `figures/`: nguồn LaTeX và hình để chỉnh sửa, biên dịch lại báo cáo PDF. `evidence.json` lưu mã băm và số đếm được dùng để đối chiếu dữ liệu.

## Phạm vi và nguồn

Báo cáo chính dùng 48.607 tin sau khi tạm loại 57 quan sát giá đã rà soát. Các kết quả lịch sử trên 48.664 tin được ghi rõ phạm vi; đặc biệt, xếp hạng mức quan trọng nhóm biến chưa được tính lại tương ứng trên tập chính. Kết quả trên test đã xem là thăm dò; không xem là đánh giá độc lập. Đây là giá rao, không phải giá giao dịch.

Bố cục tham khảo `D:\ML\car-crawler\reports\final`; kết quả lấy từ các báo cáo và tệp thí nghiệm của dự án tại `D:\DATA\.local-backup\worktrees\mileage-median\reports`. Logo và hình nền slide lấy từ bộ mẫu HUST trong thư mục tham khảo.

## Kiểm tra trước khi nộp

Nhóm nên rà tên học phần, thông tin lớp, giảng viên, định dạng và thời lượng theo yêu cầu chính thức; các thông tin chưa có không được tự điền. PDF đã được biên dịch và kiểm tra nội dung/trình bày. PPTX đã kiểm tra cấu trúc tệp và XML, nhưng chưa mở được trong PowerPoint tự động ở phiên hiện tại; hãy mở file để kiểm tra phông chữ, bố cục và hiệu ứng trên máy trình chiếu. PDF được tạo song song để tiện đối chiếu.

Để biên dịch lại báo cáo, dùng XeLaTeX từ thư mục này hai lần, với phông Times New Roman, Arial, Consolas và các gói LaTeX cần thiết:

```powershell
xelatex -interaction=nonstopmode -halt-on-error BAO_CAO_CUOI_KY_KHDL.tex
xelatex -interaction=nonstopmode -halt-on-error BAO_CAO_CUOI_KY_KHDL.tex
```
