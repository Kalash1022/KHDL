import {escapeHtml as e,median} from './data-utils.js';

export const RESEARCH_DATASET = 'used-cars-v1-cefc90b244c173b6';
export const TREND_MIN_N = 20;
export const TREND_COLORS = ['#1769a2','#d26a22','#278456'];
export const AGE_BINS = ['0–2','3–5','6–8','9–12','13–20','21+'];
export const KM_BINS = ['≤30','30–60','60–100','100–150','150–300','300+'];
const fmt = new Intl.NumberFormat('vi-VN',{maximumFractionDigits:1});
const number = value => fmt.format(value);
export const vehicleKey = row => JSON.stringify([row.brand,row.model]);

export async function verifyResearchCohort(cohort,dataset) {
 if (!cohort || cohort.schema_version !== 1 || cohort.dataset_id !== dataset.id ||
     cohort.dataset_sha256 !== dataset.manifest?.artifacts?.['observations.csv'] ||
     cohort.source_rows !== dataset.rows.length ||
     !Number.isSafeInteger(cohort.train_rows) ||
     !globalThis.crypto?.subtle) throw new Error('Không thể xác minh tập train của báo cáo.');
 const ids = dataset.rows.map(row => row.observation_id);
 if(ids.some(id => typeof id !== 'string' || !id) || new Set(ids).size !== ids.length)
  throw new Error('ID quan sát trong dataset không hợp lệ.');
 const bytes = new TextEncoder().encode(ids.join('\n'));
 const digest = await crypto.subtle.digest('SHA-256',bytes);
 const hash = [...new Uint8Array(digest)].map(b=>b.toString(16).padStart(2,'0')).join('');
 if(hash !== cohort.row_order_sha256) throw new Error('Thứ tự tin không khớp tập train đã lưu.');
 let raw;
 try {raw = atob(cohort.membership_bits_base64);} catch {throw new Error('Dữ liệu tập train không hợp lệ.');}
 if(raw.length !== Math.ceil(ids.length/8)) throw new Error('Kích thước tập train không hợp lệ.');
 const membershipBytes=Uint8Array.from(raw,char=>char.charCodeAt(0));
 const membershipDigest=await crypto.subtle.digest('SHA-256',membershipBytes);
 const membershipHash=[...new Uint8Array(membershipDigest)].map(b=>b.toString(16).padStart(2,'0')).join('');
 if(membershipHash!==cohort.membership_sha256) throw new Error('Dữ liệu tập train không khớp mã kiểm tra.');
 const selected = new Set();
 for(let i=0;i<ids.length;i++) if(raw.charCodeAt(Math.floor(i/8)) & (1 << (i%8))) selected.add(ids[i]);
 if(selected.size !== cohort.train_rows) throw new Error('Số tin train không khớp hồ sơ.');
 return selected;
}

export function eligibleTrendRow(row) {
 return typeof row.brand === 'string' && row.brand.trim() !== '' &&
  typeof row.model === 'string' && row.model.trim() !== '' &&
  typeof row.price === 'number' && Number.isFinite(row.price) && row.price > 0 &&
  typeof row.mileage_for_analysis === 'number' && Number.isFinite(row.mileage_for_analysis) &&
  row.mileage_for_analysis >= 0;
}

export function vehicleOptions(rows) {
 const counts = new Map();
 for(const row of rows) {
  if(!eligibleTrendRow(row)) continue;
  const key=vehicleKey(row), item=counts.get(key) || {key,brand:row.brand,model:row.model,count:0};
  item.count++; counts.set(key,item);
 }
 return [...counts.values()].sort((a,b)=>b.count-a.count || a.brand.localeCompare(b.brand,'vi') || a.model.localeCompare(b.model,'vi'));
}

function binIndex(value,limits) {
 if(typeof value !== 'number' || !Number.isFinite(value) || value < 0) return -1;
 return limits.findIndex(limit => value <= limit);
}

