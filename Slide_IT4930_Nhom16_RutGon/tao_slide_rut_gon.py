"""Tạo PowerPoint chỉnh sửa được và bản PDF xem nhanh từ cùng bố cục.
Các biểu đồ đọc kết quả đã lưu; không chạy lại thí nghiệm.
"""
from pathlib import Path
import sys, os, math
sys.path.insert(0, r'D:\DATA\.local-backup\pptx_support')
BASE=Path(__file__).resolve().parent
AS=BASE/'assets'; OUT=BASE/'preview'
OUT.mkdir(parents=True, exist_ok=True)
os.environ.setdefault('MPLCONFIGDIR', str(BASE/'mpl-cache'))
from PIL import Image, ImageDraw, ImageFont, ImageOps
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

W,H=1920,1080
RED='#b4121b'; DARK='#252525'; GRAY='#5b6470'; PALE='#fbefef'; BLUE='#315b78'; WHITE='#ffffff'; LINE='#e4e8ed'
ARIAL=r'C:\Windows\Fonts\arial.ttf'; BOLD=r'C:\Windows\Fonts\arialbd.ttf'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':16,'axes.spines.top':False,'axes.spines.right':False,'savefig.facecolor':'white'})

def fmt(x): return ('%.2f'%x).replace('.',',')
cv=pd.read_csv(AS/'cv_trung_binh_do_lech_chuan.csv').set_index('model')
order=['hgb_no_mileage','hist_gradient_boosting','hgb_nan','xgboost','baseline','ridge']
labels=['HGB không km','HGB trung vị','HGB giữ NaN','XGBoost','Baseline','Ridge']
values=[float(cv.loc[k,'mae_million_vnd_mean']) for k in order]
fig,ax=plt.subplots(figsize=(8.4,4.4),dpi=170)
y=np.arange(len(order)); bars=ax.barh(y,values,color=[RED,'#c86468','#d39799','#678499','#98a5af','#b3bcc3'],height=.60)
ax.set_yticks(y,labels);ax.invert_yaxis();ax.set_xlim(0,215);ax.set_xlabel('MAE validation (triệu đồng)');ax.grid(axis='x',alpha=.15);ax.set_axisbelow(True)
for bar,v in zip(bars,values): ax.text(v+2,bar.get_y()+bar.get_height()/2,fmt(v),va='center',fontsize=14,color=DARK)
fig.tight_layout();fig.savefig(AS/'cv_mae.png',bbox_inches='tight');plt.close(fig)

sources=pd.read_csv(AS/'thieu_km_nguon_tuoi.csv');sources=sources[sources.dimension=='source']
source_labels={'bonbanh':'Bonbanh','chotot':'Chợ Tốt','oto':'Oto.com.vn'}
fig,ax=plt.subplots(figsize=(8.0,4.2),dpi=170)
vals=sources.n.to_numpy(); cats=[source_labels[x] for x in sources['group']];bars=ax.barh(cats,vals,color=[RED,BLUE,'#c89b3c'],height=.55);ax.invert_yaxis();ax.set_xlim(0,26500);ax.set_xlabel('Số tin rao');ax.grid(axis='x',alpha=.15);ax.set_axisbelow(True)
for b,v in zip(bars,vals): ax.text(v+450,b.get_y()+b.get_height()/2,f'{v:,}'.replace(',','.'),va='center',fontsize=15)
fig.tight_layout();fig.savefig(AS/'nguon_tin.png',bbox_inches='tight');plt.close(fig)

# Phân bố giá của tập chính; dữ liệu tổng hợp từ observations.csv đã đối chiếu manifest.
pricebins=pd.read_csv(AS/'phan_bo_gia.csv')
fig,ax=plt.subplots(figsize=(8.0,4.2),dpi=170)
centres=(pricebins.gia_tu_trieu+pricebins.gia_den_trieu)/2
ax.bar(centres,pricebins.so_tin,width=48,color=BLUE)
ax.axvline(490,color=RED,lw=2.5,label='Trung vị toàn bộ: 490 triệu')
ax.set_xlim(0,2000);ax.set_xlabel('Giá rao (triệu đồng)');ax.set_ylabel('Số tin rao')
ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True);ax.legend(frameon=False,fontsize=14)
fig.tight_layout();fig.savefig(AS/'phan_bo_gia.png',bbox_inches='tight');plt.close(fig)

pdp=pd.read_csv(AS/'pdp_48607.csv'); d=pdp[(pdp.feature=='car_age')&(pdp.model=='Trung vị + cờ thiếu')].sort_values('value')
fig,ax=plt.subplots(figsize=(7.2,3.6),dpi=170);ax.plot(d.value,d.mean_price_vnd/1e6,color=RED,lw=3,marker='o',markersize=6)
ax.set_xlabel('Tuổi xe (năm)');ax.set_ylabel('Giá dự đoán TB (triệu đồng)');ax.grid(alpha=.18);fig.tight_layout();fig.savefig(AS/'pdp_tuoi.png',bbox_inches='tight');plt.close(fig)

