"""Build editable PPTX and matching PDF from one slide specification.

Only uses the project's Python environment and a local, pre-existing PPTX package
for its theme and masters. Slide content and data are generated here.
"""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape
import re

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from PIL import Image

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / 'SLIDE_BAO_CAO_CUOI_KY_NHOM_16.pptx'
PPTX = HERE / 'SLIDE_BAO_CAO_CUOI_KY_NHOM_16.pptx'
PDF = HERE / 'SLIDE_BAO_CAO_CUOI_KY_NHOM_16.pdf'
W, H = 13.333333, 7.5
RED, DARK, MUTED, LIGHT = 'BC1930', '172A41', '566778', 'F6F0F1'

# Lines are laid out explicitly, so the PDF and editable PPTX stay in sync.
SLIDES = [
 dict(cover=True, title='PHÂN TÍCH CÁC YẾU TỐ LIÊN HỆ VÀ\nDỰ ĐOÁN GIÁ RAO Ô TÔ CŨ',
      lines=['BÁO CÁO CUỐI KỲ', 'IT4930 · NHẬP MÔN KHOA HỌC DỮ LIỆU', 'Nhóm 16  |  Tháng 12/2026']),
 dict(title='Thành viên nhóm 16', lines=[
      'Lê Quang Lợi                         20235767',
      'Ngô Thanh Thảo                      20235837',
      'Nguyễn Thị Khánh Vân             20235869'],
      note='Đề tài: Phân tích và dự đoán giá rao ô tô cũ'),
 dict(title='Bài toán và câu hỏi nghiên cứu', lines=[
      'Đối tượng: tin rao ô tô cũ từ ba nền tảng.',
      'RQ1  ·  Tuổi và đặc điểm xe liên hệ với giá ra sao?',
      'RQ2  ·  Mô hình dự đoán giá so với trung vị nhóm?',
      'H2  ·  MAPE thấp hơn baseline ít nhất 5 điểm %.',
      'Giá nghiên cứu là giá rao, không phải giá giao dịch.'],
      note='Không suy luận nhân quả hoặc dự báo giá tương lai.'),
 dict(title='Từ dữ liệu thô đến tập nghiên cứu', lines=[
      '64.501 quan sát đầu vào',
      '→ Chuẩn hóa, lọc điều kiện, xử lý trùng cùng nguồn',
      '48.664 tin trong dataset gốc',
      '→ Tạm loại 57 tin đã đối chiếu về giá',
      '48.607 tin trong phạm vi báo cáo chính'],
      note='Giữ dataset gốc và bằng chứng loại để truy vết; chưa khẳng định sạch hoàn toàn.'),
 dict(title='Dữ liệu: nguồn và phân bố giá', figure='nguon_va_gia', lines=[
      '48.607 tin sau rà soát giá',
      'Bonbanh: 22.142 tin',
      'Chợ Tốt: 20.227 tin',
      'Oto.com.vn: 6.238 tin',
      'Giá rao trung vị: 490 triệu đồng'],
      note='Biểu đồ giá chỉ vẽ 0–2 tỷ; 3.539 tin có giá trên 2 tỷ.'),
 dict(title='Xử lý kilomet thiếu hoặc bất thường', figure='kilomet', lines=[
      '40.865 tin: km đủ điều kiện',
      '7.742 tin: km chưa đủ điều kiện',
      'Giữ số gốc và lý do để rà soát.',
      'EDA: 2.827 giá trị trung vị nhóm',
      'được đánh dấu là ước lượng.',
      'HGB trung vị: điền từ train + cờ thiếu.',
      'HGB NaN: giữ nguyên km thiếu.'],
      note='Ước lượng EDA được tạo trước bước lọc 57 tin; không dùng để huấn luyện.'),
 dict(title='Khám phá: giá theo tuổi xe', figure='gia_theo_tuoi', lines=[
      'Tuổi xe trung vị: 6 năm.',
      'Nhìn chung giá trung vị thấp hơn',
      'ở các nhóm xe nhiều tuổi hơn.',
      'Mỗi nhóm có thể khác về hãng,',
      'dòng, cấu hình và tình trạng.'],
      note='Mô tả cắt ngang trên toàn tập; không phải đường mất giá của một xe.'),
 dict(title='Thiết kế đánh giá và chống rò rỉ', lines=[
      '38.879 tin train  |  9.728 tin test',
      '5 GroupKFold trên train; giữ nhóm nghi trùng cùng phía.',
      'Trung vị và biến đổi được học trong từng fold train.',
      'Test và bằng chứng nhóm đã được xem trước.',
      'Kết quả test hiện tại chỉ mang tính thăm dò.'],
      note='Vẫn có thể còn tin nghi trùng chưa được nhận diện.'),
 dict(title='RQ1: liên hệ giữa tuổi xe và giá rao', lines=[
      'OLS trên 31.604 tin train có km đủ điều kiện.',
      'Thêm một năm tuổi: giá liên hệ thấp hơn 7,48%.',
      'Khoảng tin cậy HC3 95%: từ −7,65% đến −7,31%.',
      'Tăng 10% km từ mốc 60.000 km: liên hệ −0,179%.',
      'Có điều chỉnh một số đặc điểm; chưa đủ để suy luận nhân quả.',
      'Thử nghiệm cũ 48.664: hãng + dòng và tuổi + km nổi bật.'],
      note='Hệ số kilomet có KTC 95% từ −0,241% đến −0,117%; OLS chưa kiểm soát đầy đủ phiên bản và tình trạng.'),
 dict(title='RQ1: PDP trên hai mô hình HGB', figure='pdp_hgb_48607', lines=[
      'PDP tính trên tập chính 48.607 tin.',
      'Theo tuổi: nền 38.879 tin train.',
      'Theo km: 32.635 tin có km quan sát.',
      'Hai cách xử lý km cho đường gần nhau.',
      'Giá là trung bình dự đoán của mô hình.',
      'Không chứng minh tác động nhân quả.'],
      note='Lưới phân vị 5–95%; thay một biến có thể tạo cấu hình xe ít thực tế.'),
 dict(title='RQ2: so sánh 5 fold trên train', figure='mae_5fold', lines=[
      'MAE trung bình · triệu đồng',
      'Trung vị nhóm: 183,73',
      'Ridge: 185,82',
      'HGB trung vị: 156,88',
      'HGB giữ NaN: 157,05',
      'XGBoost: 165,77',
      'Baseline có MdAPE thấp nhất.'],
      note='Trong phép thử bổ sung, HGB không dùng km đạt MAE CV 156,06 triệu.'),
 dict(title='RQ2: kết quả trên test đã xem', table=True,
      headers=['Phương pháp', 'MAE', 'RMSE', 'MAPE', 'MdAPE'],
      rows=[['Trung vị nhóm','162,34','549,12','34,31%','8,70%'],
            ['Ridge','180,52','560,78','23,77%','12,57%'],
            ['HGB trung vị','152,82','497,72','19,81%','10,59%'],
            ['HGB giữ NaN','153,24','488,56','19,81%','10,64%'],
            ['XGBoost','162,04','475,32','21,12%','12,00%']],
      note='MAE, RMSE: triệu đồng. Test gồm 9.728 tin và đã được xem trong quá trình phát triển.'),
 dict(title='H2 và sai số theo khoảng giá', figure='sai_so_theo_gia', lines=[
      'MAPE HGB thấp hơn baseline',
      '14,50 điểm % trên test đã xem.',
      'Vượt ngưỡng H2 đề xuất 5 điểm %,',
      'nhưng chưa xác nhận độc lập.',
      'Ở giá từ 1 tỷ, HGB có MAE cao',
      'hơn baseline trong phép thử này.'],
      note='MAE: sai số tuyệt đối trung bình; MAPE: sai số tương đối trung bình.'),
 dict(title='Dashboard và cách sử dụng kết quả', lines=[
      'Khám phá tin, bộ lọc, biểu đồ và chất lượng dữ liệu.',
      'Bật “Tạm loại các tin giá đã rà soát” để xem 48.607 tin.',
      'Kết quả cũ 48.664 tin được ghi riêng theo phạm vi.',
      'Xem so sánh mô hình và tham khảo giá rao dự đoán.',
      'Chọn HGB trung vị, HGB NaN, Ridge, XGB hoặc baseline.',
      'Kilomet trung vị trong EDA được đánh dấu ước lượng.'],
      note='Dự đoán là giá rao tham khảo tại bối cảnh dữ liệu, không phải giá tương lai.'),
 dict(title='Kết luận và hạn chế', lines=[
      'Đã hoàn thiện luồng dữ liệu → EDA → mô hình → dashboard.',
      'Tuổi xe có liên hệ âm với giá trong mẫu OLS.',
      'HGB trung vị và NaN cho kết quả gần nhau.',
      'Tin nghi trùng, thiếu km và sai lệch chọn mẫu còn tồn tại.',
      'Cần đánh giá H2 trên dữ liệu mới, độc lập theo thời gian.'],
      note='Không xem kết quả là quan hệ nhân quả hay giá giao dịch thực tế.'),
 dict(title='Xin cảm ơn!', lines=[
      'Nhóm 16  ·  Nhập môn Khoa học dữ liệu',
      'Câu hỏi và trao đổi'], note=''),
]

