import {escapeHtml as e,REASON_LABELS} from './data-utils.js';

const number=new Intl.NumberFormat('vi-VN');
const n=value=>number.format(Number(value)||0);
const activeStatuses=new Set(['queued','running','stopping']);
const sourceLabels={all:'Cả 3 nguồn · chạy đồng thời',bonbanh:'Bonbanh',chotot:'Chợ Tốt',oto:'Oto.com.vn'};
const time=value=>{if(!value)return '—';const date=new Date(value);return Number.isNaN(+date)?'—':new Intl.DateTimeFormat('vi-VN',{timeZone:'Asia/Bangkok',dateStyle:'short',timeStyle:'short'}).format(date);};
const statusLabels={queued:'Đang chờ',running:'Đang chạy',stopping:'Đang dừng và lưu',completed:'Đã hoàn thành',stopped:'Đã dừng',failed:'Có lỗi',complete:'Hoàn tất',paused:'Tạm dừng',interrupted:'Đã dừng',blocked:'Nguồn chặn truy cập',unavailable:'Nguồn tạm quá tải',completed_with_errors:'Hoàn tất, có URL lỗi',active:'Đang chạy',archived:'Dữ liệu lưu trữ',imported:'CSV lưu trữ'};
function prepareSummary(job){const result=job?.result||{},version=result.index?.datasets?.find(d=>d.id===result.dataset_id)||{};return {...version,...result};}
function jobStatus(job){if(job?.type==='prepare'&&job.status==='completed'&&prepareSummary(job).accepted===0)return 'Hoàn thành · 0 tin hợp lệ';const sourceStatus=job?.result?.status;if(job?.type==='crawl'&&['blocked','unavailable','completed_with_errors','paused'].includes(sourceStatus))return statusLabels[sourceStatus];return statusLabels[job?.status]||job?.status||'Chưa có tiến trình';}
function statusClass(status){if(['running','queued','stopping','active'].includes(status))return 'status-running';if(['failed','blocked','unavailable','completed_with_errors'].includes(status))return 'status-error';if(['paused','interrupted','stopped','archived','imported'].includes(status))return 'status-paused';return 'status-good';}

