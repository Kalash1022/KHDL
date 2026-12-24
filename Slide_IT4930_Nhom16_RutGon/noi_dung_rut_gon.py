# 1. Bìa
c=Canvas(True)
c.text(745,145,1060,55,'BÁO CÁO CUỐI KỲ · IT4930',40,DARK,True,align='center')
c.text(745,235,1060,100,'NHẬP MÔN KHOA HỌC DỮ LIỆU',48,DARK,True,align='center')
c.text(735,375,1080,160,'PHÂN TÍCH VÀ DỰ ĐOÁN\nGIÁ RAO Ô TÔ CŨ',60,RED,True,align='center')
c.text(745,590,1060,60,'NHÓM 16',42,DARK,True,align='center')
c.text(745,675,1060,180,'Lê Quang Lợi  ·  20235767\nNgô Thanh Thảo  ·  20235837\nNguyễn Thị Khánh Vân  ·  20235869',32,DARK,align='center',line=1.4)
c.save(1)

# 2. Bài toán và dữ liệu
c=Canvas();c.header('1. Bài toán và dữ liệu',2)
c.text(110,165,1650,60,'Phân tích và ước tính giá rao ô tô cũ',46,DARK,True)
box(c,110,270,770,230,'RQ1 · Phân tích','Tuổi và quãng đường liên hệ với giá rao như thế nào?')
box(c,975,270,835,230,'RQ2 · Dự đoán','Mô hình dự đoán tốt đến đâu so với baseline?')
c.rect(110,570,1700,190,PALE)
c.text(150,590,600,90,'48.607 tin',64,RED,True)
c.text(735,595,1020,110,'Bonbanh · Chợ Tốt · Oto.com.vn\nTập chính đã rà soát giá',35,DARK,line=1.35)
c.save(2)

# 3. Xử lý và chia tập
c=Canvas();c.header('2. Xử lý và đánh giá',3)
c.text(115,155,1700,60,'Làm sạch trước khi phân tích',44,DARK,True)
box(c,115,245,520,195,'Chuẩn hóa','Giá, năm, hãng và dòng xe.')
box(c,700,245,520,195,'Rà soát','Tin trùng và giá bất thường.')
box(c,1285,245,520,195,'Kilomet','Gắn cờ và xử lý dữ liệu thiếu.')
c.text(115,510,1700,50,'Chia theo nhóm tin nghi trùng',40,DARK,True)
c.rect(115,590,790,150,PALE);c.text(150,610,700,55,'38.879 train',46,RED,True);c.text(150,680,700,45,'So sánh bằng 5 fold validation',30,DARK)
c.rect(1015,590,790,150,PALE);c.text(1050,610,700,55,'9.728 test',46,RED,True);c.text(1050,680,700,45,'Đã xem · kết quả thăm dò',30,DARK)
c.save(3)

# 4. Phân bố dữ liệu
c=Canvas();c.header('3. Phân bố dữ liệu',4)
c.text(110,155,1700,60,'Khám phá 48.607 tin đã rà soát',44,DARK,True)
c.text(110,245,810,55,'Số tin theo nguồn',36,DARK,True)
c.text(1005,245,805,55,'Giá rao đến 2 tỷ · 45.068 tin',34,DARK,True)
c.picture(AS/'nguon_tin.png',75,320,835,450)
c.picture(AS/'phan_bo_gia.png',1000,320,835,450)
c.save(4)

# 4. EDA và RQ1
c=Canvas();c.header('4. Giá rao và tuổi xe',5)
c.text(110,175,790,60,'Giá rao trung vị',40,DARK,True)
c.text(110,255,790,95,'490 triệu',70,RED,True)
c.text(110,425,790,60,'Liên hệ theo tuổi · OLS',40,DARK,True)
c.text(110,505,790,100,'−7,48% / năm',70,RED,True)
c.text(110,655,760,105,'Ước tính có điều kiện trên 31.604 tin train.',33,DARK)
c.picture(AS/'pdp_tuoi.png',910,205,875,445)
c.text(960,675,800,60,'PDP HGB trên train · mô tả mô hình',29,GRAY,align='center')
c.save(5)

# 5. Validation
c=Canvas();c.header('5. So sánh mô hình',6)
c.picture(AS/'cv_mae.png',95,160,1080,680)
c.rect(1220,245,585,245,PALE)
c.text(1260,275,500,55,'MAE VALIDATION · 5 FOLD',31,GRAY,True)
c.text(1260,340,500,85,'156,06 triệu',55,RED,True)
c.text(1260,425,500,55,'HGB không km',33,DARK)
c.text(1220,585,590,130,'Thấp nhất trong sáu cấu hình đã xét.',36,DARK)
c.save(6)

# 6. Test và H2
c=Canvas();c.header('6. Kết quả trên test đã xem',7)
c.text(115,170,1700,60,'MAPE · HGB không km so với baseline',44,DARK,True)
card(c,145,285,720,265,'BASELINE','34,31%','sai số tương đối trung bình')
card(c,1050,285,720,265,'HGB KHÔNG KM','20,08%','sai số tương đối trung bình')
c.text(900,365,110,80,'→',60,RED,True,align='center')
c.rect(145,650,1625,125,PALE)
c.text(185,675,1540,80,'Giảm khoảng 14,2 điểm phần trăm · vượt ngưỡng H2',38,RED,True,valign='middle')
c.save(7)

# 7. Dashboard
c=Canvas();c.header('7. Dashboard của đồ án',8)
c.picture(AS/'dashboard_ketqua_crop.png',90,190,1180,560)
c.text(1330,235,480,280,'Xem dữ liệu\n\nKhám phá EDA\n\nSo sánh mô hình',38,DARK,True,line=1.17)
c.save(8)

# 8. Kết luận
c=Canvas();c.header('8. Kết luận',9)
box(c,115,255,790,370,'RQ1 · OLS (liên hệ có điều kiện)','Tuổi +1 năm: giá rao thấp hơn khoảng 7,48%.\nTừ 60.000 lên 66.000 km: thấp hơn khoảng 0,18%.')
box(c,1015,255,790,370,'RQ2 · Dự đoán','HGB không km: MAPE 20,08%; baseline: 34,31% trên test đã xem.')
c.save(9)

ppt=BASE/'SLIDE_KHDL_NHOM16_RUT_GON.pptx';prs.save(ppt)
images=[Image.open(OUT/f'slide_{i:02d}.png').convert('RGB') for i in range(1,10)]
images[0].save(BASE/'SLIDE_KHDL_NHOM16.pdf',save_all=True,append_images=images[1:],resolution=144.0)
print('DONE',len(prs.slides),ppt)