def emu(v): return str(round(v * 914400))
def col(c): return '#' + c

def pic(shape_id, name, rid, x, y, w, h):
    return (f'<p:pic><p:nvPicPr><p:cNvPr id="{shape_id}" name="{escape(name)}"/>'
      '<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>'
      f'<p:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
      f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
      '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>')

def textbox(shape_id, x, y, w, h, text, size=22, color=DARK, bold=False):
    # One native shape per line means all presentation text is editable.
    paragraphs = ''.join(f'<a:p><a:r><a:rPr lang="vi-VN" sz="{int(size*100)}" b="{int(bold)}">'
      f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill><a:latin typeface="Arial"/>'
      f'</a:rPr><a:t xml:space="preserve">{escape(line)}</a:t></a:r>'
      '<a:endParaRPr lang="vi-VN"/></a:p>' for line in text.split('\n'))
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{shape_id}" name="Text {shape_id}"/>'
      '<p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr>'
      f'<a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
      '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/><a:ln><a:noFill/></a:ln>'
      '</p:spPr><p:txBody><a:bodyPr wrap="square" lIns="0" rIns="0" tIns="0" bIns="0"/>'
      f'<a:lstStyle/>{paragraphs}</p:txBody></p:sp>')

def make_objects(s):
    # Object format: (kind, x, y, w, h, content, font-size, colour, bold).
    out=[]
    def txt(x,y,w,h,t,sz=22,c=DARK,b=False): out.append(('text',x,y,w,h,t,sz,c,b))
    def img(x,y,w,h,f): out.append(('img',x,y,w,h,f,0,'',False))
    if s.get('cover'):
        txt(5.15,1.55,7.4,.42,s['lines'][0],19,RED,True)
        txt(5.15,2.17,7.55,1.7,s['title'],25,DARK,True)
        txt(5.15,4.32,7.4,.55,s['lines'][1],16,MUTED,False)
        txt(5.15,5.2,7.4,.42,s['lines'][2],17,DARK,True)
        return out
    txt(.48,.12,12.3,.55,s['title'],23,'FFFFFF',True)
    if s.get('table'):
        xs=[.65,5.25,7.1,8.95,10.85]
        widths=[4.45,1.6,1.6,1.7,1.8]
        for x,w,cell in zip(xs,widths,s['headers']): txt(x,1.48,w,.38,cell,17,RED,True)
        for row_i,row in enumerate(s['rows']):
            for x,w,cell in zip(xs,widths,row):
                txt(x,2.18+row_i*.72,w,.42,cell,17,DARK,False)
        txt(.65,5.55,11.8,.38,'MdAPE: trung vị sai số tuyệt đối theo tỷ lệ.',16,MUTED)
    elif s.get('figure'):
        for i,line in enumerate(s['lines']): txt(.65,1.36+i*.55,5.15,.48,line,18,DARK,i==0)
        img(5.75,1.27,7.05,4.70,'figures/'+s['figure']+'.png')
    else:
        lines=s.get('lines',[])
        for i,line in enumerate(lines):
            txt(.8,1.53+i*.76,11.85,.58,line,21,DARK,i==0)
    if s.get('note'): txt(.66,6.48,11.95,.38,s['note'],11,MUTED)
    return out

