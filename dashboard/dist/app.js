import {FUEL_LABELS,TRANSMISSION_LABELS,BODY_LABELS,REASON_LABELS,FIELD_LABELS,isPresent,numericValues,median,mean,countBy,filterRows,sortRows,summarize,escapeHtml as e,buildCsv,safeUrl} from './data-utils.js';
import {histogramChart,barChart,scatterChart,mileageScatterPoints,boxplotChart,reasonsChart,missingnessChart} from './charts.js';
import {CrawlerUI} from './crawler-ui.js';
import {fetchJson} from './data-loader.js';
import {reviewFlags,qualityFlagLabel} from './data-utils.js';
import {mountChartInteractions} from './chart-interactions.js';
import {ModelUI} from './model-ui.js';
import {RESEARCH_DATASET,TREND_COLORS,verifyResearchCohort,vehicleOptions,trendSeries,trendChart} from './eda-trend.js';
import {validatePriceCohort,scopedRows} from './price-cohort.js';
import {reviewBrands} from './brand-review.js';

const $=s=>document.querySelector(s);
const nf=new Intl.NumberFormat('vi-VN',{maximumFractionDigits:1}),integer=new Intl.NumberFormat('vi-VN',{maximumFractionDigits:0});
const num=v=>isPresent(v)&&Number.isFinite(Number(v))?nf.format(Number(v)):'—';
const int=v=>integer.format(v||0);
const pct=(n,total)=>total?`${num(n/total*100)}%`:'—';
const money=v=>isPresent(v)?`${num(v/1e6)} triệu`:'Chưa có giá';
const date=v=>{if(!v)return 'Chưa xác định';const d=new Date(v);return Number.isNaN(+d)?'Chưa xác định':new Intl.DateTimeFormat('vi-VN',{timeZone:'Asia/Bangkok',day:'2-digit',month:'2-digit',year:'numeric'}).format(d);};
const datetime=v=>{if(!v)return 'Chưa xác định';const d=new Date(v);return Number.isNaN(+d)?'Chưa xác định':new Intl.DateTimeFormat('vi-VN',{timeZone:'Asia/Bangkok',dateStyle:'short',timeStyle:'short'}).format(d)+' (UTC+7)';};
const labels={overview:'Tổng quan',explore:'Khám phá dữ liệu',eda:'Phân tích EDA',quality:'Chất lượng dữ liệu',model:'Mô hình và kết quả',crawl:'Thu thập dữ liệu'};
const modelUI=new ModelUI();
const initialFilters=()=>({brand:'',model:'',location:'',fuel:'',yearFrom:'',yearTo:'',priceMin:'',priceMax:'',q:''});
const state={page:labels[location.hash.slice(1)]?location.hash.slice(1):'overview',index:null,data:null,filters:initialFilters(),filtersExpanded:!window.matchMedia('(max-width: 600px)').matches,sort:'price',direction:'asc',tablePage:1,pageSize:12,qualityTab:'review',excludedPage:1,excludedReason:'',edaTab:'price',scatterField:'car_age',showMileageEstimates:false,priceCohort:null,boxField:'brand',priceFocus:false,drawer:null,loading:false,trendScope:'all',trendSelected:null,trendCandidate:'',trendStatus:'idle',trendIds:null,trendError:'',trendExportScope:''};
const cache=new Map();let loadSequence=0,toastTimer,inputTimer,lastFocus=null,datasetController=null,disposeCharts=()=>{};
const crawlerUI=new CrawlerUI({
 onDatasetReady:async(id,index,result)=>{await refreshDatasetIndex();toast(result?.accepted===0?'Đã xử lý xong nhưng chưa có tin hợp lệ. Xem lý do loại trong Chất lượng dữ liệu.':`Dataset đã sẵn sàng: ${id}`);},
 onOpenDataset:async(id,{page='overview',excluded=false}={})=>{await refreshDatasetIndex();state.page=page;location.hash=page;if(excluded)state.qualityTab='excluded';await loadDataset(id);},
 notify:message=>toast(message),
});
const exportFields=['source','listing_id','brand','brand_original','brand_review_method','model','year','price','mileage','mileage_original','mileage_description','mileage_status','mileage_for_analysis','mileage_estimated','mileage_estimate_n','mileage_estimate_method','new_car_reference_price','new_car_reference_date','new_car_reference_trim','new_car_reference_url','fuel','transmission','body_type','location','seats','car_age','engine_capacity_l','engine_capacity_status','seller_type','trim','crawl_time','quality_flags','url'];
function icon(name){const paths={car:'<path d="M5 10l2-5h10l2 5M3 10h18v8H3zM6 18v2m12-2v2M6 14h2m8 0h2"/>',price:'<rect x="3" y="5" width="18" height="14" rx="2"/><circle cx="12" cy="12" r="3"/><path d="M6 9h1m10 6h1"/>',age:'<rect x="4" y="5" width="16" height="16" rx="2"/><path d="M8 3v4m8-4v4M4 11h16M8 15h2m4 0h2"/>',brand:'<path d="M12 3l8 4v10l-8 4-8-4V7zM4 7l8 4 8-4M12 11v10"/>',download:'<path d="M12 3v12m-4-4l4 4 4-4M4 16v4h16v-4"/>',close:'<path d="M6 6l12 12M6 18L18 6"/>',info:'<circle cx="12" cy="12" r="9"/><path d="M12 11v6m0-10v1"/>',check:'<path d="M5 12l4 4L19 6"/>',search:'<circle cx="10" cy="10" r="6"/><path d="M15 15l6 6"/>',shield:'<path d="M12 3l8 3v6c0 4-5 8-8 9-3-1-8-5-8-9V6zM8 12l3 3 5-6"/>'};return `<svg viewBox="0 0 24 24" fill="none" aria-hidden="true">${paths[name]||paths.info}</svg>`;}
function metric(label,value,note,type='car',extra=''){return `<article class="metric-card ${extra}"><div class="metric-top"><span class="metric-label">${e(label)}</span><span class="metric-icon">${icon(type)}</span></div><div class="metric-value">${value}</div><div class="metric-note">${note}</div></article>`;}
function heading(kicker,title,description,action=''){return `<div class="page-header"><div><p class="eyebrow">${e(kicker)}</p><h1>${e(title)}</h1><p class="page-description">${description}</p></div>${action?`<div class="inline-actions">${action}</div>`:''}</div>`;}
function panel(title,subtitle,body,{id='',download=false,extra='',classes='',scope='filtered'}={}){return `<section class="panel ${classes}"><div class="panel-header"><div><h2 class="panel-title">${e(title)}</h2>${subtitle?`<p class="panel-subtitle">${subtitle}</p>`:''}</div>${download?`<button class="icon-button" type="button" data-action="export-chart" data-chart-id="${id}" aria-label="Tải biểu đồ ${e(title)}">${icon('download')}</button>`:extra}</div><div class="panel-body">${id?`<div class="chart" id="${id}" data-title="${e(title)}" data-scope="${scope}">${body}</div>`:body}</div></section>`;}
function currentRows(){return state.data?filterRows(scopedRows(state.data.rows,state.priceCohort),state.filters):[];}
function emptyState(title='Không có tin phù hợp',message='Thử thay đổi điều kiện hoặc đặt lại bộ lọc.'){return `<div class="empty-state">${icon('search')}<h2>${e(title)}</h2><p>${e(message)}</p><button class="button button-secondary" data-action="reset-filters">Đặt lại bộ lọc</button></div>`;}
function option(value,label,selected){return `<option value="${e(value)}" ${selected===value?'selected':''}>${e(label)}</option>`;}
function selectField(key,label,values,map={}){return `<div class="field"><label for="filter-${key}">${e(label)}</label><select id="filter-${key}" data-filter="${key}">${option('','Tất cả',state.filters[key])}${values.map(v=>option(v,map[v]||v,state.filters[key])).join('')}</select></div>`;}
function rangeField(key,label,placeholder,min,max){return `<div class="field"><label for="filter-${key}">${label}</label><input id="filter-${key}" data-filter="${key}" type="number" min="${min}" ${max!==undefined?`max="${max}"`:''} step="${key.startsWith('year')?'1':'any'}" inputmode="decimal" placeholder="${placeholder}" value="${e(state.filters[key])}"></div>`;}
function filterCount(){return Object.values(state.filters).filter(v=>v!=='').length;}
function renderFilters(rows){
 if(!state.data.rows.length){$('#filter-panel').hidden=true;$('#filter-panel').replaceChildren();return;}
 const all=scopedRows(state.data.rows,state.priceCohort),unique=k=>[...new Set(all.map(r=>r[k]).filter(isPresent))].sort((a,b)=>String(a).localeCompare(String(b),'vi',{numeric:true}));
 const models=[...new Set(all.filter(r=>!state.filters.brand||r.brand===state.filters.brand).map(r=>r.model).filter(isPresent))].sort((a,b)=>a.localeCompare(b,'vi'));
 const years=numericValues(all,'year'),minYear=Math.min(...years),maxYear=Math.max(...years),maxPrice=Math.ceil(Math.max(...numericValues(all,'price'))/1e6);
 const names={brand:'Hãng',model:'Dòng xe',location:'Khu vực',fuel:'Nhiên liệu',yearFrom:'Năm từ',yearTo:'Năm đến',priceMin:'Giá từ',priceMax:'Giá đến',q:'Tìm kiếm'};
 const chips=Object.entries(state.filters).filter(([,v])=>v!=='').map(([k,v])=>`<button type="button" class="filter-chip" data-action="remove-filter" data-key="${k}">${e(names[k])}: ${e(k==='fuel'?(FUEL_LABELS[v]||v):v)}${k.startsWith('price')?' triệu':''}<span aria-hidden="true">×</span><span class="sr-only">Bỏ bộ lọc</span></button>`).join('');
 const rangeError=(state.filters.yearFrom!==''&&state.filters.yearTo!==''&&Number(state.filters.yearFrom)>Number(state.filters.yearTo))||(state.filters.priceMin!==''&&state.filters.priceMax!==''&&Number(state.filters.priceMin)>Number(state.filters.priceMax));
 const el=$('#filter-panel');el.hidden=false;el.innerHTML=`<div class="filter-heading"><div class="filter-title"><strong>Bộ lọc dữ liệu</strong><span class="filter-summary"><b>${int(rows.length)}</b> / ${int(all.length)} tin</span></div><div class="filter-heading-actions inline-actions"><button class="button button-ghost button-small" type="button" data-action="toggle-filters" aria-controls="filter-fields" aria-expanded="${state.filtersExpanded}">${state.filtersExpanded?'Ẩn bộ lọc':'Hiện bộ lọc'}</button><button class="button button-ghost button-small" type="button" data-action="reset-filters" ${!filterCount()?'disabled':''}>Đặt lại</button></div></div><div class="filter-grid" id="filter-fields" ${state.filtersExpanded?'':'hidden'}>${selectField('brand','Hãng xe',unique('brand'))}${selectField('model','Dòng xe',models)}${selectField('location','Khu vực',unique('location'))}${selectField('fuel','Nhiên liệu',unique('fuel'),FUEL_LABELS)}${rangeField('yearFrom','Năm sản xuất từ',String(minYear),1886,2100)}${rangeField('yearTo','Năm sản xuất đến',String(maxYear),1886,2100)}${rangeField('priceMin','Giá từ · triệu đồng','0',0)}${rangeField('priceMax','Giá đến · triệu đồng',int(maxPrice),0)}</div>${chips?`<div class="active-filters">${chips}</div>`:''}${rangeError?'<p class="filter-error" role="status">Giá trị bắt đầu đang lớn hơn giá trị kết thúc. Điều chỉnh khoảng lọc để xem kết quả.</p>':''}`;
 el.insertAdjacentHTML('beforeend','<p class="chart-caption">Hãng được chuẩn hóa; một số hãng được bổ sung từ tiêu đề đã rà soát. Xem nguồn trong chi tiết tin và CSV. Dataset và kết quả mô hình gốc không thay đổi.</p>');
}
function renderMeta(){const m=state.data.manifest,q=state.data.quality;$('#dataset-meta').innerHTML=`<div class="dataset-meta-main"><span class="status-badge status-good">${icon('check')} Đã kiểm tra phiên bản & CSV</span><span>Quan sát ${date(q.observation_time?.min)} – ${date(q.observation_time?.max)}</span><span>${int(m.snapshot_ids?.length)} lần crawl</span><span class="status-badge" role="status">Phạm vi trước bộ lọc: ${state.priceCohort?`đã rà soát giá · ${int(state.priceCohort.retained)} tin`:`dataset gốc · ${int(state.data.rows.length)} tin`}</span></div><span class="dataset-id" title="${e(state.data.id)}">${e(state.data.id)}</span>`;}
function renderOverview(rows){
 const s=summarize(rows),all=state.data.rows,m=state.data.manifest;
 const topBrand=countBy(rows,'brand')[0],cities=countBy(rows,'location'),under=rows.filter(r=>r.price<2e9).length;
 const cityShare=rows.filter(r=>['Hà Nội','TP Hồ Chí Minh'].includes(r.location)).length;
 const metrics=`<div class="metric-grid">${metric('Tin trong phần đang xem',int(s.count),`${int(all.length)} tin trong dataset`,'car')}${metric('Giá rao bán trung vị',s.medianPrice===null?'—':`${num(s.medianPrice/1e6)} <small>triệu</small>`,'Tính trên các tin đang lọc','price')}${metric('Tuổi xe trung vị',s.medianAge===null?'—':`${num(s.medianAge)} <small>năm</small>`,'Theo năm quan sát, UTC+7','age')}${metric('Hãng xe trong mẫu',int(s.brands),`${int(s.locations)} khu vực được ghi nhận`,'brand')}</div>`;
 const insights=rows.length?`<div class="insight-list"><div class="insight"><span class="insight-icon">${icon('price')}</span><div><strong>${pct(under,rows.length)} tin có giá dưới 2 tỷ đồng</strong><p>${int(under)} trên ${int(rows.length)} tin trong phần dữ liệu đang xem.</p></div></div><div class="insight"><span class="insight-icon">${icon('brand')}</span><div><strong>${e(topBrand?.[0]||'Chưa rõ')} có nhiều tin nhất trong mẫu</strong><p>${int(topBrand?.[1])} tin; đây là độ phủ của mẫu thu thập.</p></div></div><div class="insight"><span class="insight-icon">${icon('info')}</span><div><strong>${pct(cityShare,rows.length)} tin ở Hà Nội và TP.HCM</strong><p>Độ phủ tập trung theo khu vực; cần cân nhắc khi diễn giải.</p></div></div></div>`:emptyState();
 return heading('BỨC TRANH DỮ LIỆU','Từ tin rao đến những quan sát đầu tiên','Khám phá thị trường qua mẫu tin rao ô tô đã qua sử dụng. Mọi chỉ số bên dưới cập nhật theo bộ lọc.')+metrics+
 `<div class="content-grid">${panel('Phân bố giá rao bán',`${int(rows.length)} tin · Khoảng giá đầy đủ`,histogramChart(rows),{id:'overview-price',download:true})}${panel('Hãng xe xuất hiện nhiều nhất','Tối đa 7 hãng theo số tin trong mẫu',barChart(rows,'brand'),{id:'overview-brands',download:true})}</div>`+
 `<div class="content-grid">${panel('Những điều đáng chú ý','Nhận xét được tính từ phần dữ liệu đang lọc',insights)}${panel('Dataset này được hình thành thế nào?','Thống kê trên toàn bộ phiên bản, trước bộ lọc',`<div class="mini-pipeline"><div><span>Quan sát đầu vào</span><strong>${int(m.input_observations)}</strong></div><div><span>Tin được giữ</span><strong class="teal">${int(m.accepted)}</strong></div><div><span>Quan sát bị loại</span><strong class="crimson">${int(m.excluded)}</strong></div></div><p class="chart-caption">Một tin có thể được quan sát qua nhiều lần crawl. Mỗi nguồn/ID tin chỉ giữ quan sát hợp lệ mới nhất.</p><button class="button button-secondary" data-action="go-quality">Xem chất lượng dữ liệu</button>`)}</div>`;
}
function tableHead(key,label,align=''){const active=state.sort===key;return `<th scope="col" class="${align}" aria-sort="${active?(state.direction==='asc'?'ascending':'descending'):'none'}"><button class="table-sort" type="button" data-action="sort" data-key="${key}">${e(label)}${active?` <span class="sort-label">${state.direction==='asc'?'tăng':'giảm'}</span>`:''}</button></th>`;}
function pagination(page,total,pageSize,action){const pages=Math.max(1,Math.ceil(total/pageSize));return `<div class="pagination"><button class="button button-secondary button-small" type="button" data-action="${action}" data-page="${page-1}" ${page<=1?'disabled':''}>Trang trước</button><span>Trang <strong>${page}</strong> / ${pages}</span><button class="button button-secondary button-small" type="button" data-action="${action}" data-page="${page+1}" ${page>=pages?'disabled':''}>Trang sau</button></div>`;}
function vehicleTable(rows,{review=false}={}){
 const sorted=sortRows(rows,state.sort,state.direction);const pages=Math.max(1,Math.ceil(rows.length/state.pageSize));state.tablePage=Math.max(1,Math.min(state.tablePage,pages));const start=(state.tablePage-1)*state.pageSize,pageRows=sorted.slice(start,start+state.pageSize);
 if(!rows.length)return emptyState();
 return `<div class="table-wrap"><table class="data-table"><thead><tr>${tableHead('brand','Hãng / dòng xe')}${tableHead('year','Năm')}${tableHead('price','Giá · triệu','text-right')}${tableHead('mileage','Kilomet','text-right')}${tableHead('location','Khu vực')}<th scope="col">${review?'Cờ rà soát':'Nhiên liệu'}</th></tr></thead><tbody>${pageRows.map(r=>`<tr><td><button class="vehicle-title" type="button" data-action="detail" data-id="${e(r.observation_id)}">${e(r.brand||'Chưa rõ')} ${e(r.model||'')}</button><span class="vehicle-subtitle">${e(r.trim||r.body_type||'Chưa rõ phiên bản')}${(r.quality_flags||[]).length?' · Có ghi chú chất lượng':''}</span></td><td>${num(r.year)}</td><td class="text-right price-cell">${isPresent(r.price)?num(r.price/1e6):'—'}</td><td class="text-right nowrap">${num(r.mileage)}</td><td>${e(r.location||'Chưa rõ')}</td><td>${review?`<span class="status-badge status-review">${reviewFlags(r).map(flag=>e(qualityFlagLabel(flag))).join(' · ')}</span>`:e(FUEL_LABELS[r.fuel]||r.fuel||'Chưa rõ')}</td></tr>`).join('')}</tbody></table></div><div class="table-footer"><span>Hiển thị ${int(start+1)}–${int(Math.min(start+state.pageSize,rows.length))} / ${int(rows.length)} tin</span>${pagination(state.tablePage,rows.length,state.pageSize,'table-page')}</div>`;
}
function renderExplore(rows){return heading('ĐỌC VÀ KIỂM TRA BẢN GHI','Khám phá dữ liệu','Lọc, sắp xếp và mở từng tin để xem thông tin chi tiết. Giá được hiển thị theo triệu đồng.')+
 `<section class="panel"><div class="table-toolbar"><div class="search-wrap">${icon('search')}<input class="search-input" id="table-search" type="search" data-search placeholder="Tìm hãng, dòng xe, khu vực hoặc ID tin…" aria-label="Tìm kiếm tin rao" value="${e(state.filters.q)}"></div><div class="inline-actions"><label class="page-size-label" for="page-size">Số dòng</label><select id="page-size" data-page-size>${[12,25,50].map(v=>`<option value="${v}" ${state.pageSize===v?'selected':''}>${v}</option>`).join('')}</select><button class="button button-secondary" type="button" data-action="export-csv">${icon('download')}Tải CSV</button></div></div><div class="table-description">${int(rows.length)} tin phù hợp · Tìm kiếm cũng áp dụng cho thống kê và biểu đồ ở các trang khác.</div>${vehicleTable(rows)}</section><p class="chart-caption">Các dataset đã đóng phiên bản được giữ nguyên. Bộ lọc và tệp tải về không làm thay đổi dữ liệu nguồn.</p>`;}