export function trendSeries(rows,keys,dimension,minCount=TREND_MIN_N) {
 const labels=dimension==='age' ? AGE_BINS : KM_BINS;
 const limits=dimension==='age' ? [2,5,8,12,20,100] : [30000,60000,100000,150000,300000,Infinity];
 const wanted=new Map(keys.map(key=>{
  let pair;
  try {pair=JSON.parse(key);} catch {pair=['',''];}
  return [key,{key,brand:pair[0],model:pair[1],total:0,values:labels.map(()=>[])}];
 }));
 for(const row of rows) {
  if(!eligibleTrendRow(row)) continue;
  const item=wanted.get(vehicleKey(row)); if(!item)continue;
  item.total++;
  const index=binIndex(dimension==='age' ? row.car_age : row.mileage_for_analysis,limits);
  if(index>=0)item.values[index].push(row.price);
 }
 return [...wanted.values()].map(item=>({
  key:item.key,brand:item.brand,model:item.model,total:item.total,
  bins:item.values.map((values,i)=>({label:labels[i],count:values.length,
   medianVnd:values.length>=minCount ? median(values) : null}))
 }));
}

export function trendChart(series,dimension) {
 const labels=dimension==='age'?AGE_BINS:KM_BINS;
 const points=series.flatMap(s=>s.bins.filter(b=>b.medianVnd!==null));
 if(!points.length) return '<div class="chart-empty"><span>Chưa đủ dữ liệu</span><p>Các khoảng cần ít nhất 20 tin. Hãy chọn dòng xe khác hoặc mở rộng bộ lọc.</p></div>';
 const W=720,H=420,x=75,y=94,w=610,h=238,maxY=Math.max(...points.map(p=>p.medianVnd/1e6))*1.12 || 1;
 const sx=i=>x+i*w/(labels.length-1),sy=v=>y+h-h*v/maxY;
 const text=(xx,yy,value,anchor='middle',size=13)=>'<text x="'+xx+'" y="'+yy+'" text-anchor="'+anchor+'" font-size="'+size+'" fill="#5d6e80">'+e(value)+'</text>';
 let body='';
 series.forEach((item,index)=>{
  const ly=17+index*20;
  body+='<line x1="'+x+'" y1="'+ly+'" x2="'+(x+24)+'" y2="'+ly+'" stroke="'+TREND_COLORS[index%TREND_COLORS.length]+'" stroke-width="3"/>'+
   text(x+32,ly+4,item.brand+' '+item.model+' (n='+item.total+')','start',12);
 });
 for(let i=0;i<=4;i++){
  const py=y+h-h*i/4;
  body+='<line x1="'+x+'" y1="'+py+'" x2="'+(x+w)+'" y2="'+py+'" stroke="#e6edf3"/>'+text(x-10,py+4,number(maxY*i/4),'end');
 }
 for(let i=0;i<labels.length;i++) body+=text(sx(i),y+h+25,labels[i]);
 body+=text(x,y-9,'Giá trung vị (triệu đồng)','start')+
  text(x+w/2,H-12,dimension==='age'?'Tuổi xe (năm)':'Quãng đường (nghìn km)');
 series.forEach((item,idx)=>{
  let path='',active=false;
  item.bins.forEach((bin,i)=>{
   if(bin.medianVnd===null){active=false;return;}
   path+=(active?' L ':' M ')+sx(i)+' '+sy(bin.medianVnd/1e6);active=true;
  });
  if(path)body+='<path d="'+path+'" fill="none" stroke="'+TREND_COLORS[idx%TREND_COLORS.length]+'" stroke-width="3" stroke-linejoin="round"/>';
  item.bins.forEach((bin,i)=>{
   if(bin.medianVnd===null)return;
   const title=item.brand+' '+item.model+' · '+bin.label+' · '+number(bin.medianVnd/1e6)+' triệu đồng · '+bin.count+' tin';
   body+='<circle cx="'+sx(i)+'" cy="'+sy(bin.medianVnd/1e6)+'" r="5" fill="'+TREND_COLORS[idx%TREND_COLORS.length]+'" tabindex="0"><title>'+e(title)+'</title></circle>';
  });
 });
 const label='Giá rao trung vị theo '+(dimension==='age'?'tuổi xe':'quãng đường')+', các khoảng có ít nhất 20 tin.';
 return '<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="'+e(label)+'" xmlns="http://www.w3.org/2000/svg"><title>'+e(label)+'</title>'+body+'</svg>';
}