def powerpoint():
    relns='http://schemas.openxmlformats.org/package/2006/relationships'
    pns='http://schemas.openxmlformats.org/presentationml/2006/main'
    rns='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    cns='http://schemas.openxmlformats.org/package/2006/content-types'
    ET.register_namespace('',relns)
    with ZipFile(TEMPLATE) as src:
        files={n:src.read(n) for n in src.namelist() if not re.fullmatch(r'ppt/(?:slides/(?:_rels/)?slide|notesSlides/(?:_rels/)?notesSlide)\d+\.xml(?:\.rels)?',n)}
    pres=ET.fromstring(files['ppt/presentation.xml']); lst=pres.find(f'{{{pns}}}sldIdLst'); lst.clear()
    rel=ET.fromstring(files['ppt/_rels/presentation.xml.rels'])
    for node in list(rel):
        if node.get('Type','').endswith('/slide'): rel.remove(node)
    ct=ET.fromstring(files['[Content_Types].xml'])
    for node in list(ct):
        if re.fullmatch(r'/ppt/(?:slides/slide|notesSlides/notesSlide)\d+\.xml', node.get('PartName','')): ct.remove(node)
    for k,s in enumerate(SLIDES,1):
        rid='rId'+str(100+k)
        ET.SubElement(lst,f'{{{pns}}}sldId',{'id':str(255+k),f'{{{rns}}}id':rid})
        ET.SubElement(rel,f'{{{relns}}}Relationship',{'Id':rid,'Type':rns+'/slide','Target':f'slides/slide{k}.xml'})
        ET.SubElement(ct,f'{{{cns}}}Override',{'PartName':f'/ppt/slides/slide{k}.xml','ContentType':'application/vnd.openxmlformats-officedocument.presentationml.slide+xml'})
        objects=make_objects(s); bg='cover_hust.png' if s.get('cover') else 'content_hust.png'
        shapes=[pic(2,'HUST background','rId2',0,0,W,H)]; slide_rels=[('rId1',rns+'/slideLayout','../slideLayouts/slideLayout1.xml'),('rId2',rns+'/image','../media/'+bg)]
        for j,(kind,x,y,w,h,val,sz,c,b) in enumerate(objects,3):
            if kind=='text': shapes.append(textbox(j,x,y,w,h,val,sz,c,b))
            else:
                imgname='khdl_'+Path(val).name; imgid='rId'+str(j)
                slide_rels.append((imgid,rns+'/image','../media/'+imgname))
                files['ppt/media/'+imgname]=(HERE/val).read_bytes()
                shapes.append(pic(j,'Biểu đồ '+val,imgid,x,y,w,h))
        xml=('<p:sld xmlns:p="'+pns+'" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="'+rns+'">'
             '<p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
             '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
             +''.join(shapes)+'</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>')
        files[f'ppt/slides/slide{k}.xml']=xml.encode('utf-8')
        root=ET.Element(f'{{{relns}}}Relationships')
        for rid,typ,target in slide_rels: ET.SubElement(root,f'{{{relns}}}Relationship',{'Id':rid,'Type':typ,'Target':target})
        files[f'ppt/slides/_rels/slide{k}.xml.rels']=ET.tostring(root,encoding='utf-8',xml_declaration=True)
    for source,target in [('image7.png','cover_hust.png'),('image3.png','content_hust.png')]:
        # The source is 8000 px wide. 1600 px preserves legibility and reduces size.
        from io import BytesIO
        im=Image.open(HERE/'assets'/source); im.thumbnail((1600,900),Image.Resampling.LANCZOS)
        buf=BytesIO(); im.save(buf,format='PNG',optimize=True); files['ppt/media/'+target]=buf.getvalue()
    files['ppt/presentation.xml']=ET.tostring(pres,encoding='utf-8',xml_declaration=True)
    files['ppt/_rels/presentation.xml.rels']=ET.tostring(rel,encoding='utf-8',xml_declaration=True)
    files['[Content_Types].xml']=ET.tostring(ct,encoding='utf-8',xml_declaration=True)
    # Remove stale title, author and old slide inventory from the reused template.
    cp='http://schemas.openxmlformats.org/package/2006/metadata/core-properties'
    dc='http://purl.org/dc/elements/1.1/'
    core=ET.fromstring(files['docProps/core.xml'])
    for tag,value in [(f'{{{dc}}}title','Báo cáo cuối kỳ Khoa học dữ liệu - Nhóm 16'),
                      (f'{{{dc}}}creator','Nhóm 16'),(f'{{{cp}}}lastModifiedBy','Nhóm 16'),
                      (f'{{{dc}}}language','vi-VN')]:
        node=core.find(tag)
        if node is not None: node.text=value
    files['docProps/core.xml']=ET.tostring(core,encoding='utf-8',xml_declaration=True)
    ep='http://schemas.openxmlformats.org/officeDocument/2006/extended-properties'
    app=ET.fromstring(files['docProps/app.xml'])
    for tag,value in [('Slides',str(len(SLIDES))),('Notes','0'),('Words','0'),('Paragraphs','0')]:
        node=app.find(f'{{{ep}}}{tag}')
        if node is not None: node.text=value
    for tag in ('HeadingPairs','TitlesOfParts'):
        node=app.find(f'{{{ep}}}{tag}')
        if node is not None: app.remove(node)
    files['docProps/app.xml']=ET.tostring(app,encoding='utf-8',xml_declaration=True)
    with ZipFile(PPTX,'w',ZIP_DEFLATED) as out:
        for name,data in files.items(): out.writestr(name,data)