function numericTable(rows){const fields=['price','year','car_age','mileage','engine_capacity_l','seats'];return `<div class="table-wrap"><table class="data-table"><thead><tr><th>Trường dữ liệu</th><th class="text-right">Có dữ liệu</th><th class="text-right">Thiếu / trống</th><th class="text-right">Nhỏ nhất</th><th class="text-right">Trung vị</th><th class="text-right">Trung bình</th><th class="text-right">Lớn nhất</th></tr></thead><tbody>${fields.map(f=>{const v=numericValues(rows,f),factor=f==='price'?1e6:1;return `<tr><td>${e(FIELD_LABELS[f])}${f==='price'?' · triệu':f==='engine_capacity_l'?' · lít':''}</td><td class="text-right">${int(v.length)}</td><td class="text-right">${int(rows.length-v.length)}</td><td class="text-right">${v.length?num(Math.min(...v)/factor):'—'}</td><td class="text-right">${v.length?num(median(v)/factor):'—'}</td><td class="text-right">${v.length?num(mean(v)/factor):'—'}</td><td class="text-right">${v.length?num(Math.max(...v)/factor):'—'}</td></tr>`;}).join('')}</tbody></table></div>`;}
async function ensureTrendCohort(){
 const data=state.data, sequence=loadSequence;
 if(!data||data.id!==RESEARCH_DATASET||state.trendStatus==='loading'||state.trendStatus==='ready')return;
 state.trendStatus='loading';state.trendError='';
 try{
  const record=await fetchJson('./data/eda-train-'+encodeURIComponent(data.id)+'.json');
  const ids=await verifyResearchCohort(record,data);
  if(state.data!==data||loadSequence!==sequence)return;
  state.trendIds=ids;state.trendStatus='ready';
 }catch(error){
  if(state.data!==data||loadSequence!==sequence)return;
  state.trendIds=null;state.trendStatus='error';state.trendError=error.message;
 }
 if(state.page==='eda'&&state.edaTab==='trend')render();
}
function trendLegend(series){
 return '<div class="trend-legend">'+series.map((item,index)=>
  '<span><i style="background:'+TREND_COLORS[index%TREND_COLORS.length]+'"></i>'+
  e(item.brand+' '+item.model)+' <small>('+int(item.total)+' tin có km đủ điều kiện)</small></span>').join('')+'</div>';
}
function trendTable(series){
 if(!series.length)return '';
 const header=series.map(item=>'<th scope="col">'+e(item.brand+' '+item.model)+'</th>').join('');
 const rows=series[0].bins.map((bin,index)=>'<tr><th scope="row">'+e(bin.label)+'</th>'+
  series.map(item=>{const cell=item.bins[index];return '<td>'+ (cell.medianVnd===null?'—':num(cell.medianVnd/1e6)+' triệu')+' <small>(n='+int(cell.count)+')</small></td>';}).join('')+'</tr>').join('');
 return '<details class="trend-details"><summary>Xem số liệu và số tin từng khoảng</summary><div class="table-wrap"><table class="data-table trend-table"><thead><tr><th scope="col">Khoảng</th>'+header+'</tr></thead><tbody>'+rows+'</tbody></table></div></details>';
}
function renderTrend(rows){
 const research=state.data.id===RESEARCH_DATASET;
 const scopeControl='<div class="field trend-scope"><label for="trend-scope">Phạm vi dữ liệu</label><select id="trend-scope" data-trend-scope>'+
  (research?option('train','Train đã rà soát giá · như báo cáo',state.trendScope):'')+
  option('all','Theo bộ lọc giá phía trên',state.trendScope)+'</select></div>';
 if(research&&state.trendScope==='train'&&state.trendStatus!=='ready'){
  const message=state.trendStatus==='error'?'Không thể xác minh tập train: '+e(state.trendError)+'. Bạn có thể chọn dataset hiện tại hoặc thử lại.':'Đang xác minh tập train của báo cáo…';
  return '<div class="trend-controls">'+scopeControl+'</div><div class="callout" role="status"><p>'+message+'</p>'+
   (state.trendStatus==='error'?'<button class="button button-secondary" type="button" data-action="trend-retry">Thử lại</button>':'')+'</div>';
 }
 const selectedRows=research&&state.trendScope==='train'?rows.filter(r=>state.trendIds.has(r.observation_id)):rows;
 const options=vehicleOptions(selectedRows),keys=new Set(options.map(x=>x.key));
 if(state.trendSelected===null)state.trendSelected=options.slice(0,3).map(x=>x.key);
 const available=options.filter(x=>!state.trendSelected.includes(x.key));
 if(!available.some(x=>x.key===state.trendCandidate))state.trendCandidate=available[0]?.key||'';
 const choices=available.map(item=>option(item.key,item.brand+' '+item.model+' · '+int(item.count)+' tin',state.trendCandidate)).join('');
 const selected=state.trendSelected.map((key,index)=>{
  let name;try{name=JSON.parse(key).join(' ');}catch{name='Không rõ';}
  return '<span class="trend-chip"><i style="background:'+TREND_COLORS[index%TREND_COLORS.length]+'"></i>'+e(name)+' <button type="button" data-action="trend-remove" data-trend-index="'+index+'" aria-label="Bỏ '+e(name)+'">×</button></span>';
 }).join('');
 const controls='<div class="trend-controls">'+scopeControl+'<div class="field trend-vehicle"><label for="trend-vehicle">Chọn dòng xe để so sánh</label><select id="trend-vehicle" data-trend-candidate '+(!available.length?'disabled':'')+'>'+
  (choices||'<option>Không có dòng xe phù hợp</option>')+'</select></div><button class="button button-secondary" type="button" data-action="trend-add" '+(!available.length||state.trendSelected.length>=3?'disabled':'')+'>Thêm xe</button></div>'+
  '<div class="trend-selection" aria-label="Các dòng xe đã chọn">'+(selected||'<span class="muted">Chưa chọn dòng xe.</span>')+'</div>';
 const age=trendSeries(selectedRows,state.trendSelected,'age'),km=trendSeries(selectedRows,state.trendSelected,'km');
 const report=research&&state.trendScope==='train';
 const scope=report?'Train đã rà soát giá · 38.879 tin trước bộ lọc':state.priceCohort?'Tập đã rà soát giá · '+int(state.priceCohort.retained)+' tin trước bộ lọc':'Dataset gốc · '+int(state.data.rows.length)+' tin trước bộ lọc';
 state.trendExportScope=scope+' · '+int(selectedRows.length)+' tin sau bộ lọc';
 const context='<div class="trend-context"><strong>'+e(scope)+'</strong><span>'+int(selectedRows.length)+' tin sau bộ lọc chung · Chọn tối đa 3 dòng xe</span></div>'+
  '<p class="chart-caption">Cả hai biểu đồ chỉ dùng tin có kilomet quan sát đủ điều kiện; mỗi khoảng hiển thị khi có ít nhất 20 tin. Điểm là giá rao trung vị; không dùng kilomet ước lượng.</p>';
 const hasAge=age.some(item=>item.bins.some(bin=>bin.medianVnd!==null));
 const hasKm=km.some(item=>item.bins.some(bin=>bin.medianVnd!==null));
 const emptyVehicles=age.filter(item=>item.total===0);
 const emptyNotice=emptyVehicles.length?'<div class="callout callout-warning" role="status"><p><strong>Không có tin đủ điều kiện cho '+emptyVehicles.map(item=>e(item.brand+' '+item.model)).join(', ')+'.</strong> Bộ lọc chung hoặc dữ liệu kilomet quan sát có thể làm số tin bằng 0. Hãy kiểm tra bộ lọc và phạm vi dữ liệu.</p>'+((state.filters.brand||state.filters.model)?'<button class="button button-secondary" type="button" data-action="trend-clear-vehicle-filters">Bỏ lọc hãng và dòng xe</button>':'')+'</div>':'';
 const intro=trendLegend(age);
 const a=panel('Giá theo tuổi xe','Giá rao trung vị · triệu đồng',trendChart(age,'age'),{id:'eda-trend-age',download:hasAge,scope:'trend'})+trendTable(age);
 const k=panel('Giá theo kilomet','Quãng đường tính theo nghìn km',trendChart(km,'km'),{id:'eda-trend-km',download:hasKm,scope:'trend'})+trendTable(km);
 return controls+context+emptyNotice+intro+'<div class="trend-charts">'+a+k+'</div><div class="callout">'+icon('info')+'<p>Đường biểu diễn mô tả các nhóm tin khác nhau; chưa chứng minh tuổi hoặc kilomet là nguyên nhân làm giá thay đổi.</p></div>';
}


