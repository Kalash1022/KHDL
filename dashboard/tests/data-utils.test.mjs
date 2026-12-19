import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {median,mean,quantile,filterRows,sortRows,summarize,histogram,buildCsv,csvCell,safeUrl,numericValues} from '../dist/data-utils.js';
import {reviewFlags,qualityFlagLabel} from '../dist/data-utils.js';

test('mileage summaries use screened observations, never silently substitute estimates',()=>{
 const rows=[{mileage:0,mileage_status:'zero_unverified',mileage_for_analysis:null,mileage_estimated:50000},
             {mileage:60000,mileage_status:'observed',mileage_for_analysis:60000},
             {mileage:70000}];
 assert.deepEqual(numericValues(rows,'mileage'),[60000,70000]);
});

test('verified price corrections are informational while unresolved prices require review',()=>{
 assert.deepEqual(reviewFlags({quality_flags:['price_corrected_from_description','price_conflict_description']}),['price_conflict_description']);
 assert.equal(qualityFlagLabel('price_out_of_range_high'),'Giá cao cần xác minh');
});

test('description recovery is informational while conflicts require review',()=>{
 const recovered={quality_flags:['description_filled_mileage']};
 const conflict={quality_flags:['description_filled_engine_capacity_l','description_conflict_mileage']};
 assert.deepEqual(reviewFlags(recovered),[]);
 assert.deepEqual(reviewFlags(conflict),['description_conflict_mileage']);
 assert.equal(qualityFlagLabel('description_filled_mileage'),'Bổ sung từ mô tả: Kilomet');
 assert.equal(qualityFlagLabel('description_conflict_mileage'),'Mâu thuẫn với mô tả: Kilomet');
 assert.equal(qualityFlagLabel('description_ambiguous_seats'),'Mô tả có nhiều giá trị: Số chỗ');
 assert.equal(summarize([recovered,conflict]).flagged,1);
});

test('numeric summaries use correct median, mean and linearly interpolated quartiles',()=>{
 assert.equal(median([800,400,600]),600);
 assert.equal(median([400,900,600,800]),700);
 assert.equal(mean([400,600,800]),600);
 assert.equal(quantile([2,4,6,8],.25),3.5);
 assert.equal(median([]),null);
});
test('global filters combine categories, inclusive ranges in million VND, and accent insensitive search',()=>{
 const rows=[{brand:'Toyota',model:'Vios',location:'Hà Nội',fuel:'gasoline',year:2020,price:400e6,title:'Xe cũ',mileage:0},{brand:'Toyota',model:'Camry',location:'Hà Nội',fuel:'gasoline',year:2021,price:700e6},{brand:'Honda',model:'City',location:'TP Hồ Chí Minh',fuel:'gasoline',year:2019,price:350e6}];
 assert.equal(filterRows(rows,{brand:'Toyota',priceMin:'400',priceMax:'400',yearFrom:'2020',yearTo:'2020',q:'ha noi'}).length,1);
 assert.equal(filterRows(rows,{q:'xe cu'})[0].mileage,0);
 assert.equal(filterRows(rows,{priceMin:'800',priceMax:'400'}).length,0);
});
test('sorting is numeric, stable and always puts missing values last',()=>{
 const rows=[{price:null},{price:0},{price:100},{price:20}];
 assert.deepEqual(sortRows(rows,'price','asc').map(r=>r.price),[0,20,100,null]);
 assert.deepEqual(sortRows(rows,'price','desc').map(r=>r.price),[100,20,0,null]);
});
test('histograms retain every observation including the right endpoint and constant values',()=>{
 for(const values of [[1,2,3,4,5],[6,6,6],[0],[2,9]]){
  const bins=histogram(values,4);assert.equal(bins.reduce((a,b)=>a+b.count,0),values.length);
  for(const v of values)assert.ok(v>=bins[0].from&&v<=bins.at(-1).to+Number.EPSILON);
 }
});
test('CSV encodes arrays, commas and newlines and neutralizes spreadsheet formula cells',()=>{
 assert.equal(csvCell('=HYPERLINK("bad")'),'"\'=HYPERLINK(""bad"")"');
 const csv=buildCsv([{name:'A,B',note:'line1\nline2',value:0,flags:['low']}],['name','note','value','flags']);
 assert.ok(csv.startsWith('\uFEFF'));
 assert.ok(csv.includes('"A,B"'));
 assert.ok(csv.includes(',0,'));
 assert.ok(csv.includes('"[""low""]"'));
 assert.equal(safeUrl('javascript:alert(1)'),null);
 assert.equal(safeUrl('https://user:password@example.com'),null);
 assert.equal(safeUrl('https://bonbanh.com/oto'),'https://bonbanh.com/oto');
});
test('exported snapshots match known real dataset and filter counts',async()=>{
 const latest=JSON.parse(await readFile(new URL('../dist/data/used-cars-v1-fa6cc76e87f47f19.json',import.meta.url),'utf8'));
 const old=JSON.parse(await readFile(new URL('../dist/data/used-cars-v1-d803ce41bc150544.json',import.meta.url),'utf8'));
 assert.equal(latest.rows.length,790);
 assert.equal(summarize(latest.rows).medianPrice,665500000);
 assert.equal(filterRows(latest.rows,{brand:'Toyota'}).length,131);
 assert.equal(old.rows.length,719);
 assert.equal(filterRows(old.rows,{brand:'Toyota'}).length,118);
 assert.equal(summarize(old.rows).medianPrice,676000000);
 assert.equal(latest.excluded_rows.length,897);
});
