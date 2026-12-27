import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {mkdirSync,readdirSync,readFileSync} from 'node:fs';
import path from 'node:path';
import {CdpBrowser} from './cdp-browser.mjs';

const base='http://127.0.0.1:18763';
const browser=new CdpBrowser({baseUrl:base,port:19527,outputDir:'.local-backup/eda-trend-qa'});
const server=spawn(process.env.PYTHON_EXE||path.resolve('.venv/Scripts/python.exe'),['-m','http.server','18763','--bind','127.0.0.1','--directory','dashboard/dist'],{windowsHide:true,stdio:'ignore'});
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function click(selector) {
 const result=await browser.evaluate(selector=>{
  const el=document.querySelector(selector);
  if(!el||el.disabled)return false;
  el.click();return true;
 },selector);
 assert.ok(result,'Cannot click '+selector);
}
async function change(selector,value) {
 await browser.evaluate(({selector,value})=>{
  const el=document.querySelector(selector);
  if(!el)throw Error('Missing '+selector);
  el.value=value;el.dispatchEvent(new Event('change',{bubbles:true}));
 },{selector,value});
}
try {
 for(let i=0;i<100;i++){try{if((await fetch(base+'/')).ok)break;}catch{}await wait(100);}
 await browser.start();
 const downloadDir=path.resolve('.local-backup/eda-trend-qa/downloads');
 mkdirSync(downloadDir,{recursive:true});
 await browser.send('Page.setDownloadBehavior',{behavior:'allow',downloadPath:downloadDir});
 await browser.send('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
 await browser.navigate(base+'/#eda');
 await browser.waitFor(()=>Boolean(document.querySelector('[data-action="eda-tab"]')),30000);
 await click('[data-action="eda-tab"][data-tab="trend"]');
 await browser.waitFor(()=>Boolean(document.querySelector('#eda-trend-age svg')&&document.querySelector('#eda-trend-km svg')),30000);
 const initial=await browser.evaluate(()=>({
  scope:document.querySelector('.trend-context')?.innerText,
  selected:[...document.querySelectorAll('.trend-chip')].map(x=>x.innerText),
  legend:document.querySelector('.trend-legend')?.innerText,
  chartTools:document.querySelectorAll('#eda-trend-age [data-chart-action]').length,
  chartTitle:document.querySelector('#eda-trend-age svg')?.getAttribute('aria-label')
 }));
 assert.match(initial.scope,/38\.879/);
 assert.equal(initial.selected.length,3);
 assert.match(initial.legend,/Ford Ranger/);
 assert.match(initial.legend,/1\.227/);
 assert.match(initial.legend,/Toyota Innova/);
 assert.match(initial.legend,/1\.192/);
 assert.ok(initial.chartTools>=4);
 assert.match(initial.chartTitle,/tuổi xe/);
 await click('#eda-trend-age [data-chart-action="in"]');
 await browser.waitFor(()=>document.querySelector('#eda-trend-age .chart-zoom')?.textContent==='150%');
 await click('#eda-trend-age [data-chart-action="reset"]');
 await click('#eda-trend-age [data-chart-action="expand"]');
 assert.equal(await browser.evaluate(()=>Boolean(document.querySelector('dialog[open] #eda-trend-age'))),true);
 await click('dialog [data-chart-close]');
 assert.equal(await browser.evaluate(()=>Boolean(document.querySelector('dialog[open]'))),false);
 const existing=new Set(readdirSync(downloadDir));
 await click('[data-action="export-chart"][data-chart-id="eda-trend-age"]');
 let downloaded;
 for(let i=0;i<100;i++){
  downloaded=readdirSync(downloadDir).find(file=>file.endsWith('.png')&&!existing.has(file));
  if(downloaded)break;
  await wait(100);
 }
 assert.ok(downloaded,'PNG download did not complete');
 assert.equal(readFileSync(path.join(downloadDir,downloaded)).subarray(0,8).toString('hex'),'89504e470d0a1a0a');
 await browser.evaluate(()=>document.querySelector('.trend-context').scrollIntoView({block:'start'}));
 await browser.screenshot('trend-desktop.png');
 await click('.trend-chip [data-action="trend-remove"]');
 assert.equal(await browser.evaluate(()=>document.querySelectorAll('.trend-chip').length),2);
 await click('[data-action="trend-add"]');
 assert.equal(await browser.evaluate(()=>document.querySelectorAll('.trend-chip').length),3);
 await change('[data-trend-scope]','all');
 assert.match(await browser.evaluate(()=>document.querySelector('.trend-context').innerText),/48\.664/);
 await change('[data-trend-scope]','train');
 await change('#filter-brand','Toyota');
 const after=await browser.evaluate(()=>document.querySelector('.trend-context').innerText);
 assert.match(after,/38\.879/);
 assert.ok(!/38\.879 tin sau bộ lọc/.test(after));
 await browser.send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
 await browser.screenshot('trend-mobile.png',{width:390,height:844,mobile:true});
 const overflow=await browser.evaluate(()=>({doc:document.documentElement.scrollWidth,win:innerWidth}));
 assert.ok(overflow.doc<=overflow.win+1,JSON.stringify(overflow));
 console.log('Browser QA passed: research cohort, charts, selection, filters, scope and mobile layout');
} finally {
 await browser.close();
 server.kill();
}