function renderEda(rows){
 const tabs=[['price','Phân bố giá'],['relations','Mối liên hệ'],['groups','So sánh nhóm'],['trend','Xu hướng theo dòng xe'],['coverage','Độ phủ']].map(([k,v])=>`<button class="tab-button" type="button" role="tab" aria-selected="${state.edaTab===k}" data-action="eda-tab" data-tab="${k}">${v}</button>`).join('');let body='';
 if(state.edaTab==='price'){
  const visible=state.priceFocus?rows.filter(r=>r.price<=2e9):rows,hidden=rows.length-visible.length;
  body=panel('Giá rao bán phân bố như thế nào?',`${int(visible.length)} tin được vẽ${hidden?` · ${int(hidden)} tin trên 2 tỷ đang nằm ngoài khoảng phóng to`:''}`,histogramChart(rows,{focus:state.priceFocus}),{id:'eda-histogram',download:true})+
   `<div class="chart-controls"><label class="checkbox-label"><input type="checkbox" data-price-focus ${state.priceFocus?'checked':''}> Phóng to khoảng giá đến 2 tỷ đồng</label><div class="legend"><span><i class="legend-line crimson"></i> Trung vị</span><span><i class="legend-line dashed"></i> Trung bình</span></div></div><div class="callout">${icon('info')}<p>${state.priceFocus?'Biểu đồ và hai đường thống kê chỉ tính trên các tin trong khoảng phóng to. Bảng thống kê bên dưới vẫn tính trên toàn bộ phần đang lọc.':'Hai đường thể hiện trung vị và trung bình của phần dữ liệu đang lọc. Giá cao có thể kéo trung bình lên; nên đọc cùng trung vị và phân bố đầy đủ.'}</p></div>`;
 }else if(state.edaTab==='trend'){
  body=renderTrend(rows);
 }else if(state.edaTab==='relations'){
  const mileage=state.scatterField==='mileage', points=mileage?mileageScatterPoints(rows,{includeEstimated:state.showMileageEstimates}):[], estimated=points.filter(p=>p.estimated).length;
  const count=mileage?points.length:rows.filter(r=>typeof r.car_age==='number'&&Number.isFinite(r.car_age)&&typeof r.price==='number'&&Number.isFinite(r.price)).length;
  body=`<div class="chart-controls"><div class="field compact-field"><label for="scatter-field">Biến trên trục ngang</label><select id="scatter-field" data-scatter-field>${option('car_age','Tuổi xe',state.scatterField)}${option('mileage','Kilomet đã đi',state.scatterField)}</select></div>${mileage?`<label class="checkbox-label"><input type="checkbox" data-mileage-estimates ${state.showMileageEstimates?'checked':''}> Hiển thị thêm kilomet ước lượng</label>`:''}<span class="muted">Mỗi điểm là một tin. Bấm vào điểm để xem chi tiết.</span></div>`+panel('Giá rao bán và đặc điểm xe',`Chỉ vẽ tin có đủ cặp giá trị · ${int(count)} tin${mileage?` · ${int(count-estimated)} quan sát${state.showMileageEstimates?` · ${int(estimated)} ước lượng`:''}`:''}`,scatterChart(rows,{field:state.scatterField,includeEstimated:state.showMileageEstimates}),{id:'eda-scatter',download:true})+`<div class="callout">${icon('info')}<p>Mối liên hệ quan sát được chưa chứng minh quan hệ nhân quả. ${mileage&&state.showMileageEstimates?'Chấm tròn: kilomet qua sàng lọc; tam giác: kilomet ước lượng bằng trung vị nhóm xe tương tự trong dataset gốc trước lọc giá, không phải số đo thực. Ước lượng không được đưa vào bảng thống kê bên dưới.':'Biểu đồ kilomet mặc định dùng giá trị đã qua sàng lọc. Có thể bật hiển thị riêng số ước lượng khi chọn trục kilomet.'}</p></div>`;
 }else if(state.edaTab==='groups'){
  body=`<div class="chart-controls"><div class="field compact-field"><label for="box-field">So sánh theo</label><select id="box-field" data-box-field>${option('brand','Hãng xe',state.boxField)}${option('body_type','Kiểu thân xe',state.boxField)}${option('fuel','Nhiên liệu',state.boxField)}</select></div><span class="muted">Tối đa 8 nhóm, mỗi nhóm có ít nhất 5 tin có giá.</span></div>`+panel('So sánh khoảng giá giữa các nhóm','Số mẫu được ghi cạnh tên nhóm',boxplotChart(rows,{field:state.boxField}),{id:'eda-boxplot',download:true})+`<p class="chart-caption">Hộp: khoảng tứ phân vị Q1–Q3 · Vạch đỏ: trung vị · Râu: các điểm trong ngưỡng 1,5 × IQR · Chấm: điểm ngoài ngưỡng. Điểm ngoài ngưỡng chưa chắc là dữ liệu lỗi.</p>`;
 }else{
  body=`<div class="content-grid equal">${panel('Số tin theo khu vực','Tối đa 8 khu vực có nhiều tin nhất',barChart(rows,'location',{limit:8}),{id:'eda-location',download:true})}${panel('Số tin theo nhiên liệu','Tính trên phần dữ liệu đang lọc',barChart(rows,'fuel',{labelMap:FUEL_LABELS}),{id:'eda-fuel',download:true})}</div><div class="content-grid equal">${panel('Số tin theo năm sản xuất','Tối đa 8 năm có nhiều tin nhất',barChart(rows,'year',{limit:8}),{id:'eda-year',download:true})}${panel('Số tin theo kiểu thân xe','Tối đa 8 nhóm có nhiều tin nhất',barChart(rows,'body_type',{limit:8,labelMap:BODY_LABELS}),{id:'eda-body',download:true})}</div><div class="callout">${icon('info')}<p>Độ phủ phản ánh mẫu thu thập. Số tin theo hãng hoặc khu vực không đại diện trực tiếp cho thị phần hay tổng lượng xe trên thị trường.</p></div>`;
 }
 return heading('PHÂN TÍCH KHÁM PHÁ','Đặt câu hỏi cho dữ liệu','So sánh phân bố, tìm mối liên hệ và kiểm tra độ phủ. Biểu đồ thay đổi theo dataset và bộ lọc.')+`<div class="section-tabs" role="tablist" aria-label="Nhóm phân tích EDA">${tabs}</div>${body}`+panel('Thống kê mô tả','Tính trên phần dữ liệu đang lọc; ô trống không được điền thay thế',numericTable(rows));
}
function excludedTable(){
 const all=state.data.excluded_rows,rows=all.filter(r=>!state.excludedReason||(r.reasons||[]).includes(state.excludedReason));const pageSize=10,pages=Math.max(1,Math.ceil(rows.length/pageSize));state.excludedPage=Math.max(1,Math.min(pages,state.excludedPage));const start=(state.excludedPage-1)*pageSize;
 return `<div class="table-toolbar"><div class="field compact-field"><label for="excluded-reason">Lý do loại</label><select id="excluded-reason" data-excluded-reason>${option('','Tất cả lý do',state.excludedReason)}${Object.keys(state.data.quality.excluded_by_reason||{}).map(k=>option(k,REASON_LABELS[k]||k,state.excludedReason)).join('')}</select></div><button class="button button-secondary" type="button" data-action="export-excluded">${icon('download')}Tải quan sát bị loại</button></div><p class="table-description">Toàn bộ dataset · ${int(rows.length)} / ${int(all.length)} quan sát bị loại. Bảng này dùng bộ lọc lý do riêng; bộ lọc tin hợp lệ bên trên không áp dụng.</p>${rows.length?`<div class="table-wrap"><table class="data-table"><thead><tr><th>Tin / quan sát</th><th>Năm</th><th class="text-right">Giá · triệu</th><th>Lý do loại</th></tr></thead><tbody>${rows.slice(start,start+pageSize).map(r=>`<tr><td><button class="vehicle-title" type="button" data-action="excluded-detail" data-id="${e(r.observation_id)}">${e([r.brand,r.model].filter(Boolean).join(' ')||r.title||'Chưa đủ thông tin xe')}</button><span class="vehicle-subtitle">${e(r.source||'Chưa rõ nguồn')} · ID ${e(r.listing_id||'chưa rõ')}</span></td><td>${num(r.year)}</td><td class="text-right">${isPresent(r.price)?num(r.price/1e6):'—'}</td><td>${(r.reasons||[]).map(k=>`<span class="reason-tag">${e(REASON_LABELS[k]||k)}</span>`).join('')}</td></tr>`).join('')}</tbody></table></div><div class="table-footer"><span>${int(rows.length)} quan sát</span>${pagination(state.excludedPage,rows.length,pageSize,'excluded-page')}</div>`:'<div class="empty-state"><h3>Không có quan sát cho lý do này</h3></div>'}`;
}
function renderQuality(rows){
 const m=state.data.manifest,q=state.data.quality,all=state.data.rows,flagged=rows.filter(r=>reviewFlags(r).length),engineNA=rows.filter(r=>r.engine_capacity_status==='not_applicable').length,engineMissing=rows.filter(r=>r.engine_capacity_status==='missing').length;
 const pipeline=`<div class="pipeline">${[['Quan sát đầu vào',m.input_observations,'Tất cả các snapshot nguồn'],['Tin hợp lệ được giữ',m.accepted,'Mới nhất theo nguồn / ID tin'],['Quan sát bị loại',m.excluded,'Có thể có nhiều lý do loại']].map(([l,n,note])=>`<div class="pipeline-step"><span>${l}</span><strong class="pipeline-count">${int(n)}</strong><small>${note}</small></div>`).join('')}</div>`;
 const rules=`<ol class="rule-list"><li><strong>Chuẩn hóa đơn vị</strong><span>Giá VND, quãng đường km và dung tích lít.</span></li><li><strong>Giữ đúng phạm vi</strong><span>Xe đã qua sử dụng, từ 4 đến 9 chỗ, năm hợp lệ.</span></li><li><strong>Loại trùng theo tin</strong><span>Cùng nguồn / ID tin: giữ quan sát hợp lệ mới nhất.</span></li><li><strong>Gắn cờ để rà soát</strong><span>Tuổi ≥ 2 năm và kilomet &lt; 1.000; không tự nhân kilomet.</span></li></ol>`;
 const fullStats=panel('Luồng chuẩn bị dataset','Toàn bộ phiên bản · Không thay đổi khi lọc tin hợp lệ',pipeline);
 const tabs=`<div class="section-tabs" role="tablist" aria-label="Bản ghi chất lượng"><button class="tab-button" role="tab" aria-selected="${state.qualityTab==='review'}" data-action="quality-tab" data-tab="review">Tin cần rà soát (${int(flagged.length)})</button><button class="tab-button" role="tab" aria-selected="${state.qualityTab==='excluded'}" data-action="quality-tab" data-tab="excluded">Quan sát bị loại (${int(m.excluded)})</button></div>`;
 const mileageReview=rows.some(r=>r.mileage_status)?panel('Rà soát kilomet','Số liệu theo bộ lọc hiện tại',`<div class="mini-pipeline"><div><span>Dùng trong EDA</span><strong>${int(rows.filter(r=>isPresent(r.mileage_for_analysis)).length)}</strong></div><div><span>0 km chưa xác minh</span><strong>${int(rows.filter(r=>r.mileage_status==='zero_unverified').length)}</strong></div><div><span>Có ước lượng riêng</span><strong>${int(rows.filter(r=>isPresent(r.mileage_estimated)).length)}</strong></div></div><p class="chart-caption">Kilomet nguồn vẫn được giữ. Thống kê và biểu đồ kilomet dùng giá trị qua sàng lọc; số ước lượng không tự đưa vào biểu đồ. Mở chi tiết từng tin để đối chiếu.</p>`):'';
 return heading('HIỂU ĐỘ TIN CẬY CỦA MẪU','Chất lượng dữ liệu','Xem các quy tắc xử lý, dữ liệu thiếu và những trường hợp cần kiểm tra trước khi diễn giải.')+fullStats+
 `<div class="content-grid equal">${panel('Vì sao các quan sát bị loại?','Toàn bộ dataset · Một quan sát có thể có nhiều lý do',reasonsChart(q.excluded_by_reason),{id:'quality-reasons',download:true,scope:'dataset'})}${panel('Quy tắc đang áp dụng','Chất lượng được kiểm tra trước khi xuất dataset',rules)}</div>`+
 `<div class="section-heading"><div><p class="eyebrow">PHẦN DỮ LIỆU ĐANG LỌC</p><h2>Thiếu dữ liệu và cờ rà soát</h2></div><span class="status-badge">${int(rows.length)} tin</span></div><div class="metric-grid quality-metrics">${metric('Tin có cờ rà soát',int(flagged.length),`${pct(flagged.length,rows.length)} phần đang lọc`,'shield')}${metric('Thiếu loại người bán',int(rows.filter(r=>!isPresent(r.seller_type)).length),'Chưa xác định cá nhân hay đại lý','car')}${metric('Xe điện · dung tích không áp dụng',int(engineNA),'Phân biệt với dữ liệu bị thiếu','info')}${metric('Thực sự thiếu dung tích',int(engineMissing),'Theo engine_capacity_status','info')}</div>`+
 mileageReview+panel('Các trường có ô trống','Phần dữ liệu đang lọc · Dung tích xe điện được tách nghĩa ở các chỉ số trên',missingnessChart(rows),{id:'quality-missing',download:true})+
 `<div class="callout callout-warning">${icon('info')}<p>Giá trị <strong>0 km</strong> khác với thiếu kilomet. Ô dung tích của xe điện là <strong>không áp dụng</strong>. Cờ kilomet thấp yêu cầu kiểm tra nguồn, chưa khẳng định bản ghi sai.</p></div><section class="panel"><div class="panel-header"><div><h2 class="panel-title">Kiểm tra từng trường hợp</h2><p class="panel-subtitle">Mở bản ghi để xem thông tin và lý do liên quan.</p></div></div>${tabs}${state.qualityTab==='review'?(flagged.length?vehicleTable(flagged,{review:true}):'<div class="empty-state"><h3>Không có tin gắn cờ trong phần đang lọc</h3><p>Điều này không đồng nghĩa mọi trường dữ liệu đều đã được xác minh.</p></div>'):excludedTable()}</section>`;
}
function saveFocus(){const el=document.activeElement;if(!el||!el.id)return null;return{id:el.id,start:el.selectionStart,end:el.selectionEnd};}
function restoreFocus(f){if(!f)return;const el=document.getElementById(f.id);if(el){el.focus({preventScroll:true});if(typeof f.start==='number'&&el.type!=='number')try{el.setSelectionRange(f.start,f.end);}catch{}}}
function emptyDatasetNotice(){
 const m=state.data.manifest,reasons=Object.entries(state.data.quality.excluded_by_reason||{}).sort((a,b)=>b[1]-a[1]);
 return `<section class="panel"><div class="panel-body" id="empty-dataset-notice" role="status"><h2>Dataset chưa có tin hợp lệ</h2><p>Đã xử lý ${int(m.input_observations)} quan sát đầu vào, giữ ${int(m.accepted)} tin và loại ${int(m.excluded)} quan sát. Chưa có mẫu đáp ứng điều kiện xe cũ 4–9 chỗ để tính thống kê hoặc vẽ biểu đồ.</p>${reasons.length?`<p>${reasons.map(([key,count])=>`${e(REASON_LABELS[key]||key)}: ${int(count)}`).join(' · ')}. Một quan sát có thể có nhiều lý do loại.</p>`:''}<p>Bạn có thể xem bản ghi bị loại, chọn dataset khác ở đầu trang hoặc xử lý thêm dữ liệu thô.</p><button class="button button-secondary" type="button" data-action="go-excluded">Xem ${int(m.excluded)} quan sát bị loại</button></div></section>`;
}
function render(){
 if(!state.data||state.loading)return;const focus=saveFocus(),rows=currentRows();crawlerUI.setVisible(state.page==='crawl');$('#dataset-meta').hidden=state.page==='crawl'||state.page==='model';if(state.page==='crawl'||state.page==='model')$('#filter-panel').hidden=true;else{renderFilters(rows);if(state.data.rows.length)$('#filter-panel').insertAdjacentHTML('beforeend',`<div class="chart-controls"><label class="checkbox-label"><input type="checkbox" data-price-cohort ${state.priceCohort?'checked':''}> Tạm loại các tin giá đã rà soát</label>${state.priceCohort?`<span role="status">Đang dùng ${int(state.priceCohort.retained)} tin; tạm loại ${int(state.priceCohort.excluded.size)} tin đã duyệt.</span>`:'<span class="muted">Mặc định: toàn bộ tin được giữ trong dataset gốc.</span>'}</div>`);renderMeta();}$('#current-page-label').textContent=labels[state.page];
 document.querySelectorAll('[data-page]').forEach(el=>{if(el.dataset.page===state.page)el.setAttribute('aria-current','page');else el.removeAttribute('aria-current');});
 disposeCharts();$('#page-content').innerHTML=state.page==='crawl'?crawlerUI.render():state.page==='model'?modelUI.render(state.data.id,state.data.originalRows):!state.data.rows.length?(state.page==='quality'?emptyDatasetNotice()+renderQuality(rows):emptyDatasetNotice()):state.page==='overview'?renderOverview(rows):state.page==='explore'?renderExplore(rows):state.page==='eda'?renderEda(rows):renderQuality(rows);
 disposeCharts=mountChartInteractions($('#page-content'));
 if(state.page==='crawl')crawlerUI.updateDom();document.querySelectorAll('[data-action="export-csv"]').forEach(b=>{b.disabled=!rows.length;b.hidden=state.page==='crawl';});restoreFocus(focus);
}
function toast(message){const el=$('#toast');el.textContent=message;el.hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>{el.hidden=true;},4200);}
function download(content,type,name){const blob=content instanceof Blob?content:new Blob([content],{type});const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),2000);}
function exportCsv(excluded=false){if(!state.data)return;const rows=excluded?state.data.excluded_rows.filter(r=>!state.excludedReason||(r.reasons||[]).includes(state.excludedReason)):currentRows();if(!rows.length)return toast('Không có bản ghi để tải.');const fields=excluded?[...exportFields,'reasons','validation_errors']:exportFields;download(buildCsv(rows,fields),'text/csv;charset=utf-8',`${state.data.id}-${excluded?'excluded':'filtered'}-${rows.length}.csv`);toast(`Đã xuất ${int(rows.length)} ${excluded?'quan sát':'tin'} ra CSV.`);}
async function exportChart(id){
 const container=document.getElementById(id),svg=container?.querySelector('svg');
 if(!svg)return toast('Chưa có biểu đồ để tải.');
 let url;
 try{
  const clone=svg.cloneNode(true),box=svg.viewBox.baseVal;
  clone.setAttribute('xmlns','http://www.w3.org/2000/svg');
  clone.querySelectorAll('text').forEach(t=>t.setAttribute('font-family','Arial, sans-serif'));
  clone.querySelectorAll('.scatter-point').forEach(t=>t.setAttribute('r',getComputedStyle(svg).getPropertyValue('--chart-point-radius')||'3.7'));
  clone.querySelectorAll('[data-plot-content] line,[data-plot-content] rect').forEach(t=>t.setAttribute('vector-effect','non-scaling-stroke'));
  clone.setAttribute('width',box.width);clone.setAttribute('height',box.height);
  const blob=new Blob([new XMLSerializer().serializeToString(clone)],{type:'image/svg+xml;charset=utf-8'});
  url=URL.createObjectURL(blob);const img=new Image();
  await new Promise((resolve,reject)=>{img.onload=resolve;img.onerror=reject;img.src=url;});
  const canvas=document.createElement('canvas');canvas.width=box.width*2;canvas.height=(box.height+90)*2;
  const ctx=canvas.getContext('2d');ctx.scale(2,2);ctx.fillStyle='white';ctx.fillRect(0,0,box.width,box.height+90);
  ctx.fillStyle='#073563';ctx.font='bold 17px Arial';ctx.fillText(container.dataset.title||'Car Data Lab',24,29,box.width-48);
  ctx.drawImage(img,0,45,box.width,box.height);ctx.fillStyle='#617184';ctx.font='11px Arial';
  const scope=container.dataset.scope==='trend'?state.trendExportScope:container.dataset.scope==='dataset'?`${state.data.manifest.excluded} quan sát bị loại · toàn bộ dataset`:`${currentRows().length} tin đang lọc · Giá rao bán`;
  ctx.fillText(`${state.data.id} · ${scope}`,24,box.height+71,box.width-48);
  const png=await new Promise(resolve=>canvas.toBlob(resolve,'image/png'));
  if(!png)throw new Error('Không tạo được PNG');
  download(png,'image/png',`${id}-${state.data.id}.png`);toast('Đã tải biểu đồ PNG.');
 }catch(err){console.error(err);toast('Không xuất được biểu đồ. Vui lòng thử lại.');}
 finally{if(url)URL.revokeObjectURL(url);}
}
function detailItem(label,value){return `<div class="detail-item"><dt class="detail-label">${e(label)}</dt><dd class="detail-value">${value}</dd></div>`;}
function openDrawer(row,excluded=false){
 lastFocus=document.activeElement;state.drawer=row;const url=safeUrl(row.url),engine=row.engine_capacity_status==='not_applicable'?'Không áp dụng · xe điện':isPresent(row.engine_capacity_l)?`${num(row.engine_capacity_l)} lít`:'Thiếu thông tin';
 const details=[['Hãng / dòng xe',e([row.brand,row.model].filter(Boolean).join(' ')||'Chưa rõ')],['Năm sản xuất',num(row.year)],['Tuổi tại quan sát',isPresent(row.car_age)?`${num(row.car_age)} năm`:'Chưa xác định'],['Giá rao bán',isPresent(row.price)?e(money(row.price))+' đồng':'Thiếu thông tin'],['Quãng đường',isPresent(row.mileage)?`${num(row.mileage)} km`:'Thiếu thông tin'],['Kilomet / năm',isPresent(row.mileage_per_year)?`${num(row.mileage_per_year)} km/năm`:'Không tính được'],['Khu vực',e(row.location||'Chưa rõ')],['Nhiên liệu',e(FUEL_LABELS[row.fuel]||row.fuel||'Chưa rõ')],['Hộp số',e(TRANSMISSION_LABELS[row.transmission]||row.transmission||'Chưa rõ')],['Số chỗ',num(row.seats)],['Dung tích động cơ',e(engine)],['Loại người bán',e(row.seller_type==='dealer'?'Đại lý / salon':row.seller_type==='individual'?'Cá nhân':'Chưa rõ')],['Phiên bản',e(row.trim||'Chưa rõ')],['Nguồn / ID tin',e(`${row.source||'Chưa rõ'} / ${row.listing_id||'Chưa rõ'}`)],['Thời gian quan sát',e(datetime(row.crawl_time))],['Ngày đăng',e(date(row.posted_at))]];
 if(row.brand_review_method)details.splice(1,0,['Hãng gốc',e(row.brand_original||'Chưa rõ')],['Cách xử lý hãng',e(row.brand_review_method)]);
 if(row.mileage_status){const labels={missing:'Thiếu kilomet',zero_unverified:'0 km chưa xác minh',conflict:'Mâu thuẫn với mô tả',high_annual_review:'Kilomet/năm cao cần kiểm tra',high_young_review:'Xe tuổi 0–1 có kilomet cao',low_review:'Kilomet thấp cần kiểm tra',observed:'Được dùng trong EDA',observed_young:'Xe tuổi 0–1'};details.splice(5,0,['Trạng thái kilomet',e(labels[row.mileage_status]||row.mileage_status)],['Kilomet nguồn',isPresent(row.mileage_original)?`${num(row.mileage_original)} km`:'Thiếu thông tin'],['Kilomet từ mô tả',isPresent(row.mileage_description)?`${num(row.mileage_description)} km`:'Không có giá trị bổ sung'],['Kilomet ước lượng',isPresent(row.mileage_estimated)?`${num(row.mileage_estimated)} km · trung vị ${int(row.mileage_estimate_n)} tin tương tự`:'Không đủ căn cứ ước lượng']);}
 if(isPresent(row.new_car_reference_price)){const ref=safeUrl(row.new_car_reference_url);details.push(['Giá xe mới tham khảo',`${e(money(row.new_car_reference_price))} đồng · ${e(row.new_car_reference_date||'')}${ref?` · <a href="${e(ref)}" target="_blank" rel="noopener noreferrer">Nguồn tham khảo</a>`:''}`]);}
 $('#drawer-root').innerHTML=`<div class="drawer-backdrop" data-action="close-drawer"></div><section class="drawer" role="dialog" aria-modal="true" aria-labelledby="drawer-title" tabindex="-1"><div class="drawer-header"><div><span class="eyebrow">${excluded?'QUAN SÁT BỊ LOẠI':'CHI TIẾT TIN RAO'}</span><h2 id="drawer-title">${e([row.brand,row.model].filter(Boolean).join(' ')||'Thông tin quan sát')}</h2></div><button class="icon-button" type="button" data-action="close-drawer" aria-label="Đóng chi tiết">${icon('close')}</button></div><div class="drawer-body">${row.title?`<p class="detail-original-title">${e(row.title)}</p>`:''}${descriptionNotice(row)}${excluded?`<div class="callout callout-warning"><p><strong>Lý do loại</strong><br>${(row.reasons||[]).map(k=>e(REASON_LABELS[k]||k)).join(' · ')}${(row.validation_errors||[]).length?`<br>${row.validation_errors.map(e).join('; ')}`:''}</p></div>`:''}<dl class="detail-grid">${details.map(([l,v])=>detailItem(l,v)).join('')}</dl><div class="formula"><strong>Cách tính</strong><p>Tuổi xe = năm quan sát − năm sản xuất.<br>Kilomet/năm = kilomet ÷ tuổi xe, khi tuổi &gt; 0 và có kilomet.</p></div>${url?`<a class="button button-secondary source-link" href="${e(url)}" target="_blank" rel="noopener noreferrer">Mở tin trên nguồn</a><p class="chart-caption">Tin nguồn có thể đã thay đổi hoặc ngừng hiển thị sau thời điểm quan sát.</p>`:''}</div></section>`;
 document.body.classList.add('drawer-open');$('.drawer button').focus();
}
function openAbout(){lastFocus=document.activeElement;$('#drawer-root').innerHTML=`<div class="drawer-backdrop" data-action="close-drawer"></div><section class="drawer" role="dialog" aria-modal="true" aria-labelledby="drawer-title" tabindex="-1"><div class="drawer-header"><h2 id="drawer-title">Về Car Data Lab</h2><button class="icon-button" data-action="close-drawer" aria-label="Đóng">${icon('close')}</button></div><div class="drawer-body"><p>Đồ án Khoa học dữ liệu · Nhóm 16. Giao diện giúp khám phá dataset tin rao bán ô tô đã qua sử dụng, 4–9 chỗ.</p><h3>Thành viên thực hiện</h3><p>Lê Quang Lợi · 20235767<br>Ngô Thanh Thảo · 20235837<br>Nguyễn Thị Khánh Vân · 20235869</p><h3>Quy trình</h3><p>Thu thập tin → chuẩn hóa → kiểm tra hợp lệ → chọn quan sát hợp lệ mới nhất theo nguồn/ID → thống kê và EDA.</p><h3>Phạm vi diễn giải</h3><p>Đơn vị đếm là tin hoặc quan sát, chưa xác minh mỗi tin là một xe duy nhất. Giá là giá rao bán. Dữ liệu có thể tập trung theo hãng và khu vực.</p><h3>Kiểm tra phiên bản</h3><p>Trước khi xuất dữ liệu cho giao diện, chương trình kiểm tra fingerprint của manifest và SHA-256 của hai CSV chính. Giao diện không kiểm tra lại toàn bộ HTML lưu trữ.</p><h3>Công nghệ</h3><p>Python, Requests, Beautiful Soup, SQLite, NumPy, Matplotlib; giao diện HTML, CSS và JavaScript.</p><p class="chart-caption">Trang Thu thập dữ liệu cần server Python trên máy. Sau khi xử lý bằng giao diện, danh sách dataset tự cập nhật. Bản website tĩnh là ảnh chụp dữ liệu tại thời điểm xuất.</p></div></section>`;document.body.classList.add('drawer-open');$('.drawer button').focus();}
function closeDrawer(){state.drawer=null;$('#drawer-root').innerHTML='';document.body.classList.remove('drawer-open');if(lastFocus?.isConnected)lastFocus.focus({preventScroll:true});}
function applyFilters(){state.tablePage=1;render();}
async function setPriceCohort(enabled,control){
 if(!enabled){state.priceCohort=null;applyFilters();return;}
 const dataset=state.data,sequence=loadSequence;if(!dataset)return;
 control.disabled=true;
 try{
  const policy=await fetchJson(`./api/price-policy?dataset_id=${encodeURIComponent(dataset.id)}`,{cache:'no-store',timeoutMs:30000});
  if(state.data!==dataset||sequence!==loadSequence)return;
  state.priceCohort=validatePriceCohort(dataset,policy);state.tablePage=1;render();
 }catch(error){if(state.data===dataset&&sequence===loadSequence){state.priceCohort=null;render();toast(`Không áp dụng được tập rà soát giá: ${error.message}`);}}
}
function descriptionNotice(row){
 const review=reviewFlags(row),filled=(row.quality_flags||[]).filter(flag=>flag.startsWith('description_filled_'));
 return (review.length?`<div class="callout callout-warning"><p><strong>Cần rà soát dữ liệu</strong><br>${review.map(flag=>e(qualityFlagLabel(flag))).join('<br>')}</p></div>`:'')+
  (filled.length?`<div class="callout"><p><strong>Thông tin bổ sung từ mô tả</strong><br>${filled.map(flag=>e(qualityFlagLabel(flag))).join('<br>')}<br>Chi tiết trích xuất được lưu trong description_audit.csv của dataset.</p></div>`:'')+
  ((row.quality_flags||[]).includes('price_corrected_from_description')?`<div class="callout"><p><strong>Giá đã được đối chiếu với mô tả</strong><br>Giá trước và sau xử lý, lý do và bằng chứng được lưu trong price_audit.csv của dataset.</p></div>`:'');
}
async function loadDataset(id){
 datasetController?.abort();datasetController=new AbortController();const signal=datasetController.signal;
 const sequence=++loadSequence;clearTimeout(inputTimer);state.loading=true;state.data=null;closeDrawer();$('#dataset-select').value=id;$('#dataset-meta').textContent='';$('#filter-panel').hidden=true;$('#page-content').innerHTML='<div class="loading-state"><div class="loading-spinner" aria-hidden="true"></div><h2>Đang đọc dataset</h2><p>Chuẩn bị bảng dữ liệu và thống kê…</p></div>';document.querySelectorAll('[data-action="export-csv"]').forEach(b=>{b.disabled=true;});
 try{let data=cache.get(id);if(!data){data=await fetchJson(`./data/${encodeURIComponent(id)}.json`,{signal});if(!Array.isArray(data.rows)||data.id!==id)throw new Error('Dataset không đúng định dạng.');data=reviewBrands(data);cache.set(id,data);}if(sequence!==loadSequence)return;state.data=data;state.priceCohort=null;state.trendScope=id===RESEARCH_DATASET?'train':'all';state.trendSelected=null;state.trendCandidate='';state.trendStatus='idle';state.trendIds=null;state.trendError='';if(state.page==='eda'&&state.edaTab==='trend')ensureTrendCohort();state.filters=initialFilters();state.tablePage=1;state.excludedPage=1;state.excludedReason='';state.loading=false;render();}catch(err){if(sequence!==loadSequence)return;state.loading=false;$('#page-content').innerHTML=`<div class="error-state" role="alert"><h1>Chưa mở được dataset</h1><p>${e(err.message)}</p><button class="button button-primary" data-action="retry-dataset" data-id="${e(id)}">Thử lại</button></div>`;}
}
async function refreshDatasetIndex(){
 const data=await fetchJson('./data/index.json',{cache:'no-store'});
 if(!Array.isArray(data.datasets)||!data.datasets.length)throw new Error('Chưa có dataset để phân tích.');
 const previous=state.data?.id;
 state.index=data;
 $('#dataset-select').innerHTML=data.datasets.map(d=>`<option value="${e(d.id)}">${int(d.accepted)} tin · ${date(d.observation_time?.max)} · ${d.snapshot_count} lần crawl</option>`).join('');
 $('#dataset-select').disabled=false;
 $('#dataset-select').value=data.datasets.some(d=>d.id===previous)?previous:data.default_dataset_id||data.datasets[0].id;
}
async function init(){
 $('#dataset-select').disabled=true;
 $('#dataset-select').innerHTML='<option>Đang tải dataset…</option>';
 $('#page-content').innerHTML='<div class="loading-state"><div class="loading-spinner" aria-hidden="true"></div><h1>Đang mở không gian dữ liệu</h1><p>Đang kết nối với máy chủ dashboard…</p></div>';
 try{
  await refreshDatasetIndex();
  await loadDataset(state.index.default_dataset_id||state.index.datasets[0].id);
 }catch(err){
  $('#dataset-select').innerHTML='<option>Chưa tải được dataset</option>';
  $('#page-content').innerHTML=`<div class="error-state" role="alert"><h1>Không tải được dữ liệu</h1><p>${e(err.message)}</p><p>Chạy <code>python -m car_data dashboard</code> từ thư mục dự án, giữ terminal mở rồi truy cập địa chỉ được in trong terminal.</p><button class="button button-primary" data-action="reload">Thử lại</button></div>`;
 }
}

