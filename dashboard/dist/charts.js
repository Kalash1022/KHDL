import {escapeHtml as e, histogram, median, mean, quantile, countBy, numericValues, FUEL_LABELS, BODY_LABELS} from './data-utils.js';
const C={navy:'#073563',blue:'#4385b6',red:'#c51e3a',muted:'#687b8c',grid:'#e6edf3',teal:'#16786f'};
const n=new Intl.NumberFormat('vi-VN',{maximumFractionDigits:1});
const fmt=v=>n.format(v);
const fine=v=>new Intl.NumberFormat('vi-VN',{maximumFractionDigits:3}).format(v);
const empty=message=>`<div class="chart-empty"><span>Chưa đủ dữ liệu</span><p>${e(message||'Thử mở rộng bộ lọc để xem biểu đồ.')}</p></div>`;
function svg(body,label,w=620,h=310,attributes=''){return `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="${e(label)}" xmlns="http://www.w3.org/2000/svg" ${attributes}><title>${e(label)}</title>${body}</svg>`;}
let plotSequence=0;
function plotFrame(axesBody,plot,label,{x,y,w,h,maxX,maxY=0,width=620,height=310,kind='number',xOnly=false}){
 const id=`plot-clip-${++plotSequence}`;
 return svg(`${axesBody}<defs><clipPath id="${id}"><rect x="${x}" y="${y}" width="${w}" height="${h}"/></clipPath></defs><g clip-path="url(#${id})"><g data-plot-content>${plot}</g></g>`,label,width,height,
  `data-plot='${JSON.stringify({x,y,w,h,maxX,maxY,kind,xOnly})}'`);
}
function text(x,y,value,anchor='middle',size=14,color=C.muted,extra=''){return `<text x="${x}" y="${y}" text-anchor="${anchor}" fill="${color}" font-family="inherit" font-size="${size}" ${extra}>${e(value)}</text>`;}
function axes({x=62,y=20,w=534,h=228,maxY=1,maxX=1,xLabel='',yLabel='',tickX=fmt,tickY=fmt}){
 let out='';
 for(let i=0;i<=4;i++){const py=y+h-h*i/4;out+=`<line x1="${x}" y1="${py}" x2="${x+w}" y2="${py}" stroke="${C.grid}"/>`+text(x-10,py+5,tickY(maxY*i/4),'end',13,C.muted,`data-y-tick="${i/4}"`);}
 for(let i=0;i<=4;i++)out+=text(x+w*i/4,y+h+24,tickX(maxX*i/4),'middle',13,C.muted,`data-x-tick="${i/4}"`);
 out+=text(x+w/2,y+h+53,xLabel,'middle',14)+text(x,y-4,yLabel,'start',13);
 return out;
}
export function histogramChart(rows,{focus=false}={}){
 const raw=numericValues(rows,'price');if(!raw.length)return empty();
 const threshold=2e9,values=(focus?raw.filter(p=>p<=threshold):raw).map(v=>v/1e9);
 if(!values.length)return empty('Không có tin trong khoảng giá đến 2 tỷ đồng.');
 const bins=histogram(values,25),maxX=Math.max(...bins.map(b=>b.to))*1.03||1,minX=0,maxY=Math.max(...bins.map(b=>b.count),1)*1.12;
 const x=62,y=24,w=534,h=222,sx=v=>x+w*(v-minX)/(maxX-minX),sy=v=>y+h-h*v/maxY;
 const axis=axes({x,y,w,h,maxX,maxY,xLabel:'Giá rao bán (tỷ đồng)',yLabel:'Số tin',tickY:v=>fmt(Math.round(v))});let body='';
 for(const b of bins){const bx=sx(b.from),bw=Math.max(.5,sx(b.to)-bx-1);body+=`<rect x="${bx}" y="${sy(b.count)}" width="${bw}" height="${y+h-sy(b.count)}" fill="${C.blue}" rx="1"><title>${e(`${fine(b.from)}–${fine(b.to)} tỷ: ${b.count} tin`)}</title></rect>`;}
 for(const [v,color,dash] of [[median(values),C.red,''],[mean(values),C.navy,'5 4']])body+=`<line x1="${sx(v)}" x2="${sx(v)}" y1="${y}" y2="${y+h}" stroke="${color}" stroke-width="2" stroke-dasharray="${dash}"/>`;
 return plotFrame(axis,body,`Phân bố giá rao bán của ${values.length} tin; trung vị ${fmt(median(values))} tỷ đồng.`,{x,y,w,h,maxX,maxY,kind:'histogram'});
}
export function barChart(rows,field,{limit=7,labelMap={},color=C.navy,unitLabel='Số tin trong phần đang lọc'}={}){
 const items=countBy(rows,field).slice(0,limit);if(!items.length)return empty();
 const width=560,left=field==='reason'?210:145,right=55,top=16,rowHeight=39,h=Math.max(210,items.length*rowHeight+55),max=Math.max(...items.map(i=>i[1]),1),plotW=width-left-right;
 let body='';items.forEach(([label,count],i)=>{const y=top+i*rowHeight,bw=plotW*count/max;let translated=labelMap[label]||label;translated=translated==='unknown'?'Chưa rõ':translated;
 if(translated.length>23)translated=translated.slice(0,22)+'…';
 body+=text(left-14,y+19,translated,'end',14)+`<rect x="${left}" y="${y}" width="${plotW}" height="27" rx="4" fill="#f1f5f8"/><rect x="${left}" y="${y}" width="${bw}" height="27" rx="4" fill="${i===0?color:C.blue}"><title>${e(`${labelMap[label]||label}: ${count} tin`)}</title></rect>`+text(left+bw+10,y+19,fmt(count),'start',14,C.navy);
 });body+=text(left+plotW/2,h-9,unitLabel,'middle',13);
 return svg(body,`Số tin theo ${field}; ${items.length} nhóm nhiều tin nhất.`,width,h);
}
export function mileageScatterPoints(rows,{includeEstimated=false}={}){
 const points=[];
 for(const row of rows){
  if(typeof row.price!=='number'||!Number.isFinite(row.price))continue;
  const observed=row.mileage_status?row.mileage_for_analysis:row.mileage;
  if(typeof observed==='number'&&Number.isFinite(observed)&&observed>=0)points.push({row,value:observed,estimated:false});
  else if(includeEstimated&&row.mileage_status&&typeof row.mileage_estimated==='number'&&Number.isFinite(row.mileage_estimated)&&row.mileage_estimated>=0)points.push({row,value:row.mileage_estimated,estimated:true});
 }
 return points;
}
export function scatterChart(rows,{field='car_age',includeEstimated=false}={}){
 const points=field==='mileage'?mileageScatterPoints(rows,{includeEstimated}):rows.filter(r=>typeof r[field]==='number'&&Number.isFinite(r[field])&&typeof r.price==='number'&&Number.isFinite(r.price)).map(row=>({row,value:row[field],estimated:false}));if(!points.length)return empty('Không có đủ cặp giá trị cho biểu đồ này.');
 const maxX=Math.max(...points.map(p=>p.value),1)*1.04,maxY=Math.max(...points.map(p=>p.row.price/1e9),1)*1.06;
 const x=62,y=24,w=534,h=222,sx=v=>x+w*v/maxX,sy=v=>y+h-h*v/maxY;
 const label=field==='car_age'?'Tuổi xe tại thời điểm quan sát (năm)':'Quãng đường đã đi (km)';
 let axis=axes({x,y,w,h,maxX,maxY,xLabel:label,yLabel:'Giá rao (tỷ đồng)',tickX:v=>fmt(field==='car_age'?Math.round(v):Math.round(v/1000)*1000)});let body='';
 if(field==='mileage'&&includeEstimated)axis+=`<circle cx="338" cy="10" r="4" fill="${C.teal}"/>`+text(347,14,'Quan sát','start',11)+`<path d="M 445 5 L 450 14 L 440 14 Z" fill="#a65200"/>`+text(455,14,'Ước lượng','start',11);
 for(const point of points){const r=point.row,px=sx(point.value),py=sy(r.price/1e9),description=`${r.brand} ${r.model} · ${fmt(point.value)} ${field==='car_age'?'năm':'km'}${point.estimated?' · ƯỚC LƯỢNG từ trung vị nhóm tương tự':''} · ${fmt(r.price/1e6)} triệu đồng`;
  body+=point.estimated?`<path class="estimated-point" data-row-id="${e(r.observation_id)}" d="M ${px} ${py-5} L ${px+5} ${py+4} L ${px-5} ${py+4} Z" fill="#a65200" fill-opacity=".8" stroke="white" stroke-width=".6"><title>${e(description)}</title></path>`:`<circle class="scatter-point" data-row-id="${e(r.observation_id)}" cx="${px}" cy="${py}" r="3.7" fill="${C.blue}" fill-opacity=".58" stroke="white" stroke-width=".6"><title>${e(description)}</title></circle>`;
 }
 const estimated=points.filter(p=>p.estimated).length;
 return plotFrame(axis,body,`Giá rao bán và ${label.toLowerCase()} của ${points.length} tin${field==='mileage'?`, gồm ${estimated} giá trị ước lượng`:''}.`,{x,y,w,h,maxX,maxY,kind:field});
}
export function boxplotChart(rows,{field='brand'}={}){
 const map=field==='body_type'?BODY_LABELS:field==='fuel'?FUEL_LABELS:{};
 const groups=countBy(rows,field).filter(([k,count])=>count>=5).slice(0,8).map(([name])=>({name,values:rows.filter(r=>String(r[field])===name).map(r=>r.price/1e9).filter(Number.isFinite)})).filter(g=>g.values.length>=5);
 if(!groups.length)return empty('Cần ít nhất một nhóm có 5 tin có giá để so sánh.');
 const x=175,y=20,w=415,rowH=40,h=Math.max(260,groups.length*rowH+72),maxX=Math.max(...groups.flatMap(g=>g.values),1)*1.04,sx=v=>x+w*v/maxX;let body='',axis='';
 for(let i=0;i<=4;i++){const px=x+w*i/4;axis+=`<line x1="${px}" y1="${y}" x2="${px}" y2="${h-49}" stroke="${C.grid}"/>`+text(px,h-27,fmt(maxX*i/4),'middle',13,C.muted,`data-x-tick="${i/4}"`);}
 groups.forEach((g,i)=>{const q1=quantile(g.values,.25),q2=median(g.values),q3=quantile(g.values,.75),iqr=q3-q1,inside=g.values.filter(v=>v>=q1-1.5*iqr&&v<=q3+1.5*iqr),lo=Math.min(...inside),hi=Math.max(...inside),cy=y+i*rowH+19,name=map[g.name]||g.name;
 axis+=text(x-12,cy+4,`${name.length>16?name.slice(0,15)+'…':name} (n=${g.values.length})`,'end',13);
 body+=`<line x1="${sx(lo)}" x2="${sx(hi)}" y1="${cy}" y2="${cy}" stroke="${C.navy}"/><line x1="${sx(lo)}" x2="${sx(lo)}" y1="${cy-7}" y2="${cy+7}" stroke="${C.navy}"/><line x1="${sx(hi)}" x2="${sx(hi)}" y1="${cy-7}" y2="${cy+7}" stroke="${C.navy}"/><rect x="${sx(q1)}" y="${cy-11}" width="${Math.max(2,sx(q3)-sx(q1))}" height="22" fill="#d6e7f4" stroke="${C.blue}"/><line x1="${sx(q2)}" x2="${sx(q2)}" y1="${cy-11}" y2="${cy+11}" stroke="${C.red}" stroke-width="2"><title>${e(`${name}: trung vị ${fmt(q2)} tỷ, Q1 ${fmt(q1)}, Q3 ${fmt(q3)}`)}</title></line>`;
 for(const v of g.values.filter(v=>v<lo||v>hi))body+=`<circle cx="${sx(v)}" cy="${cy}" r="2.8" fill="${C.blue}" fill-opacity=".55"/>`;
 });axis+=text(x+w/2,h-3,'Giá rao bán (tỷ đồng)','middle',14);
 return plotFrame(axis,body,`So sánh giá theo ${field}; chỉ hiển thị tối đa 8 nhóm có ít nhất 5 tin.`,{x,y,w,h:h-49-y,maxX,height:h,xOnly:true});
}
export function reasonsChart(counts){
 const labels={not_used:'Xe mới',duplicate_listing:'Trùng ID tin',seats_out_of_scope:'Ngoài phạm vi số chỗ',seats_unknown:'Thiếu số chỗ',condition_unknown:'Chưa rõ tình trạng',invalid_record:'Bản ghi không hợp lệ'};
 const rows=[];for(const [key,count] of Object.entries(counts||{})){for(let i=0;i<count;i++)rows.push({reason:key});}
 return barChart(rows,'reason',{limit:9,labelMap:labels,color:C.red,unitLabel:'Số quan sát · toàn bộ dataset'});
}
export function missingnessChart(rows){
 const fields=[['seller_type','Loại người bán'],['engine_capacity_l','Dung tích động cơ'],['trim','Phiên bản'],['mileage','Kilomet'],['fuel','Nhiên liệu'],['transmission','Hộp số']];
 const items=fields.map(([k,label])=>({label,count:rows.filter(r=>r[k]===null||r[k]===undefined||r[k]==='').length}));
 if(!rows.length)return empty();let body='';const x=177,w=350;
 for(let i=0;i<items.length;i++){const {label,count}=items[i],y=16+i*36,pct=count/rows.length*100;body+=text(x-12,y+18,label,'end',14)+`<rect x="${x}" y="${y}" width="${w}" height="24" rx="4" fill="#eff3f7"/><rect x="${x}" y="${y}" width="${w*pct/100}" height="24" rx="4" fill="${C.blue}"/>`+text(x+w+12,y+18,`${fmt(pct)}%`,'start',13,C.navy);}
 body+=text(x+w/2,270,'Tỷ lệ ô trống trong phần dữ liệu đang lọc','middle',13);
 return svg(body,'Tỷ lệ ô trống theo trường; dung tích xe điện không áp dụng vẫn là ô trống.',620,290);
}
export {empty as emptyChart};
