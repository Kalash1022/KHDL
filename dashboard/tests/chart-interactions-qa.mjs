import assert from 'node:assert/strict';
import {mkdirSync,readdirSync,statSync,readFileSync} from 'node:fs';
import path from 'node:path';
import {CdpBrowser} from './cdp-browser.mjs';

const outputDir=path.resolve('.local-backup/interactive-eda-qa');
const downloadDir=path.join(outputDir,'downloads');mkdirSync(downloadDir,{recursive:true});
const browser=new CdpBrowser({baseUrl:process.env.DASHBOARD_URL||'http://127.0.0.1:8501',port:9348,outputDir});
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const click=async selector=>{
 assert.ok(await browser.evaluate(selector=>{
  const el=document.querySelector(selector);if(!el||el.disabled)return false;el.click();return true;
 },selector),`Missing control: ${selector}`);await pause(100);
};
const view=()=>browser.evaluate(()=>{
 const root=document.querySelector('#eda-histogram');
 return {transform:root.querySelector('[data-plot-content]').getAttribute('transform'),tick:root.querySelector('[data-x-tick="1"]').textContent,zoom:root.querySelector('output').textContent};
});
try{
 await browser.start();
 await browser.send('Page.setDownloadBehavior',{behavior:'allow',downloadPath:downloadDir});
 await browser.send('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
 await browser.navigate(`${browser.baseUrl}/#eda`);
 await browser.waitFor(()=>!!document.querySelector('#eda-histogram .chart-tools'),60000);
 const dataset=await browser.evaluate(()=>document.querySelector('#dataset-select').value);
 const original=await view();
 await click('#eda-histogram [data-chart-action="in"]');
 const zoomed=await view();assert.notEqual(zoomed.transform,original.transform);assert.equal(zoomed.zoom,'150%');assert.notEqual(zoomed.tick,original.tick);
 const fixedLabels=await browser.evaluate(()=>document.querySelector('#eda-histogram [data-x-tick="0"]').getAttribute('x'));
 await click('#eda-histogram [data-chart-action="reset"]');assert.equal((await view()).transform,original.transform);
 await browser.evaluate(()=>{
  const el=document.querySelector('#eda-histogram [data-chart-axis]');el.value='x';el.dispatchEvent(new Event('change',{bubbles:true}));
 });
 await click('#eda-histogram [data-chart-action="in"]');assert.match((await view()).zoom,/150%.*100%/);
 const svgBounds=await browser.evaluate(()=>{
  const svg=document.querySelector('#eda-histogram > svg');svg.scrollIntoView({block:'center',behavior:'instant'});const b=svg.getBoundingClientRect();
  return {x:b.x+b.width*.55,y:b.y+b.height*.45};
 });
 assert.equal(await browser.evaluate(p=>!!document.elementFromPoint(p.x,p.y)?.closest('#eda-histogram > svg'),svgBounds),true,'Drag coordinate misses the plot');
 const beforePan=(await view()).transform;
 await browser.send('Input.dispatchMouseEvent',{type:'mouseMoved',...svgBounds});
 await browser.send('Input.dispatchMouseEvent',{type:'mousePressed',...svgBounds,button:'left',clickCount:1});
 await browser.send('Input.dispatchMouseEvent',{type:'mouseMoved',x:svgBounds.x-60,y:svgBounds.y,buttons:1});
 await browser.send('Input.dispatchMouseEvent',{type:'mouseReleased',x:svgBounds.x-60,y:svgBounds.y,button:'left',clickCount:1});
 await pause(100);assert.notEqual((await view()).transform,beforePan);
 assert.equal(await browser.evaluate(()=>document.querySelector('#eda-histogram [data-x-tick="0"]').getAttribute('x')),fixedLabels);
 await browser.send('Input.dispatchMouseEvent',{type:'mouseWheel',...svgBounds,deltaY:-100,deltaX:0,modifiers:2});
 await pause(150);assert.notEqual((await view()).zoom,'↔ 150% · ↕ 100%');
 await click('#eda-histogram [data-chart-action="expand"]');
 assert.equal(await browser.evaluate(()=>document.querySelector('.chart-dialog').open),true);
 assert.equal(await browser.evaluate(()=>document.querySelectorAll('#eda-histogram').length),1);
 await browser.screenshot('histogram-expanded.png');
 await browser.send('Input.dispatchKeyEvent',{type:'keyDown',key:'Escape',code:'Escape'});
 await browser.send('Input.dispatchKeyEvent',{type:'keyUp',key:'Escape',code:'Escape'});
 await pause(100);
 assert.equal(await browser.evaluate(()=>!!document.querySelector('.chart-dialog')),false);
 assert.equal(await browser.evaluate(()=>document.activeElement.dataset.chartAction),'expand');
 await browser.evaluate(()=>document.querySelector('#eda-histogram > svg').focus());
 await browser.send('Input.dispatchKeyEvent',{type:'keyDown',key:'0',code:'Digit0'});
 await pause(100);assert.equal((await view()).transform,original.transform);
 // A PNG must remain a real decodable image after plot clipping/zoom changes.
 await click('#eda-histogram [data-chart-action="in"]');
 const started=Date.now();await click('[data-action="export-chart"][data-chart-id="eda-histogram"]');
 let png;
 for(let i=0;i<100;i++){
  png=readdirSync(downloadDir).map(name=>path.join(downloadDir,name)).find(file=>file.endsWith('.png')&&statSync(file).mtimeMs>=started);
  if(png)break;await pause(100);
 }
 assert.ok(png,'No chart PNG exported');assert.equal(readFileSync(png).subarray(1,4).toString(),'PNG');
 await click('[data-action="eda-tab"][data-tab="relations"]');
 await browser.waitFor(()=>!!document.querySelector('#eda-scatter [data-row-id]'));
 const pointCount=await browser.evaluate(()=>document.querySelectorAll('#eda-scatter [data-row-id]').length);assert.ok(pointCount>0);
 await click('#eda-scatter [data-chart-action="in"]');
 await click('#eda-scatter [data-chart-action="expand"]');
 // Dispatch to a real row identity, preserving the application's detail handler.
 await browser.evaluate(()=>document.querySelector('#eda-scatter [data-row-id]').dispatchEvent(new MouseEvent('click',{bubbles:true})));
 assert.equal(await browser.evaluate(()=>!!document.querySelector('.chart-dialog')),false);
 assert.equal(await browser.evaluate(()=>document.body.classList.contains('drawer-open')),true);
 await click('[data-action="close-drawer"]');
 await click('[data-action="eda-tab"][data-tab="groups"]');
 await click('#eda-boxplot [data-chart-action="in"]');
 assert.match(await browser.evaluate(()=>document.querySelector('#eda-boxplot output').textContent),/150%/);
 await click('[data-action="eda-tab"][data-tab="coverage"]');
 await click('#eda-location [data-chart-action="in"]');
 assert.notEqual(await browser.evaluate(()=>document.querySelector('#eda-location > svg').getAttribute('viewBox')),'0 0 560 367');
 await click('#eda-location [data-chart-action="reset"]');
 await browser.screenshot('coverage-mobile.png',{width:390,height:844,mobile:true});
 assert.equal(await browser.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),true,'Mobile page overflows');
 await click('#eda-location [data-chart-action="expand"]');
 await browser.screenshot('coverage-expanded-mobile.png',{width:390,height:844,mobile:true});
 assert.equal(await browser.evaluate(()=>{
  const b=document.querySelector('.chart-dialog').getBoundingClientRect();return b.left>=0&&b.right<=innerWidth;
 }),true);
 await click('[data-chart-close]');
 const failures=browser.events.filter(event=>event.method==='Runtime.exceptionThrown');assert.deepEqual(failures,[]);
 console.log(JSON.stringify({status:'passed',dataset,scatterPoints:pointCount,checks:['zoom','axis stretch','fixed axes','mouse drag','Ctrl+wheel','keyboard reset','expanded view','Escape and focus','PNG export','scatter details','boxplot','coverage','mobile'],outputDir},null,2));
}finally{await browser.close();}