document.addEventListener('click',event=>{
 const point=event.target.closest('[data-row-id]');if(point&&state.data){const row=state.data.rows.find(r=>r.observation_id===point.dataset.rowId);if(row)openDrawer(row);return;}
 const control=event.target.closest('[data-action]');if(!control||control.disabled)return;const action=control.dataset.action;
 if(action.startsWith('crawl-')){crawlerUI.handleAction(control).catch(err=>toast(err.message));return;}
 if(action==='reset-filters'){clearTimeout(inputTimer);state.filters=initialFilters();applyFilters();}
 else if(action==='toggle-filters'){state.filtersExpanded=!state.filtersExpanded;render();}
 else if(action==='remove-filter'){state.filters[control.dataset.key]='';if(control.dataset.key==='brand')state.filters.model='';applyFilters();}
 else if(action==='sort'){const key=control.dataset.key;if(state.sort===key)state.direction=state.direction==='asc'?'desc':'asc';else{state.sort=key;state.direction='asc';}render();}
 else if(action==='table-page'){state.tablePage=Number(control.dataset.page);render();}
 else if(action==='excluded-page'){state.excludedPage=Number(control.dataset.page);render();}
 else if(action==='eda-tab'){state.edaTab=control.dataset.tab;if(state.edaTab==='trend')ensureTrendCohort();render();}
 else if(action==='trend-add'){if(state.trendCandidate&&state.trendSelected.length<3&&!state.trendSelected.includes(state.trendCandidate)){state.trendSelected.push(state.trendCandidate);state.trendCandidate='';render();}}
 else if(action==='trend-remove'){state.trendSelected.splice(Number(control.dataset.trendIndex),1);render();}
 else if(action==='trend-clear-vehicle-filters'){state.filters.brand='';state.filters.model='';applyFilters();}
 else if(action==='trend-retry'){state.trendStatus='idle';ensureTrendCohort();render();}
 else if(action==='quality-tab'){state.qualityTab=control.dataset.tab;state.tablePage=1;render();}
 else if(action==='detail'||action==='excluded-detail'){const row=(action==='detail'?state.data.rows:state.data.excluded_rows).find(r=>r.observation_id===control.dataset.id);if(row)openDrawer(row,action==='excluded-detail');}
 else if(action==='close-drawer')closeDrawer();
 else if(action==='about')openAbout();
 else if(action==='export-csv')exportCsv();
 else if(action==='export-excluded')exportCsv(true);
 else if(action==='export-chart')exportChart(control.dataset.chartId);
 else if(action==='go-quality')location.hash='quality';
 else if(action==='go-excluded'){state.qualityTab='excluded';state.page='quality';location.hash='quality';render();}
 else if(action==='toggle-nav'){document.body.classList.toggle('nav-open');control.setAttribute('aria-expanded',String(document.body.classList.contains('nav-open')));}
 else if(action==='close-nav'){document.body.classList.remove('nav-open');$('.mobile-menu-button').setAttribute('aria-expanded','false');}
 else if(action==='reload')init();
 else if(action==='retry-dataset')loadDataset(control.dataset.id);
});
document.addEventListener('change',event=>{
 const el=event.target;if(crawlerUI.handleInput(el))return;if(el.id==='dataset-select')loadDataset(el.value);
 else if(el.dataset.filter){state.filters[el.dataset.filter]=el.value;if(el.dataset.filter==='brand')state.filters.model='';applyFilters();}
 else if(el.hasAttribute('data-trend-scope')){state.trendScope=el.value;state.trendSelected=null;state.trendCandidate='';if(el.value==='train')ensureTrendCohort();render();}
 else if(el.hasAttribute('data-trend-candidate')){state.trendCandidate=el.value;render();}
 else if(el.hasAttribute('data-page-size')){state.pageSize=Number(el.value);state.tablePage=1;render();}
 else if(el.hasAttribute('data-scatter-field')){state.scatterField=el.value;render();}
 else if(el.hasAttribute('data-mileage-estimates')){state.showMileageEstimates=el.checked;render();}
 else if(el.hasAttribute('data-price-cohort')){setPriceCohort(el.checked,el);}
 else if(el.hasAttribute('data-box-field')){state.boxField=el.value;render();}
 else if(el.hasAttribute('data-price-focus')){state.priceFocus=el.checked;render();}
 else if(el.hasAttribute('data-excluded-reason')){state.excludedReason=el.value;state.excludedPage=1;render();}
});
document.addEventListener('input',event=>{if(crawlerUI.handleInput(event.target))return;if(event.target.hasAttribute('data-search')){clearTimeout(inputTimer);const value=event.target.value;inputTimer=setTimeout(()=>{state.filters.q=value;applyFilters();},180);}});
document.addEventListener('submit',event=>{if(event.target.id==='crawl-form'){event.preventDefault();crawlerUI.start().catch(err=>toast(err.message));}});
document.addEventListener('keydown',event=>{if(event.key==='Escape'){closeDrawer();document.body.classList.remove('nav-open');$('.mobile-menu-button').setAttribute('aria-expanded','false');}if(event.key==='Tab'&&document.body.classList.contains('drawer-open')){const focusable=[...$('.drawer').querySelectorAll('button,a[href],input,select,[tabindex="0"]')].filter(el=>!el.disabled),first=focusable[0],last=focusable.at(-1);if(event.shiftKey&&document.activeElement===first){event.preventDefault();last.focus();}else if(!event.shiftKey&&document.activeElement===last){event.preventDefault();first.focus();}}});
window.addEventListener('model-results-loaded',event=>{if(state.page==='model'&&state.data?.id===event.detail)render();});
document.addEventListener('submit',event=>{if(event.target.id==='model-predict-form'){event.preventDefault();modelUI.predict(event.target,state.data.id);}});
window.addEventListener('hashchange',()=>{state.page=labels[location.hash.slice(1)]?location.hash.slice(1):'overview';document.body.classList.remove('nav-open');$('.mobile-menu-button').setAttribute('aria-expanded','false');render();window.scrollTo({top:0,behavior:'instant'});});
init();