def pdf():
    plt.rcParams['font.family']='Arial'
    with PdfPages(PDF, metadata={'Title':'Báo cáo cuối kỳ Khoa học dữ liệu - Nhóm 16','Author':'Nhóm 16'}) as out:
        bg_cover=Image.open(HERE/'assets'/'image7.png'); bg_cover.thumbnail((1600,900),Image.Resampling.LANCZOS)
        bg_content=Image.open(HERE/'assets'/'image3.png'); bg_content.thumbnail((1600,900),Image.Resampling.LANCZOS)
        for s in SLIDES:
            fig=plt.figure(figsize=(W,H),facecolor='white'); ax=fig.add_axes([0,0,1,1]); ax.set_xlim(0,W); ax.set_ylim(H,0); ax.axis('off')
            ax.imshow(bg_cover if s.get('cover') else bg_content,extent=[0,W,H,0],aspect='auto')
            for kind,x,y,w,h,val,sz,c,b in make_objects(s):
                if kind=='img': ax.imshow(Image.open(HERE/val),extent=[x,x+w,y+h,y],aspect='auto')
                else: ax.text(x,y,val,ha='left',va='top',fontsize=sz,color=col(c),fontweight='bold' if b else 'normal',linespacing=1.3)
            out.savefig(fig); plt.close(fig)

if __name__=='__main__':
    powerpoint(); pdf()
    print(f'Created {len(SLIDES)} slides: {PPTX.name}, {PDF.name}')
