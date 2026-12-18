import assert from 'node:assert/strict';
import { after, before, test } from 'node:test';
import { createServer } from 'node:http';
import { fetchJson } from '../dist/data-loader.js';

const server=createServer((request,response)=>{
 if(request.url==='/slow-headers')return;
 if(request.url==='/slow-body'){
  response.writeHead(200,{'Content-Type':'application/json'});
  response.write('{"rows":');return;
 }
 if(request.url==='/missing'){response.writeHead(404);response.end('missing');return;}
 response.writeHead(200,{'Content-Type':'application/json'});
 response.end(request.url==='/invalid'?'<!doctype html>':JSON.stringify({rows:[{mileage:0,seats:null}]}));
});
let base;
before(async()=>{
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
 base=`http://127.0.0.1:${server.address().port}`;
});
after(async()=>{
 server.closeAllConnections();
 await new Promise(resolve=>server.close(resolve));
});

test('JSON loading preserves zero and missing values',async()=>{
 assert.deepEqual(await fetchJson(base+'/data'),{rows:[{mileage:0,seats:null}]});
});
test('HTTP failures report their status',async()=>{
 await assert.rejects(fetchJson(base+'/missing'),/HTTP 404/);
});
test('HTML or malformed JSON gets a readable format error',async()=>{
 await assert.rejects(fetchJson(base+'/invalid'),/JSON/);
});
for(const stage of ['slow-headers','slow-body']){
 test(`Timeout includes ${stage} and cancels the stalled request`,async()=>{
  const start=Date.now();
  await assert.rejects(fetchJson(base+'/'+stage,{timeoutMs:80}),/phản hồi quá lâu/);
  assert.ok(Date.now()-start<1500);
 });
}
test('Switching datasets can cancel an old request without a timeout message',async()=>{
 const controller=new AbortController();
 const pending=fetchJson(base+'/slow-headers',{signal:controller.signal});
 controller.abort();
 await assert.rejects(pending,error=>error.name==='AbortError');
});
