import {escapeHtml} from './data-utils.js';

const MAX_ZOOM=16;
const clamp=(v,min,max)=>Math.max(min,Math.min(max,v));
const formatter=new Intl.NumberFormat('vi-VN',{maximumFractionDigits:3});
const initial=()=>({x:0,y:0,w:1,h:1});

// Camera coordinates are fractions of the original plot, with y increasing downwards.
export function zoomView(view,factor,anchor={x:.5,y:.5},axis='both'){
 const next={...view};
 for(const [position,size] of [['x','w'],['y','h']]){
  if(axis!=='both'&&axis!==position)continue;
  next[size]=clamp(view[size]/factor,1/MAX_ZOOM,1);
  next[position]=clamp(view[position]+clamp(anchor[position],0,1)*(view[size]-next[size]),0,1-next[size]);
 }
 return next;
}
export function panView(view,dx,dy){return {...view,x:clamp(view.x+dx,0,1-view.w),y:clamp(view.y+dy,0,1-view.h)};}

function mountChart(root){
 const svg=root.querySelector(':scope > svg');if(!svg)return ()=>{};
 const abort=new AbortController(),signal=abort.signal;
 const listen=(target,event,fn,options={})=>target.addEventListener(event,fn,{...options,signal});
 const box=svg.viewBox.baseVal,original={x:box.x,y:box.y,w:box.width,h:box.height};
 const plot=svg.dataset.plot?JSON.parse(svg.dataset.plot):null;
 const area=plot||{x:original.x,y:original.y,w:original.w,h:original.h};
 const content=svg.querySelector('[data-plot-content]');
 let view=initial(),axis=plot?.xOnly?'x':'both',frame=0,gesture=null,suppressClick=false,dialog=null,placeholder=null,expandButton=null;
 const toolbar=document.createElement('div');toolbar.className='chart-tools';
 toolbar.setAttribute('role','group');toolbar.setAttribute('aria-label',`Điều khiển biểu đồ ${root.dataset.title||''}`);
 toolbar.innerHTML=`<button type="button" data-chart-action="in" title="Phóng to (+)" aria-label="Phóng to">+</button><button type="button" data-chart-action="out" title="Thu nhỏ (-)" aria-label="Thu nhỏ">−</button><button type="button" data-chart-action="reset" title="Khôi phục khung nhìn (0)">Đặt lại</button>${plot&&!plot.xOnly?'<label>Giãn trục <select data-chart-axis aria-label="Trục được phóng to"><option value="both">Cả hai</option><option value="x">Ngang</option><option value="y">Dọc</option></select></label>':''}<output class="chart-zoom" aria-live="polite">100%</output><button type="button" class="chart-expand" data-chart-action="expand" aria-label="Mở rộng biểu đồ">Mở rộng ⤢</button>`;
 const hint=document.createElement('p');hint.className='chart-hint';hint.id=`${root.id}-help`;
 hint.textContent='Ctrl + cuộn chuột để phóng/thu; kéo để di chuyển sau khi phóng. Bấm đúp hoặc Đặt lại để về ban đầu.';
 svg.setAttribute('tabindex','0');svg.setAttribute('aria-describedby',hint.id);
 svg.classList.add('interactive-chart');root.prepend(toolbar);root.append(hint);
 const render=()=>{
  frame=0;
  if(plot){
   const kx=1/view.w,ky=1/view.h;
   content.setAttribute('transform',`translate(${plot.x-kx*(plot.x+view.x*plot.w)} ${plot.y-ky*(plot.y+view.y*plot.h)}) scale(${kx} ${ky})`);
   svg.style.setProperty('--chart-point-radius',`${3.7/Math.max(kx,ky)}px`);
   // Inline presentation attributes also survive the PNG export.
   svg.querySelectorAll('[data-x-tick]').forEach(t=>{t.textContent=formatter.format(plot.maxX*(view.x+Number(t.dataset.xTick)*view.w));});
   svg.querySelectorAll('[data-y-tick]').forEach(t=>{
    const value=plot.maxY*(1-view.y-view.h+Number(t.dataset.yTick)*view.h);
    t.textContent=formatter.format(plot.kind==='histogram'?Math.round(value):value);
   });
  }else svg.setAttribute('viewBox',`${original.x+view.x*original.w} ${original.y+view.y*original.h} ${view.w*original.w} ${view.h*original.h}`);
  const zx=Math.round(100/view.w),zy=Math.round(100/view.h);
  toolbar.querySelector('output').textContent=zx===zy?`${zx}%`:`↔ ${zx}% · ↕ ${zy}%`;
  root.classList.toggle('chart-zoomed',view.w<1||view.h<1);
  toolbar.querySelector('[data-chart-action="out"]').disabled=view.w===1&&view.h===1;
 };
 const update=()=>{if(!frame)frame=requestAnimationFrame(render);};
 const zoom=(factor,anchor=plot?{x:0,y:1}:undefined)=>{view=zoomView(view,factor,anchor,axis);update();};
 const reset=()=>{view=initial();update();};
 const point=event=>{
  const p=new DOMPoint(event.clientX,event.clientY).matrixTransform(svg.getScreenCTM().inverse());
  if(plot)return {x:(p.x-area.x)/area.w,y:(p.y-area.y)/area.h};
  return {x:(p.x-original.x-view.x*original.w)/(view.w*original.w),y:(p.y-original.y-view.y*original.h)/(view.h*original.h)};
 };
 const closeExpanded=(restoreFocus=true)=>{
  if(!dialog)return;
  const previous=dialog;dialog=null;
  if(placeholder?.isConnected){placeholder.replaceWith(root);placeholder=null;}
  root.classList.remove('chart-expanded');previous.close();previous.remove();
  expandButton.textContent='Mở rộng ⤢';expandButton.setAttribute('aria-label','Mở rộng biểu đồ');
  document.body.classList.remove('chart-dialog-open');
  if(restoreFocus&&expandButton?.isConnected)expandButton.focus({preventScroll:true});
 };
 const expand=()=>{
  if(dialog){closeExpanded();return;}
  expandButton=toolbar.querySelector('[data-chart-action="expand"]');
  placeholder=document.createElement('div');placeholder.style.height=`${root.getBoundingClientRect().height}px`;
  root.before(placeholder);
  dialog=document.createElement('dialog');dialog.className='chart-dialog';
  dialog.setAttribute('aria-label',root.dataset.title||'Biểu đồ mở rộng');
  dialog.innerHTML=`<div class="chart-dialog-header"><h2>${escapeHtml(root.dataset.title||'Biểu đồ')}</h2><button class="button button-secondary" type="button" data-chart-close>Đóng ✕</button></div><div class="chart-dialog-body"></div>`;
  document.body.append(dialog);dialog.querySelector('.chart-dialog-body').append(root);
  root.classList.add('chart-expanded');document.body.classList.add('chart-dialog-open');
  expandButton.textContent='Thu gọn ⤡';expandButton.setAttribute('aria-label','Thu gọn biểu đồ');
  listen(dialog.querySelector('[data-chart-close]'),'click',()=>closeExpanded());
  listen(dialog,'cancel',event=>{event.preventDefault();closeExpanded();});
  listen(dialog,'keydown',event=>{if(event.key==='Escape'){event.preventDefault();event.stopPropagation();closeExpanded();}});
  dialog.showModal();dialog.querySelector('[data-chart-close]').focus();
 };
 listen(root,'click',event=>{
  if(suppressClick){event.preventDefault();event.stopImmediatePropagation();suppressClick=false;return;}
  // A point opens the existing vehicle drawer outside this modal.
  if(event.target.closest('[data-row-id]')&&dialog)closeExpanded(false);
 },{capture:true});
 listen(toolbar,'click',event=>{
  const action=event.target.closest('[data-chart-action]')?.dataset.chartAction;
  if(action==='in')zoom(1.5);else if(action==='out')zoom(1/1.5);else if(action==='reset')reset();else if(action==='expand')expand();
 });
 listen(toolbar,'change',event=>{if(event.target.matches('[data-chart-axis]'))axis=event.target.value;});
 listen(svg,'wheel',event=>{
  if(!event.ctrlKey)return;
  event.preventDefault();zoom(Math.exp(clamp(-event.deltaY*.003,-.7,.7)),point(event));
 },{passive:false});
 listen(svg,'dblclick',event=>{if(event.target.closest('[data-row-id]'))return;event.preventDefault();reset();});
 listen(svg,'pointerdown',event=>{
  if(event.button!==0)return;
  suppressClick=false;
  if(event.pointerType==='touch'&&view.w===1&&view.h===1)return;
  gesture={id:event.pointerId,x:event.clientX,y:event.clientY,view:{...view},moved:false};
 });
 listen(svg,'pointermove',event=>{
  if(!gesture||gesture.id!==event.pointerId)return;
  const dx=event.clientX-gesture.x,dy=event.clientY-gesture.y;
  if(!gesture.moved&&Math.hypot(dx,dy)<5)return;
  gesture.moved=true;svg.setPointerCapture(event.pointerId);root.classList.add('chart-panning');
  const matrix=svg.getScreenCTM();
  const factorX=plot?gesture.view.w:1,factorY=plot?gesture.view.h:1;
  view=panView(gesture.view,-dx/(matrix.a*area.w)*factorX,-dy/(matrix.d*area.h)*factorY);update();
 });
 const finish=event=>{
  if(!gesture||gesture.id!==event.pointerId)return;
  suppressClick=gesture.moved;gesture=null;root.classList.remove('chart-panning');
  if(svg.hasPointerCapture(event.pointerId))svg.releasePointerCapture(event.pointerId);
 };
 listen(svg,'pointerup',finish);listen(svg,'pointercancel',finish);
 listen(svg,'keydown',event=>{
  if(event.key==='+'||event.key==='=')zoom(1.5);
  else if(event.key==='-')zoom(1/1.5);
  else if(event.key==='0'||event.key==='Home')reset();
  else if(event.key.toLowerCase()==='f')expand();
  else if(['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(event.key)){
   view=panView(view,(event.key==='ArrowRight'?1:event.key==='ArrowLeft'?-1:0)*view.w*.12,(event.key==='ArrowDown'?1:event.key==='ArrowUp'?-1:0)*view.h*.12);update();
  }else return;
  event.preventDefault();
 });
 render();
 return ()=>{closeExpanded(false);abort.abort();if(frame)cancelAnimationFrame(frame);};
}

export function mountChartInteractions(container){
 const disposers=[...container.querySelectorAll('.chart')].map(mountChart);
 return ()=>disposers.forEach(dispose=>dispose());
}
