import assert from 'node:assert/strict';
import {CdpBrowser} from './cdp-browser.mjs';

const baseUrl=process.env.DASHBOARD_QA_URL||'http://127.0.0.1:8518';
const browser=new CdpBrowser({baseUrl,port:9358,outputDir:'.local-backup/model-ui-qa'});
try{
  await browser.start();
  await browser.navigate(`${baseUrl}/#model`);
  await browser.waitFor(()=>!!document.querySelector('#model-predict-form'),90000);
  const text=await browser.evaluate(()=>document.querySelector('#model-content').innerText);
  assert.match(text,/Kết quả mô hình gốc/);
  assert.match(text,/Tuổi xe và giá rao/);
  assert.match(text,/RQ1 · Liên hệ theo từng khoảng tuổi/);
  assert.match(text,/RQ2 · Rà soát sai số dự đoán/);
  assert.match(text,/24 tin train và 10 tin test/);
  assert.match(text,/Kiểm tra độ nhạy với tin nghi trùng/);
  assert.match(text,/72 cặp/);
  assert.match(text,/33 cặp có bằng chứng mạnh/);
  await browser.evaluate(()=>document.querySelector('#model-age-curve [data-chart-action="in"]').click());
  await browser.waitFor(()=>document.querySelector('#model-age-curve .chart-zoom')?.textContent==='150%');
  await browser.evaluate(()=>{
    const form=document.querySelector('#model-predict-form');
    form.elements.brand.value='Toyota';form.elements.model.value='Vios';
    form.elements.car_age.value='5';form.elements.mileage_for_analysis.value='50000';
    form.elements.fuel.value='gasoline';form.elements.transmission.value='automatic';
    form.requestSubmit();
  });
  await browser.waitFor(()=>document.querySelector('#model-prediction')?.innerText.includes('Giá rao ước lượng'),30000);
  for (const [kind, name] of [['ridge','Ridge'],['xgboost','XGBoost']]) {
    const options=await browser.evaluate(()=>[...document.querySelector('[name=model_kind]').options].map(o=>o.value));
    assert.ok(options.includes(kind), `missing model ${kind}`);
    await browser.evaluate(kind=>{
      const form=document.querySelector('#model-predict-form');
      form.elements.model_kind.value=kind;form.requestSubmit();
    }, kind);
    await browser.waitFor(`document.querySelector('#model-prediction')?.innerText.includes(${JSON.stringify('('+name+')')})`,30000);
  }
  assert.deepEqual(browser.events.filter(event=>event.method==='Runtime.exceptionThrown'),[]);
  await browser.screenshot('model-desktop.png');
  await browser.screenshot('model-mobile.png',{width:390,height:844,mobile:true});
  console.log('PASS model results and prediction in browser');
}finally{await browser.close();}