export class CrawlerUI {
 constructor({onDatasetReady,onOpenDataset,notify}){
  this.onDatasetReady=onDatasetReady;this.onOpenDataset=onOpenDataset;this.notify=notify;
  this.snapshot=null;this.available=null;this.error='';this.requestError='';this.pending=false;this.visible=false;this.timer=null;this.polling=false;
  this.form={source:'all',max_pages:'30',delay:'0.5',resume:'',retry_failed:false,prepareRun:''};
  this.completed=new Set();this.prepareOptions='';
 }
 get busy(){return this.pending||!!this.snapshot?.active_job&&activeStatuses.has(this.snapshot.active_job.status);}
 setVisible(visible){const changed=this.visible!==visible;this.visible=visible;if(visible&&changed)this.poll();if(!visible&&!this.snapshot?.active_job){clearTimeout(this.timer);this.timer=null;}}
 async poll(){
  if(this.polling)return;clearTimeout(this.timer);this.polling=true;
  try{
   const response=await fetch('./api/crawler/state',{cache:'no-store'});
   if(response.status===404||response.status===405){this.available=false;this.error='Chức năng thu thập cần dashboard chạy bằng Python trên máy của bạn.';return;}
   if(!response.ok)throw new Error(`Không đọc được trạng thái thu thập (HTTP ${response.status}).`);
   const data=await response.json();
   if(data.available!==true||typeof data.token!=='string')throw new Error('Server chưa hỗ trợ chức năng thu thập dữ liệu.');
   this.snapshot=data;this.available=true;this.error='';
   for(const job of data.jobs||[data.last_job].filter(Boolean)){
    if(job.type==='prepare'&&job.status==='completed'&&job.result?.dataset_id&&!this.completed.has(job.id)){
     this.completed.add(job.id);
     try{await this.onDatasetReady(job.result.dataset_id,job.result.index,prepareSummary(job));}
     catch(err){this.requestError='Dataset đã được tạo nhưng danh sách chưa cập nhật. Bấm làm mới để thử lại.';this.completed.delete(job.id);}
    }
   }
  }catch(err){this.error=err.message;}
  finally{
   this.polling=false;this.updateDom();
   if((this.visible||this.snapshot?.active_job)&&this.available!==false)this.timer=setTimeout(()=>this.poll(),this.error?5000:2000);
  }
 }
 async post(path,payload){
  if(!this.available||!this.snapshot?.token)throw new Error('Chưa kết nối được với server thu thập. Bấm làm mới để kết nối lại.');
  const response=await fetch(`./api/crawler/${path}`,{method:'POST',headers:{'Content-Type':'application/json','X-Dashboard-Token':this.snapshot.token},body:JSON.stringify(payload)});
  const result=await response.json().catch(()=>({error:'Server trả về phản hồi không hợp lệ.'}));
  if(!response.ok)throw new Error(result.error||`Không thực hiện được thao tác (HTTP ${response.status}).`);
  return result;
 }
 async start(){
  const form=document.getElementById('crawl-form');if(!form?.reportValidity()||this.busy)return;
  const request={source:this.form.source,max_pages:null,delay:Number(this.form.delay)};
  if(this.form.resume){request.resume=this.form.resume;request.retry_failed=this.form.retry_failed;}
  await this.submit('start',request,'Đã bắt đầu thu thập. Bạn có thể tiếp tục xem các trang phân tích.');
 }
 async prepare(){if(this.busy)return;await this.submit('prepare',this.form.prepareRun?{run_id:this.form.prepareRun}:{},'Đang chuẩn hóa, lọc và tạo dataset.');}
 async stop(){const job=this.snapshot?.active_job;if(!job||job.type!=='crawl'||job.status==='stopping')return;await this.submit('stop',{job_id:job.id},'Đã yêu cầu dừng. Chương trình sẽ lưu checkpoint và dữ liệu trước khi kết thúc.');}
 async submit(path,payload,message){
  if(this.pending)return;this.pending=true;this.requestError='';this.updateDom();
  try{const result=await this.post(path,payload);if(result.job){if(activeStatuses.has(result.job.status))this.snapshot.active_job=result.job;this.snapshot.last_job=result.job;}this.notify(message);}
  catch(err){this.requestError=err.message;this.notify(err.message);}
  finally{this.pending=false;this.updateDom();await this.poll();}
 }
 handleInput(target){
  const field=target.dataset.crawlField;if(!field)return false;
  if(field==='retry_failed')this.form.retry_failed=target.checked;else this.form[field]=target.value;
  if(field==='source')this.updateDom();
  return true;
 }
 async handleAction(control){
  const action=control.dataset.action;if(!action?.startsWith('crawl-'))return false;
  if(action==='crawl-start')await this.start();
  else if(action==='crawl-prepare')await this.prepare();
  else if(action==='crawl-stop')await this.stop();
  else if(action==='crawl-refresh'){this.available=null;this.error='';await this.poll();}
  else if(action==='crawl-resume'){
   const run=this.snapshot?.runs?.find(r=>r.run_id===control.dataset.runId);if(!run?.resumable||this.busy)return true;
   this.form.resume=run.run_id;this.form.source=run.source;this.form.retry_failed=false;this.requestError='';this.updateDom();
   document.getElementById('crawl-form')?.scrollIntoView({behavior:'auto',block:'center'});document.getElementById('crawl-start')?.focus();
  }else if(action==='crawl-new'){this.form.resume='';this.form.retry_failed=false;this.requestError='';this.updateDom();}
  else if(action==='crawl-open-dataset'){await this.onOpenDataset(control.dataset.datasetId);}
  else if(action==='crawl-open-exclusions'){await this.onOpenDataset(control.dataset.datasetId,{page:'quality',excluded:true});}
  return true;
 }
 render(){
  return `<div class="page-header"><div><p class="eyebrow">THU THẬP & CHUẨN BỊ DỮ LIỆU</p><h1>Bổ sung dữ liệu ngay tại đây</h1><p class="page-description">Chọn nguồn, theo dõi crawl và tạo dataset để tiếp tục phân tích. Tiến trình vẫn chạy khi bạn đổi trang trong dashboard.</p></div><button class="button button-secondary" type="button" data-action="crawl-refresh">Làm mới trạng thái</button></div>
   <div id="crawler-capability">${this.capabilityMarkup()}</div>
   <div class="crawl-grid">
    <div class="stack"><section class="panel"><div class="panel-header"><div><h2 class="panel-title">Cấu hình thu thập</h2><p class="panel-subtitle" id="crawl-mode-description">Không giới hạn số URL hay độ sâu phân trang.</p></div></div><div class="panel-body">
     <form class="crawl-form" id="crawl-form"><div id="crawl-resume-note"></div><div class="field"><label for="crawl-source">Nguồn dữ liệu</label><select id="crawl-source" data-crawl-field="source" data-crawl-input>${Object.entries(sourceLabels).map(([value,label])=>`<option value="${e(value)}" ${this.form.source===value?'selected':''}>${e(label)}</option>`).join('')}</select></div>
     <p class="crawl-note" id="crawl-all-note">Thu thập đồng thời cả ba nguồn và tiếp tục từ checkpoint mới nhất của từng nguồn.</p>
     <div class="crawl-config-grid"><div class="field" id="crawl-max-pages-field" hidden><label for="crawl-max-pages">Giới hạn URL mỗi lượt</label><input id="crawl-max-pages" data-crawl-field="max_pages" data-crawl-input type="number" min="1" step="1" disabled value="${e(this.form.max_pages)}"></div><div class="field"><label for="crawl-delay">Độ trễ mỗi nguồn · giây</label><input id="crawl-delay" data-crawl-field="delay" data-crawl-input type="number" min="0.5" max="60" step="0.5" required value="${e(this.form.delay)}"></div></div>
     <label class="checkbox-label" id="crawl-retry-label" ${this.form.resume?'':'hidden'}><input type="checkbox" data-crawl-field="retry_failed" data-crawl-input ${this.form.retry_failed?'checked':''}> Thử lại các URL lỗi khi tiếp tục</label>
     <p class="crawl-note">URL danh sách, chi tiết và lỗi đều được theo dõi. Crawler giữ robots.txt, cơ chế chờ và dừng khi nguồn chặn.</p><div class="crawl-actions"><button class="button button-primary" id="crawl-start" type="submit">Bắt đầu crawl</button></div></form>
    </div></section>
    <section class="panel"><div class="panel-header"><div><h2 class="panel-title">Chuẩn bị dataset</h2><p class="panel-subtitle">Chạy sau khi thu thập kết thúc.</p></div></div><div class="panel-body"><div class="crawl-form"><div class="field"><label for="prepare-run">Dữ liệu cần xử lý</label><select id="prepare-run" data-crawl-field="prepareRun" data-crawl-input><option value="">Tất cả dữ liệu thô cũ và mới</option></select></div><p class="crawl-note">Chuẩn hóa, lọc xe cũ 4–9 chỗ và loại trùng. Dataset tạo xong sẽ xuất hiện trong bộ chọn ở đầu trang.</p><button class="button button-secondary" id="crawl-prepare" type="button" data-action="crawl-prepare">Xử lý dữ liệu</button></div></div></section></div>
    <section class="panel job-card"><div class="panel-header"><div><h2 class="panel-title">Theo dõi tiến trình</h2><p class="panel-subtitle">Số liệu thực tế từ checkpoint và nhật ký.</p></div></div><div class="panel-body" id="crawler-activity">${this.activityMarkup()}</div></section>
   </div>
   <section class="panel run-history"><div class="panel-header"><div><h2 class="panel-title">Lịch sử các lần thu thập</h2><p class="panel-subtitle">Tiếp tục từ checkpoint hoặc chọn dữ liệu thô để xử lý.</p></div></div><div class="panel-body" id="crawler-history">${this.historyMarkup()}</div></section>
   <div class="crawl-help"><strong>Dữ liệu được lưu ở đâu?</strong><p>Kết quả crawl nằm trong <code>data/raw/</code> và <code>data/processed/</code>. Sau xử lý, dataset mới nằm trong <code>data/datasets/</code>. Giữ terminal dashboard chạy trong suốt tiến trình.</p></div>`;
 }
 capabilityMarkup(){
  if(this.available===false)return `<div class="callout crawl-capability-note"><p><strong>Mở bằng dashboard trên máy để thu thập dữ liệu</strong><br>${e(this.error)} Chạy <code>python -m car_data dashboard</code> rồi mở địa chỉ localhost được in trong terminal.</p></div>`;
  const error=this.requestError||this.error;
  if(error)return `<div class="callout callout-warning" role="alert"><p>${e(error)}</p></div>`;
  if(this.available===null)return '<div class="crawl-capability-note"><p>Đang kết nối với chức năng thu thập trên máy…</p></div>';
  if(this.snapshot?.history_warning)return '<div class="callout callout-warning" role="status"><p>Chưa đọc được lịch sử thu thập. Bấm làm mới sau khi tác vụ khác hoàn tất.</p></div>';
  return '';
 }
 activityMarkup(){
  const job=this.snapshot?.active_job||this.snapshot?.last_job;
  if(!job)return `<div class="empty-state"><h3>Chưa có tiến trình trong phiên này</h3><p>Chọn nguồn rồi bấm “Bắt đầu crawl”. Bạn cũng có thể xử lý dữ liệu thô đã có mà không cần crawl lại.</p></div>`;
  const summary=prepareSummary(job),empty=job.type==='prepare'&&job.status==='completed'&&summary.accepted===0;
  const progress=job.progress||{},busy=activeStatuses.has(job.status),outcome=empty?'paused':job.result?.status||job.status;
  const processed=(Number(progress.done)||0)+(Number(progress.failed)||0)+(Number(progress.skipped)||0);
  const canStop=job.type==='crawl'&&busy&&job.status!=='stopping';
  const counts=job.type==='prepare'?[['Trạng thái',busy?'Đang xử lý':'Đã kết thúc'],['Dataset',job.result?.dataset_id?'Đã tạo':busy?'Đang chuẩn bị':'Chưa tạo']]:[['URL đã xử lý',n(processed)],['Tin được lưu',n(progress.items)],['URL đang chờ',n(progress.pending)],['URL lỗi',n(progress.failed)]];
  const logs=(job.logs||[]).slice(-60);
  return `<div class="job-heading"><div><strong>${job.type==='prepare'?'Chuẩn hóa & tạo dataset':`Thu thập từ ${e(sourceLabels[job.source]||job.source||this.form.source)}`}</strong><p class="run-meta">Bắt đầu ${time(job.started_at||job.created_at)}${job.finished_at?` · Kết thúc ${time(job.finished_at)}`:''}</p></div><span class="status-badge ${statusClass(outcome)}">${e(jobStatus(job))}</span></div>
   ${job.run_id?`<p class="run-name">${e(job.run_id)}</p>`:''}
   <div class="job-progress">${counts.map(([label,value])=>`<div class="job-progress-item"><span>${label}</span><strong>${e(value)}</strong></div>`).join('')}</div>
   ${job.children?.length?`<div class="job-result">${job.children.map(child=>`<p><strong>${e(sourceLabels[child.source])}</strong>: ${n(child.stats?.items)} tin · ${n(child.stats?.pending)} URL chờ · ${e(statusLabels[child.status]||child.status)}</p>`).join('')}</div>`:''}
   ${job.type==='crawl'?'<p class="crawl-note">Bộ đếm gồm các tin đã lưu từ những lượt tiếp tục trước đó. URL trùng và ID tin trùng được bỏ qua; nhánh phân trang lặp nội dung sẽ dừng.</p>':''}
   ${job.status==='stopping'?'<p class="job-result">Đang dừng ở điểm an toàn và lưu dữ liệu. Yêu cầu tải trang hiện tại có thể cần thêm thời gian để kết thúc.</p>':''}
   ${job.error?`<div class="job-result error" role="alert">${e(job.error)}</div>`:''}
   ${job.type==='crawl'&&['blocked','unavailable'].includes(job.result?.status)?`<div class="job-result error">${job.result.status==='blocked'?'Nguồn đã chặn truy cập. Crawler đã dừng theo phản hồi của website.':'Nguồn đang quá tải hoặc tạm không khả dụng. Crawler đã lưu trạng thái để có thể tiếp tục sau.'}</div>`:''}
   ${job.type==='crawl'&&job.status==='completed'&&!['blocked','unavailable'].includes(job.result?.status)?'<div class="job-result">Đã lưu kết quả thu thập. Bấm “Xử lý dữ liệu” để đưa dữ liệu mới vào một dataset có phiên bản.</div>':''}
   ${job.type==='prepare'&&job.status==='completed'&&job.result?.dataset_id?this.prepareResultMarkup(summary):''}
   ${canStop?`<div class="crawl-actions"><button class="button button-danger" type="button" data-action="crawl-stop" ${this.pending?'disabled':''}>Dừng và lưu</button></div>`:''}
   <h3 class="job-log-title">Nhật ký gần nhất</h3><div class="job-log" role="log" aria-label="Nhật ký tiến trình" tabindex="0">${logs.length?logs.map(line=>`<div class="job-log-line"><time>${e(time(line.time))}</time> <span class="log-${e(String(line.level||'info').toLowerCase())}">${e(line.message||'')}</span></div>`).join(''):'<div class="job-log-line">Đang chờ bản ghi nhật ký…</div>'}</div>`;
 }
 prepareResultMarkup(summary){
  const empty=summary.accepted===0,known=Number.isInteger(summary.accepted);
  const reasons=Object.entries(summary.excluded_by_reason||{}).sort((a,b)=>b[1]-a[1]).map(([key,value])=>`${e(REASON_LABELS[key]||key)}: ${n(value)}`).join(' · ');
  return `<div class="job-result ${empty?'callout-warning':''}" ${empty?'role="status"':''}><strong>${empty?'Chưa có tin hợp lệ':'Dataset đã sẵn sàng'}</strong><p class="run-name">${e(summary.dataset_id)}</p>${known?`<p>${n(summary.input_observations)} quan sát đầu vào · ${n(summary.accepted)} tin được giữ · ${n(summary.excluded)} quan sát bị loại.</p>`:''}${empty?`<p>Xử lý đã xong, nhưng chưa có mẫu đáp ứng điều kiện xe cũ 4–9 chỗ để phân tích.</p>${reasons?`<p>${reasons}. Các lý do có thể chồng lấp.</p>`:''}`:''}<button class="button button-primary" type="button" data-action="${empty?'crawl-open-exclusions':'crawl-open-dataset'}" data-dataset-id="${e(summary.dataset_id)}">${empty?'Xem lý do loại':'Mở dataset để phân tích'}</button></div>`;
 }
 historyMarkup(){
  const runs=this.snapshot?.runs||[];
  if(!runs.length)return '<div class="empty-state"><h3>Chưa có lần thu thập được lưu</h3><p>Lần chạy mới sẽ xuất hiện ở đây khi được tạo.</p></div>';
  return runs.slice(0,20).map(run=>`<article class="run-item"><div><div class="run-title"><strong>${e(sourceLabels[run.source]||run.source||'Nguồn chưa rõ')}</strong><span class="status-badge ${statusClass(run.status)}">${e(statusLabels[run.status]||run.status||'Đã lưu')}</span></div><div class="run-name">${e(run.run_id)}</div><p class="run-meta">${run.created_at?`${time(run.created_at)} · `:''}${run.status==='imported'?`${n(run.raw_observations)} quan sát thô`:`${n(run.stats?.items)} tin đã lưu`}${run.raw_available?' · Có CSV thô':''}${run.resumable?'':' · Không có checkpoint để tiếp tục'}</p></div><div class="run-actions"><button class="button button-secondary button-small" type="button" data-action="crawl-resume" data-run-id="${e(run.run_id)}" ${!run.resumable||this.busy?'disabled':''}>Chọn tiếp tục</button></div></article>`).join('');
 }
 updateDom(){
  if(!this.visible||!document.getElementById('crawler-activity'))return;
  const log=document.querySelector('.job-log'),followBottom=!log||log.scrollHeight-log.scrollTop-log.clientHeight<30,oldTop=log?.scrollTop||0;
  const active=document.activeElement,focusRun=active?.dataset.runId;
  document.getElementById('crawler-capability').innerHTML=this.capabilityMarkup();
  document.getElementById('crawler-activity').innerHTML=this.activityMarkup();
  document.getElementById('crawler-history').innerHTML=this.historyMarkup();
  const newLog=document.querySelector('.job-log');if(newLog)newLog.scrollTop=followBottom?newLog.scrollHeight:oldTop;
  if(focusRun)document.querySelector(`[data-run-id="${CSS.escape(focusRun)}"]`)?.focus({preventScroll:true});
  const disabled=this.available!==true||this.busy;
  document.querySelectorAll('[data-crawl-input]').forEach(input=>{input.disabled=disabled||(input.id==='crawl-source'&&!!this.form.resume);});
  const full=true;
  document.getElementById('crawl-max-pages-field').hidden=full;
  document.getElementById('crawl-max-pages').disabled=disabled||full;
  document.getElementById('crawl-all-note').hidden=!full;
  document.getElementById('crawl-mode-description').textContent='Không giới hạn URL hay độ sâu phân trang; loại trùng theo ID tin.';
  document.getElementById('crawl-all-note').textContent=this.form.source==='all'?'Chạy đồng thời cả ba nguồn; tự tiếp tục checkpoint mới nhất để giữ các tin đã lưu.':'Thu thập đến khi hết URL được tìm thấy. Có thể dừng, lưu và tiếp tục từ lịch sử.';
  for(const [id,field] of [['crawl-source','source'],['crawl-max-pages','max_pages'],['crawl-delay','delay']]){
   const input=document.getElementById(id);if(input&&input!==document.activeElement)input.value=this.form[field];
  }
  const resumeNote=document.getElementById('crawl-resume-note');
  resumeNote.innerHTML=this.form.resume?`<div class="job-result"><strong>Tiếp tục lần thu thập</strong><p class="run-name">${e(this.form.resume)}</p><button class="button button-ghost button-small" type="button" data-action="crawl-new" ${disabled?'disabled':''}>Chuyển sang tạo lần mới</button></div>`:'';
  document.getElementById('crawl-retry-label').hidden=!this.form.resume;
  const retry=document.querySelector('[data-crawl-field="retry_failed"]');if(retry)retry.checked=this.form.retry_failed;
  const start=document.getElementById('crawl-start');start.disabled=disabled;start.textContent=this.pending?'Đang gửi yêu cầu…':this.form.resume?'Tiếp tục crawl':'Bắt đầu crawl';
  const rawRuns=(this.snapshot?.runs||[]).filter(r=>r.raw_available),signature=rawRuns.map(r=>r.run_id).join('|');
  const select=document.getElementById('prepare-run');
  if(this.prepareOptions!==signature||select.options.length!==rawRuns.length+1){
   select.innerHTML='<option value="">Tất cả dữ liệu thô cũ và mới</option>'+rawRuns.map(r=>`<option value="${e(r.run_id)}">${e(sourceLabels[r.source]||r.source)} · ${e(r.run_id)}</option>`).join('');
   this.prepareOptions=signature;
  }
  select.value=this.form.prepareRun;
  document.getElementById('crawl-prepare').disabled=disabled||!rawRuns.length;
 }
}
