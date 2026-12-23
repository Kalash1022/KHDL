# Phân tích và dự đoán giá rao bán ô tô cũ

> **Kết quả lịch sử — dataset gốc 48.664 tin.** Phạm vi chính đã chọn là tập 48.607 tin sau rà soát giá; xem [kết quả trên tập chính](BAO_CAO_RQ1_RQ2_TAP_RA_SOAT_GIA.md) và [đối chiếu phạm vi](PHAM_VI_KET_QUA_CHINH.md).

## Câu hỏi và dữ liệu

- **RQ1:** Trong các tin rao được thu thập, tuổi xe liên hệ như thế nào với giá rao sau khi xét một số đặc điểm khác?
- **RQ2:** Mô hình dự đoán giá rao chính xác thế nào so với cách lấy trung vị của nhóm xe tương tự?

Phân tích sử dụng dataset `used-cars-v1-cefc90b244c173b6`: 64.501 quan sát đầu vào, 48.664 tin được giữ và 15.837 quan sát bị loại. Giá trong dữ liệu là **giá rao**, không phải giá giao dịch. Chi tiết xử lý: `data/datasets/used-cars-v1-cefc90b244c173b6/quality.md`.

Đầu vào mô hình gồm tuổi xe, kilomet đã qua sàng lọc, hãng, dòng, nhiên liệu, hộp số, kiểu dáng và xuất xứ. Dữ liệu thiếu được xử lý bằng quy tắc học từ tập huấn luyện; không dùng `mileage_estimated` được tính trên toàn bộ dataset. Không tự cắt 1% giá ở hai đầu trong phân tích chính.

## Chia dữ liệu và lựa chọn mô hình

- Tách theo nhóm với seed 42: **38.907 tin train** và **9.757 tin test**.
- Các tin khác nguồn trùng chính xác hãng, dòng, năm, nhiên liệu, khu vực và kilomet không tròn đến hàng nghìn được nhóm bảo thủ thành ứng viên trùng. Đây **không phải** bằng chứng hai tin là cùng xe.
- Train được chia thành 5 fold. Baseline dùng trung vị có lùi cấp theo hãng–dòng–năm, hãng–dòng, hãng và toàn tập train; các nhóm cần tối thiểu 10 tin.
- So sánh Ridge, HistGradientBoosting và XGBoost. XGBoost được huấn luyện trên RTX 4060 bằng CUDA. Mô hình được chọn theo MAE trung bình trên 5 fold, không dùng tập test để chọn.
- Có thể còn tin trùng xuyên nguồn không được ghép, nên sai số test có thể lạc quan. Đã rà soát mẫu ứng viên dựa trên dữ liệu lưu khi crawl; xem `reports/RA_SOAT_MAU_TIN_NGHI_TRUNG.md`. Các cặp có mô tả giống nhau vẫn **chưa được xác nhận chắc chắn là cùng xe**, và kết quả rà soát chưa thay đổi dataset hoặc mô hình.
- Đợt sàng lọc mở rộng được ghi trong `reports/RA_SOAT_TOAN_BO_TIN_NGHI_TRUNG.md`: một số cặp ứng viên nằm ở cả tập huấn luyện và kiểm tra. Đây là nguy cơ rò rỉ cần xác minh, không phải bằng chứng tất cả những cặp đó là cùng xe. Chưa sử dụng kết quả này để thay đổi tập chia hay tính lại các chỉ số bên dưới.
- Đã đối chiếu thủ công ảnh đại diện và mô tả của 72 cặp ưu tiên nằm ở cả train và test; xem `reports/XAC_MINH_72_CAP_TRAIN_TEST.md`. Một số cặp có bằng chứng mạnh về việc dùng lại nội dung rao, nhưng danh tính xe chưa được xác thực độc lập. Các chỉ số bên dưới chưa được tính lại.
- Đã huấn luyện lại trong thí nghiệm riêng sau khi cách ly 33 cặp có bằng chứng mạnh; kết quả, cách so sánh và hạn chế được ghi trong `reports/BAO_CAO_SO_SANH_TACH_TRUNG.md`. Các số dưới đây vẫn là kết quả gốc và dashboard vẫn sử dụng mô hình gốc.

| Phương pháp | MAE validation trung bình, triệu đồng |
|---|---:|
| Baseline trung vị | 184,23 |
| Ridge | 185,71 |
| HistGradientBoosting | **157,77** |
| XGBoost (GPU) | 165,86 |

HistGradientBoosting được chọn. Tập test được đánh giá sau khi chọn mô hình:

| Phương pháp | MAE, triệu đồng | MAPE | MdAPE | R² trên log giá |
|---|---:|---:|---:|---:|
| Baseline trung vị | 162,30 | 34,79% | **8,71%** | 0,781 |
| HistGradientBoosting | **151,56** | **20,05%** | 10,94% | **0,901** |

Mô hình cải thiện MAE và MAPE so với baseline trong phép chia này; MdAPE của baseline lại thấp hơn. Chênh lệch MAPE là khoảng 14,74 điểm phần trăm, đạt ngưỡng giả thuyết 5 điểm phần trăm trong phép thử đã nêu. Kết quả không bảo đảm chính xác tương tự trên dữ liệu tương lai; MAPE cũng nhạy với giá rao rất thấp.

