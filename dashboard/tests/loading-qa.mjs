import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createServer } from 'node:http';
import path from 'node:path';
import { CdpBrowser } from './cdp-browser.mjs';

const root=path.resolve('dashboard/dist');
const index=JSON.parse(readFileSync(path.join(root,'data/index.json'),'utf8'));
const base='http://127.0.0.1:8506';
const mode={value:'healthy'};
const requests=[];
const server=createServer((request,response)=>{
 const pathname=new URL(request.url,base).pathname;
 requests.push(pathname);
 if(mode.value==='module-failure'&&pathname==='/app.js'){
  response.writeHead(503);response.end('Unavailable');return;
 }
 if(mode.value==='index-stall'&&pathname==='/data/index.json')return;
 if(mode.value==='invalid-index'&&pathname==='/data/index.json'){
  response.writeHead(200,{'Content-Type':'application/json'});response.end('<html>Unexpected</html>');return;
 }
 if(mode.value==='dataset-stall'&&pathname===`/data/${index.default_dataset_id}.json`){
  response.writeHead(200,{'Content-Type':'application/json'});response.write('{"rows":');return;
 }
 const file=path.resolve(root,'.'+(pathname==='/'?'/index.html':pathname));
 if(!file.startsWith(root+path.sep)){response.writeHead(403);response.end();return;}
 try{
  const types={'.js':'text/javascript','.css':'text/css','.json':'application/json','.html':'text/html','.svg':'image/svg+xml'};
  response.writeHead(200,{'Content-Type':(types[path.extname(file)]||'application/octet-stream')+'; charset=utf-8','Cache-Control':'no-store'});
  response.end(readFileSync(file));
 }catch{response.writeHead(404);response.end('Not found');}
});
const browser=new CdpBrowser({baseUrl:base,port:9341,outputDir:'dashboard/qa/loading'});
const results=[];
async function check(name,run){
 try{await run();results.push({name,status:'passed'});console.log('PASS '+name);}
 catch(error){results.push({name,status:'failed',error:error.message});console.error('FAIL '+name+': '+error.message);}
}
async function ready(){await browser.waitFor(()=>Boolean(document.querySelector('.metric-grid')),15000);}
async function retry(selector){
 mode.value='healthy';await browser.evaluate(selector=>document.querySelector(selector).click(),selector);await ready();
}
try{
 await new Promise(resolve=>server.listen(8506,'127.0.0.1',resolve));
 await browser.start();await browser.send('Network.setCacheDisabled',{cacheDisabled:true});
 await check('Healthy startup opens the current dataset without loading every version',async()=>{
  const start=Date.now();await browser.navigate(base);await ready();
  const elapsed=Date.now()-start;
  assert.ok(elapsed<5000,`Startup took ${elapsed}ms`);
  assert.deepEqual(requests.filter(p=>/\/data\/used-cars-.*\.json$/.test(p)),[`/data/${index.default_dataset_id}.json`]);
  console.log(`Startup: ${elapsed}ms`);
 });
 await check('Failed application module shows a retry control and recovers',async()=>{
  mode.value='module-failure';await browser.navigate(base);
  await browser.waitFor(()=>Boolean(document.querySelector('#bootstrap-retry')));
  assert.equal(await browser.evaluate(()=>Boolean(document.querySelector('.loading-spinner'))),false);
  await retry('#bootstrap-retry');
 });
 await check('A stalled dataset index times out and retries successfully',async()=>{
  mode.value='index-stall';const start=Date.now();await browser.navigate(base);
  await browser.waitFor(()=>Boolean(document.querySelector('[data-action="reload"]')),13000);
  assert.ok(Date.now()-start<13000);
  assert.ok(await browser.evaluate(()=>document.querySelector('.error-state').innerText.includes('phản hồi quá lâu')));
  assert.equal(await browser.evaluate(()=>document.querySelector('#dataset-select').disabled),true);
  await retry('[data-action="reload"]');
 });
 await check('A stalled JSON body stops spinning and can retry the same dataset',async()=>{
  mode.value='dataset-stall';await browser.navigate(base);
  await browser.waitFor(()=>Boolean(document.querySelector('[data-action="retry-dataset"]')),13000);
  assert.ok(await browser.evaluate(()=>document.querySelector('.error-state').innerText.includes('phản hồi quá lâu')));
  await retry('[data-action="retry-dataset"]');
 });
 await check('Malformed index has a readable error and recovers without reloading the tab',async()=>{
  mode.value='invalid-index';await browser.navigate(base);
  await browser.waitFor(()=>Boolean(document.querySelector('[data-action="reload"]')));
  assert.ok(await browser.evaluate(()=>document.querySelector('.error-state').innerText.includes('JSON')));
  await retry('[data-action="reload"]');
 });
 await check('Changing dataset while a transfer stalls cancels the old load',async()=>{
  mode.value='dataset-stall';await browser.navigate(base);
  await browser.waitFor(()=>!document.querySelector('#dataset-select').disabled);
  const other=index.datasets.find(d=>d.id!==index.default_dataset_id&&d.accepted>0).id;
  await browser.evaluate(id=>{
   const select=document.querySelector('#dataset-select');select.value=id;
   select.dispatchEvent(new Event('change',{bubbles:true}));
  },other);
  await ready();
  assert.equal(await browser.evaluate(()=>document.querySelector('#dataset-select').value),other);
  assert.equal(await browser.evaluate(()=>Boolean(document.querySelector('.error-state'))),false);
 });
}finally{
 await browser.close();server.closeAllConnections();await new Promise(resolve=>server.close(resolve));
 console.log(JSON.stringify({passed:results.filter(r=>r.status==='passed').length,failed:results.filter(r=>r.status==='failed').length}));
}
if(results.some(r=>r.status==='failed'))process.exitCode=1;
