# Rà soát mẫu tin nghi trùng

## Phạm vi và cách làm

- Dataset: `used-cars-v1-cefc90b244c173b6`; mẫu ngẫu nhiên đã tạo sẵn gồm **50 nhóm, 148 tin**. SHA-256 của tệp mẫu: `b56fd145d4766be4abaccb9f14a44a57a012bf020f6aededaf109680164f08a0`.
- Đối chiếu từng nhóm theo tiêu đề, giá, năm, phiên bản và thông tin đã thu thập; với những cặp được liệt kê, kiểm tra thêm nội dung mô tả đã lưu trong `data/raw/all_sources.csv`. Các số trong cặp là `nguồn:mã tin` và có liên kết trong bảng chi tiết.
- Rà soát dựa trên bản chụp khi crawl, không phải xác thực tình trạng hiện tại của website. Mô tả giống nhau có thể do sao chép; đây là bằng chứng nghi trùng mạnh, **không phải xác nhận chắc chắn cùng một chiếc xe**.
- Cách tạo nhóm dựa trên các trường giống nhau, không dựa trên giá, và chưa phát hiện hết mọi tin trùng. Các tin cùng nhóm không tự động được coi là cùng xe. Những tin chưa nêu trong bảng cặp cần rà soát riêng.

## Kết quả

- **33/50 nhóm** có ít nhất một cặp có bằng chứng nghi trùng mạnh từ nội dung mô tả; tổng cộng **39 cặp** được ghi rõ. Một nhóm có thể chứa nhiều tin chưa được xác minh và các cặp có thể chung một tin.
- **17/50 nhóm còn lại** chưa đủ bằng chứng với các tiêu chí đã kiểm tra. Không có nghĩa các nhóm này chắc chắn là xe khác nhau.
- Chưa xác nhận thực tế danh tính xe, chưa xóa hoặc gộp bản ghi và chưa chạy lại mô hình. Phân loại này không phải tỷ lệ trùng chính xác của toàn bộ dataset.

## Vấn đề cần chú ý

- Nhóm Hyundai Accent có tin **thu mua ô tô** (`chotot:128424713`): không nên tự coi tin này là tin bán cùng xe; số km 55.555 cũng cần kiểm tra.
- Nhóm Hyundai Getz: tiêu đề hai nguồn lần lượt ghi động cơ 1.1 và 1.5 dù mô tả giống nhau; cần đối chiếu thông số gốc.
- Nhóm Ford Everest: một tiêu đề ghi đời 2024 trong khi trường năm đã chuẩn hóa và tin còn lại ghi 2025; cần xác minh năm sản xuất.
- Nhóm Toyota Fortuner 2016: một tiêu đề ghi 2.4 MT, trong khi các tin khác ghi 2.5G; có thể có sai thông tin hoặc ghép nhầm.

## Tệp kết quả

- `data/analysis/used-cars-v1-cefc90b244c173b6/modeling/candidate_review_groups_checked.csv`: kết luận và lưu ý cho từng nhóm.
- `data/analysis/used-cars-v1-cefc90b244c173b6/modeling/candidate_review_pairs_checked.csv`: từng cặp có bằng chứng, đường dẫn hai tin và giải thích.
- `data/analysis/used-cars-v1-cefc90b244c173b6/modeling/candidate_review_random.csv`: mẫu ban đầu, gồm toàn bộ 148 tin và URL.

Có thể mở các CSV bằng Excel hoặc VS Code; mã hóa UTF-8 có BOM đối với hai bảng kết quả. Tệp kết quả rà soát được đặt riêng vì lệnh `model-review` có thể tạo lại mẫu ban đầu.

Để xác minh chắc hơn, đối chiếu ảnh thực tế hoặc thông tin nhận dạng đáng tin cậy từ nguồn phù hợp; xác minh riêng từng tin. Nếu sau này thay đổi quy tắc gộp hoặc dữ liệu huấn luyện, cần tạo phiên bản dataset/kết quả mới và đánh giá lại mô hình.