# Resize template backgrounds to slide resolution; retain original source file too.
for src,dst in [('image3.png','nen.png'),('image7.png','bia.png')]:
    im=Image.open(AS/src).convert('RGB');im.resize((W,H),Image.Resampling.LANCZOS).save(AS/dst,optimize=True)

prs=Presentation();prs.slide_width=Inches(13.333333);prs.slide_height=Inches(7.5)
blank=prs.slide_layouts[6]

def emu(px): return int(prs.slide_width*px/W)
def rgb(s): return RGBColor.from_string(s.lstrip('#').upper())
def pilfont(sz,bold=False): return ImageFont.truetype(BOLD if bold else ARIAL,sz)
def linebreak(text, font, width, draw):
    out=[]
    for para in text.split('\n'):
        if not para: out.append(''); continue
        row=''
        for word in para.split(' '):
            candidate=(row+' '+word).strip()
            if row and draw.textlength(candidate,font=font)>width:
                out.append(row);row=word
            else: row=candidate
        out.append(row)
    return out

class Canvas:
 def __init__(self,cover=False):
    self.slide=prs.slides.add_slide(blank);self.img=Image.open(AS/('bia.png' if cover else 'nen.png')).convert('RGB').copy();self.draw=ImageDraw.Draw(self.img)
    self.slide.shapes.add_picture(str(AS/('bia.png' if cover else 'nen.png')),0,0,width=prs.slide_width,height=prs.slide_height)
 def rect(self,x,y,w,h,fill=PALE,outline=None,r=18):
    shape=self.slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,emu(x),emu(y),emu(w),emu(h));shape.fill.solid();shape.fill.fore_color.rgb=rgb(fill)
    if outline: shape.line.color.rgb=rgb(outline)
    else: shape.line.fill.background()
    self.draw.rounded_rectangle((x,y,x+w,y+h),radius=r,fill=fill,outline=outline,width=2)
 def text(self,x,y,w,h,text,size=36,color=DARK,bold=False,align='left',valign='top',line=1.22):
    font=pilfont(size,bold); rows=linebreak(text,font,w,self.draw); spacing=int(size*line)
    total=spacing*len(rows); yy=y+((h-total)//2 if valign=='middle' else 0)
    if total>h+8: raise ValueError(f'Text overflows {text!r}: {total}>{h}')
    for row in rows:
        tw=self.draw.textlength(row,font=font);xx=x if align=='left' else x+(w-tw)/2 if align=='center' else x+w-tw
        self.draw.text((xx,yy),row,font=font,fill=color,stroke_width=0); yy+=spacing
    sh=self.slide.shapes.add_textbox(emu(x),emu(y),emu(w),emu(h));tf=sh.text_frame;tf.clear();tf.word_wrap=False;tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0
    tf.vertical_anchor=MSO_ANCHOR.MIDDLE if valign=='middle' else MSO_ANCHOR.TOP
    for i,row in enumerate(rows):
        p=tf.paragraphs[0] if i==0 else tf.add_paragraph();p.text=row;p.alignment={'left':PP_ALIGN.LEFT,'center':PP_ALIGN.CENTER,'right':PP_ALIGN.RIGHT}[align]
        p.font.name='Arial';p.font.size=Pt(size/2);p.font.bold=bold;p.font.color.rgb=rgb(color);p.space_before=Pt(0);p.space_after=Pt(0);p.line_spacing=Pt(spacing/2)
 def picture(self,path,x,y,w,h):
    im=Image.open(path).convert('RGB');im.thumbnail((w,h),Image.Resampling.LANCZOS);xx=int(x+(w-im.width)/2);yy=int(y+(h-im.height)/2)
    self.img.paste(im,(xx,yy));self.slide.shapes.add_picture(str(path),emu(xx),emu(yy),width=emu(im.width),height=emu(im.height))
 def header(self,title,index):
    self.text(90,18,1700,90,title,56,WHITE,True,valign='middle')
    self.text(1760,975,90,40,f'{index}/9',26,GRAY,align='right')
 def save(self,index): self.img.save(OUT/f'slide_{index:02d}.png',optimize=True)

def card(c,x,y,w,h,kicker,value,subtitle):
 c.rect(x,y,w,h,PALE);c.text(x+25,y+20,w-50,45,kicker,28,GRAY,True);c.text(x+25,y+70,w-50,85,value,61,RED,True);c.text(x+25,y+162,w-50,h-170,subtitle,29,DARK)

def box(c,x,y,w,h,title,body,accent=RED):
 c.rect(x,y,w,h,'#f6f7f9');c.text(x+28,y+22,w-56,52,title,36,accent,True);c.text(x+28,y+85,w-56,h-100,body,32,DARK)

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