Rà soát RQ2 mở rộng cho thấy baseline có MAE thấp hơn trong hai khoảng giá từ 1 tỷ đồng. Bộ lọc từ khóa trên tiêu đề gắn cờ 24 tin train và 10 tin test có thể liên quan giá thuê hoặc trả trước; các tin này cần xác minh và chưa tự động bị loại. Tập test đã được xem trong các phân tích bổ sung, vì vậy các kết quả không phải đánh giá độc lập mới. Chi tiết theo nhóm, danh sách cần đối chiếu và kiểm tra thăm dò: [BAO_CAO_RQ2.md](BAO_CAO_RQ2.md).

Sai số khác nhau giữa các khoảng giá. Trong tập test, xe có giá rao dưới 500 triệu có MAE khoảng 46,68 triệu, còn nhóm từ 2 tỷ có MAE khoảng 938,66 triệu. Vì vậy, form ước lượng chỉ dùng **tham khảo**, đặc biệt không phù hợp để quyết định mua bán đối với xe hiếm hoặc xe giá cao.

## RQ1: Tuổi xe và giá rao

OLS với sai số chuẩn HC3 dùng **31.666 tin train** có kilomet qua sàng lọc và hãng đạt ngưỡng tối thiểu. Mô hình bao gồm tuổi, log kilomet, hãng, nhiên liệu, hộp số, kiểu dáng và xuất xứ.

Hệ số tương ứng với mức chênh giá rao ước tính khoảng **−7,43% cho mỗi năm tuổi**; khoảng tin cậy 95% theo mô hình là **[−7,60%; −7,26%]**. Đây là **mối liên hệ có điều kiện trong dữ liệu quan sát**, không phải mức mất giá thực tế theo thời gian của một chiếc xe và không chứng minh tuổi xe gây ra chênh lệch giá.

Đồ thị log của giá trung vị theo tuổi không có độ dốc đều. Kiểm tra thăm dò có điều chỉnh bằng đường gấp khúc tại 5 và 15 năm cho thấy độ dốc 0–5 năm thấp hơn các đoạn sau; MAE 5-fold trên thang log giảm từ 0,2858 xuống 0,2834 so với một đường thẳng. Các mốc được chọn sau khi xem dữ liệu; kết quả chưa đủ để khẳng định một tỷ lệ giảm cố định ở mọi tuổi.

Với HistGradientBoosting gốc, permutation importance trên mẫu 2.000 tin test cho thấy nhóm hãng + dòng và tuổi + kilomet có mức tăng MAE lớn nhất khi xáo trộn. Kiểm tra OLS cũng cho thấy hãng và nhóm tuổi + kilomet có vai trò đáng kể, nhưng các nhóm biến, tập dữ liệu và thước đo không hoàn toàn giống nhau. Độ quan trọng phụ thuộc vào mô hình; tuổi và kilomet tương quan, xáo trộn có thể tạo tổ hợp không thực tế. Không xem thứ hạng là thứ tự nguyên nhân. Chi tiết, khoảng tin cậy theo hãng, biểu đồ và mã tái lập: `reports/BAO_CAO_RQ1.md`.

## Kiểm tra bổ sung

- **220 nhóm, 578 tin** là ứng viên nghi trùng giữa các nguồn theo khóa bảo thủ. Đã rà soát tự động toàn bộ 220 nhóm và đối chiếu thủ công 72 cặp ưu tiên trên các nhóm được phát hiện mở rộng; danh tính xe chưa được xác thực độc lập. Xem `reports/XAC_MINH_72_CAP_TRAIN_TEST.md`.
- Huấn luyện lại mô hình đã chọn sau khi loại 1% giá thấp và 1% cao theo ngưỡng xác định **trên train**; đánh giá thăm dò trên cùng test cho MAE khoảng **166,45 triệu**. Kết quả chính không cắt giá; phép thử này không dùng để chọn lại mô hình.
- Trong phép chia thăm dò theo `first_seen_at`, sau khi loại nhóm nghi trùng giao mốc, mô hình đạt MAE khoảng **99,10 triệu** trên 9.669 tin test. Tập và phân phối khác phép chia chính, thời gian thu thập ngắn, và loại mô hình đã chọn từ phân tích chính; không dùng số này như bảo đảm chất lượng trong tương lai.

## Giới hạn

1. Dữ liệu thu thập từ ba nguồn trong thời gian ngắn, không đại diện toàn bộ thị trường.
2. Giá rao chưa chắc là giá bán thực tế; có thể còn giá sai hoặc chưa được xác minh.
3. Có thể còn nhiều tin của cùng một xe giữa các nguồn; bằng chứng nội dung rao giống nhau chưa xác nhận độc lập danh tính xe.
4. Một số trường thiếu, bao gồm kilomet; cách xử lý thiếu và chọn mẫu có thể ảnh hưởng kết quả.
5. Phân tích OLS và mức quan trọng đặc trưng không chứng minh nhân quả.

Các chỉ số chi tiết, khoảng giá, thông tin phiên bản và hash nằm trong `data/analysis/used-cars-v1-cefc90b244c173b6/modeling/`. Notebook xem kết quả: `notebooks/02_Price_Analysis_Modeling.ipynb`.
