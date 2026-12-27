import test from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {eligibleTrendRow,vehicleKey,vehicleOptions,trendSeries,trendChart,verifyResearchCohort} from '../dist/eda-trend.js';

const row=(age,km,price=500e6,brand='Ford',model='Ranger')=>({brand,model,car_age:age,mileage_for_analysis:km,price});
test('eligible rows require observed mileage, a positive price and a named vehicle',()=>{
 assert.equal(eligibleTrendRow(row(2,30000)),true);
 assert.equal(eligibleTrendRow({...row(2,30000),mileage_for_analysis:null,mileage_estimated:30000}),false);
 assert.equal(eligibleTrendRow({...row(2,30000),price:0}),false);
 assert.equal(eligibleTrendRow({...row(2,30000),model:''}),false);
});
test('same-boundary bins follow the report and small groups are suppressed',()=>{
 const rows=[];
 for(let i=0;i<20;i++){
  rows.push(row(2,30000,(400+i)*1e6));
  rows.push(row(3,30001,(600+i)*1e6));
  rows.push(row(5,60000,(800+i)*1e6));
  rows.push(row(21,300001,(900+i)*1e6));
 }
 rows.push(...Array.from({length:19},()=>row(6,60001,1e9)));
 const key=vehicleKey(rows[0]);
 assert.equal(vehicleOptions(rows)[0].count,99);
 const ages=trendSeries(rows,[key],'age')[0];
 assert.deepEqual(ages.bins.map(b=>b.count),[20,40,19,0,0,20]);
 assert.equal(ages.bins[0].medianVnd,409.5e6);
 assert.equal(ages.bins[2].medianVnd,null);
 const km=trendSeries(rows,[key],'km')[0];
 assert.deepEqual(km.bins.map(b=>b.count),[20,40,19,0,0,20]);
 assert.equal(km.bins[0].medianVnd,409.5e6);
 assert.equal(km.bins[2].medianVnd,null);
 assert.equal(km.total,99);
});
test('chart escapes model names, shows sample sizes, and keeps missing bins disconnected',()=>{
 const rows=[...Array.from({length:20},()=>row(1,10000,400e6,'A','<script>')),
             ...Array.from({length:20},()=>row(7,70000,700e6,'A','<script>'))];
 const series=trendSeries(rows,[vehicleKey(rows[0])],'age');
 const chart=trendChart(series,'age');
 assert.ok(chart.includes('&lt;script&gt;'));
 assert.ok(!chart.includes('<script>'));
 assert.ok(chart.includes('20 tin'));
 const path=chart.match(/<path d="([^"]+)"/)[1];
 assert.equal((path.match(/M/g)||[]).length,2);
 assert.ok(!path.includes(' L '));
});
test('cohort verification rejects reordered observations or an incorrect source',async()=>{
 const ids=['a','b','c'];
 const hash=createHash('sha256').update(ids.join('\n')).digest('hex');
 const dataset={id:'dataset',manifest:{artifacts:{'observations.csv':'source'}},rows:ids.map(observation_id=>({observation_id}))};
 const bits=Buffer.from([0b101]);
 const cohort={schema_version:1,dataset_id:'dataset',dataset_sha256:'source',source_rows:3,train_rows:2,row_order_sha256:hash,membership_sha256:createHash('sha256').update(bits).digest('hex'),membership_bits_base64:bits.toString('base64')};
 assert.deepEqual([...await verifyResearchCohort(cohort,dataset)],['a','c']);
 await assert.rejects(verifyResearchCohort(cohort,{...dataset,rows:[dataset.rows[1],dataset.rows[0],dataset.rows[2]]}),/không khớp/);
 await assert.rejects(verifyResearchCohort({...cohort,dataset_sha256:'wrong'},dataset),/xác minh/);
 await assert.rejects(verifyResearchCohort({...cohort,train_rows:1},dataset),/không khớp/);
 await assert.rejects(verifyResearchCohort({...cohort,membership_bits_base64:Buffer.from([0b011]).toString('base64')},dataset),/không khớp/);
});
