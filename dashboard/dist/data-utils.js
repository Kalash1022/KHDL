export const NUMBER_FIELDS = new Set(['year','price','mileage','seats','car_age','engine_capacity_l','mileage_per_year']);
export const FUEL_LABELS = {gasoline:'Xăng',diesel:'Dầu',electric:'Điện',hybrid:'Hybrid'};
export const TRANSMISSION_LABELS = {automatic:'Tự động',manual:'Số sàn',semi_automatic:'Bán tự động',cvt:'CVT',dct:'DCT'};
export const REASON_LABELS = {not_used:'Xe mới',duplicate_listing:'Trùng ID tin',seats_out_of_scope:'Ngoài phạm vi số chỗ',seats_unknown:'Thiếu số chỗ',condition_unknown:'Chưa rõ tình trạng',invalid_record:'Bản ghi không hợp lệ',invalid_crawl_time:'Thời gian không hợp lệ',normalization_error:'Lỗi chuẩn hóa',invalid_raw_json:'JSON nguồn không hợp lệ',year_after_observation:'Năm sản xuất sau quan sát',price_needs_review:'Giá cần xác minh từ nguồn'};
export const FIELD_LABELS = {source:'Nguồn',listing_id:'ID tin',title:'Tiêu đề',brand:'Hãng xe',model:'Dòng xe',year:'Năm sản xuất',price:'Giá rao bán',mileage:'Kilomet',fuel:'Nhiên liệu',transmission:'Hộp số',body_type:'Kiểu thân xe',origin:'Xuất xứ',location:'Khu vực',seller_type:'Loại người bán',posted_at:'Ngày đăng',crawl_time:'Thời gian quan sát',condition:'Tình trạng',seats:'Số chỗ',engine_capacity_l:'Dung tích động cơ',trim:'Phiên bản',car_age:'Tuổi xe',mileage_per_year:'Kilomet / năm',engine_capacity_status:'Trạng thái dung tích',quality_flags:'Cờ chất lượng'};
export function reviewFlags(row){return (row.quality_flags||[]).filter(flag=>!flag.startsWith('description_filled_')&&!flag.startsWith('price_corrected_'));}
export function qualityFlagLabel(flag){
 const known={mileage_zero_unverified:'0 km chưa xác minh',mileage_high_review:'Kilomet cao so với tuổi xe, cần xác minh',engine_capacity_review:'Dung tích bất thường cần xác minh',description_suspicious_engine_capacity_l:'Dung tích mô tả bất thường, chưa tự điền',price_low_review:'Giá dưới 50 triệu cần kiểm tra',price_above_new_reference:'Giá vượt giá xe mới tham khảo',seats_conflict_reference:'Số chỗ khác thông số tham khảo',fuel_conflict_reference:'Nhiên liệu khác thông số tham khảo',engine_conflict_reference:'Dung tích khác thông số tham khảo',older_vehicle_low_mileage:'Kilomet thấp so với tuổi xe',archived_response_mismatch:'Bản lưu nguồn không khớp quan sát',archived_response_unreadable:'Bản lưu nguồn không đọc được',price_out_of_range_low:'Giá thấp cần xác minh',price_out_of_range_high:'Giá cao cần xác minh',price_corrected_from_description:'Giá đã sửa theo mô tả rõ ràng',price_conflict_description:'Giá mâu thuẫn với mô tả',price_ambiguous_description:'Mô tả ghi nhiều mức giá',price_non_sale_listing:'Giá thuê, dịch vụ hoặc tin cần mua',price_damaged_vehicle:'Xe hỏng hoặc bán xác có giá thấp'};
 if(known[flag])return known[flag];
 for(const [prefix,label] of [['description_filled_','Bổ sung từ mô tả'],['description_conflict_','Mâu thuẫn với mô tả'],['description_ambiguous_','Mô tả có nhiều giá trị']])if(flag.startsWith(prefix))return `${label}: ${FIELD_LABELS[flag.slice(prefix.length)]||flag.slice(prefix.length)}`;
 return flag;
}
export const BODY_LABELS = {sedan:'Sedan',suv:'SUV',hatchback:'Hatchback',pickup:'Bán tải',mpv:'MPV',crossover:'Crossover','van/minivan':'Van / Minivan','convertible/cabriolet':'Mui trần',coupe:'Coupe','bán tải / pickup':'Bán tải'};
export function isPresent(v){ return v!==null && v!==undefined && v!==''; }
export function numericValues(rows,field){return rows.map(r=>field==='mileage'&&r.mileage_status?r.mileage_for_analysis:r[field]).filter(v=>typeof v==='number'&&Number.isFinite(v));}
export function median(values){if(!values.length)return null;const a=[...values].sort((a,b)=>a-b),m=Math.floor(a.length/2);return a.length%2?a[m]:(a[m-1]+a[m])/2;}
export function mean(values){return values.length?values.reduce((s,v)=>s+v,0)/values.length:null;}
export function quantile(values,q){if(!values.length)return null;const a=[...values].sort((a,b)=>a-b),i=(a.length-1)*q,l=Math.floor(i);return a[l]+(a[Math.ceil(i)]-a[l])*(i-l);}
export function countBy(rows,field){const m=new Map();for(const r of rows){const k=isPresent(r[field])?String(r[field]):'unknown';m.set(k,(m.get(k)||0)+1);}return [...m].sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0],'vi'));}
export function fold(value){return String(value??'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/đ/g,'d').replace(/Đ/g,'D').toLowerCase();}
export function filterRows(rows,filters={}){
 const q=fold(filters.q||'').trim();
 return rows.filter(r=>{
  for(const k of ['brand','model','location','fuel'])if(filters[k]&&r[k]!==filters[k])return false;
  for(const [key,field,factor,lower] of [['yearFrom','year',1,true],['yearTo','year',1,false],['priceMin','price',1e6,true],['priceMax','price',1e6,false]]){
   if(filters[key]!==''&&filters[key]!==undefined&&filters[key]!==null){const n=Number(filters[key])*factor;if(!Number.isFinite(n)||!isPresent(r[field])||(lower?r[field]<n:r[field]>n))return false;}
  }
  if(q&&!fold([r.brand,r.model,r.title,r.location,r.listing_id].join(' ')).includes(q))return false;
  return true;
 });
}
export function sortRows(rows,key='price',direction='asc'){
 const sign=direction==='desc'?-1:1;
 return [...rows].sort((a,b)=>{const av=a[key],bv=b[key];if(!isPresent(av))return !isPresent(bv)?0:1;if(!isPresent(bv))return -1;return sign*(typeof av==='number'&&typeof bv==='number'?av-bv:String(av).localeCompare(String(bv),'vi',{numeric:true}));});
}
export function summarize(rows){const p=numericValues(rows,'price'),ages=numericValues(rows,'car_age');return{count:rows.length,medianPrice:median(p),meanPrice:mean(p),medianAge:median(ages),brands:new Set(rows.map(r=>r.brand).filter(isPresent)).size,locations:new Set(rows.map(r=>r.location).filter(isPresent)).size,flagged:rows.filter(r=>reviewFlags(r).length).length};}
export function histogram(values,binCount=25){if(!values.length)return[];const lo=Math.min(...values),hi=Math.max(...values),spread=hi-lo||Math.max(Math.abs(lo)*.1,.001),start=hi===lo?Math.max(0,lo-spread/2):lo,step=spread/binCount;const bins=Array.from({length:binCount},(_,i)=>({from:start+i*step,to:start+(i+1)*step,count:0}));for(const v of values)bins[Math.min(binCount-1,Math.max(0,Math.floor((v-start)/step)))].count++;return bins;}
export function escapeHtml(v){return String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
export function csvCell(value){let text=Array.isArray(value)?JSON.stringify(value):String(value??'');if(/^[\s]*[=+\-@]/.test(text))text="'"+text;return /[",\r\n]/.test(text)?'"'+text.replace(/"/g,'""')+'"':text;}
export function buildCsv(rows,fields){return '\uFEFF'+[fields.map(csvCell).join(','),...rows.map(r=>fields.map(f=>csvCell(r[f])).join(','))].join('\r\n');}
export function safeUrl(value){try{const u=new URL(value);return ['http:','https:'].includes(u.protocol)&&!u.username&&!u.password?u.href:null;}catch{return null;}}
