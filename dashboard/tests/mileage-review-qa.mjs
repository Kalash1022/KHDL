import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync} from 'node:fs';
import path from 'node:path';
import {CdpBrowser} from './cdp-browser.mjs';

const root=path.resolve('dashboard/dist'),id='used-cars-v1-fa6cc76e87f47f19';
const index=JSON.parse(readFileSync(path.join(root,'data/index.json'),'utf8'));
const summary=index.datasets.find(item=>item.id===id);
const data=JSON.parse(readFileSync(path.join(root,`data/${id}.json`),'utf8'));
data.rows=data.rows.slice(0,12);data.excluded_rows=[];
Object.assign(data.rows[0],{observation_id:'zero-example',mileage:0,mileage_original:0,mileage_description:null,mileage_status:'zero_unverified',mileage_for_analysis:null,mileage_estimated:48000,mileage_estimate_n:10,quality_flags:['mileage_zero_unverified']});
Object.assign(data.rows[1],{observation_id:'observed-example',mileage:60000,mileage_status:'observed',mileage_for_analysis:60000,quality_flags:[]});
data.manifest={...data.manifest,accepted:12,excluded:0,input_observations:12};
const fixtureIndex={...index,default_dataset_id:id,datasets:[{...summary,accepted:12,excluded:0,input_observations:12}]};
const server=createServer((req,res)=>{
 const name=decodeURIComponent(new URL(req.url,'http://localhost').pathname);
 if(name==='/data/index.json'){res.setHeader('Content-Type','application/json');res.end(JSON.stringify(fixtureIndex));return;}
 if(name===`/data/${id}.json`){res.setHeader('Content-Type','application/json');res.end(JSON.stringify(data));return;}
 const file=path.resolve(root,'.'+(name==='/'?'/index.html':name));
 if(!file.startsWith(root+path.sep)){res.writeHead(403);res.end();return;}
 try{res.setHeader('Content-Type',({'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.svg':'image/svg+xml'})[path.extname(file)]||'application/octet-stream');res.end(readFileSync(file));}catch{res.writeHead(404);res.end();}
});
const browser=new CdpBrowser({baseUrl:'http://127.0.0.1:8514',port:9349,outputDir:'.local-backup/mileage-review-qa'});
try{
 await new Promise(resolve=>server.listen(8514,'127.0.0.1',resolve));
 await browser.start();await browser.navigate('http://127.0.0.1:8514/#quality');
 await browser.waitFor(()=>!!document.querySelector('[data-action="detail"]'));
 assert.ok(await browser.evaluate(()=>document.querySelector('#page-content').innerText.includes('0 km chưa xác minh')));
 await browser.evaluate(()=>document.querySelector('[data-action="detail"][data-id="zero-example"]').click());
 const detail=await browser.evaluate(()=>document.querySelector('.drawer').innerText);
 assert.match(detail,/48\.000 km/);assert.match(detail,/trung vị 10 tin tương tự/);assert.match(detail,/0 km chưa xác minh/);
 await browser.evaluate(()=>document.querySelector('[data-action="close-drawer"]').click());
 await browser.evaluate(()=>{location.hash='eda';});
 await browser.waitFor(()=>!!document.querySelector('[data-action="eda-tab"][data-tab="relations"]'));
 await browser.evaluate(()=>document.querySelector('[data-action="eda-tab"][data-tab="relations"]').click());
 await browser.evaluate(()=>{const el=document.querySelector('[data-scatter-field]');el.value='mileage';el.dispatchEvent(new Event('change',{bubbles:true}));});
 assert.equal(await browser.evaluate(()=>!!document.querySelector('#eda-scatter [data-row-id="zero-example"]')),false);
 assert.equal(await browser.evaluate(()=>!!document.querySelector('#eda-scatter [data-row-id="observed-example"]')),true);
 assert.deepEqual(browser.events.filter(event=>event.method==='Runtime.exceptionThrown'),[]);
 console.log('PASS mileage dashboard labels, separate estimate and screened scatter');
}finally{await browser.close();await new Promise(resolve=>server.close(resolve));}
