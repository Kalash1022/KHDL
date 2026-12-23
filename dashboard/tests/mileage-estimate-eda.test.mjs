import test from 'node:test';
import assert from 'node:assert/strict';
import {mileageScatterPoints, scatterChart} from '../dist/charts.js';
import {numericValues} from '../dist/data-utils.js';

const rows = [
  {observation_id:'observed', brand:'A', model:'B', price:200e6, mileage_status:'observed', mileage:111, mileage_for_analysis:25000, mileage_estimated:null},
  {observation_id:'estimated', brand:'C', model:'D', price:300e6, mileage_status:'zero_unverified', mileage:0, mileage_for_analysis:null, mileage_estimated:60000, mileage_estimate_n:20},
  {observation_id:'unknown', brand:'E', model:'F', price:400e6, mileage_status:'conflict', mileage:12000, mileage_for_analysis:null, mileage_estimated:null},
  {observation_id:'legacy', brand:'G', model:'H', price:500e6, mileage:33000},
];

test('observed mileage remains primary; estimates are opt-in and separately marked', () => {
  const observed = mileageScatterPoints(rows);
  assert.deepEqual(observed.map(p=>[p.row.observation_id,p.value,p.estimated]), [['observed',25000,false],['legacy',33000,false]]);
  const all = mileageScatterPoints(rows,{includeEstimated:true});
  assert.deepEqual(all.map(p=>[p.row.observation_id,p.value,p.estimated]), [['observed',25000,false],['estimated',60000,true],['legacy',33000,false]]);
  assert.deepEqual(numericValues(rows,'mileage'), [25000,33000]);
  const defaultChart = scatterChart(rows,{field:'mileage'});
  assert.doesNotMatch(defaultChart,/data-row-id="estimated"/);
  const chart = scatterChart(rows,{field:'mileage',includeEstimated:true});
  assert.match(chart, /class="estimated-point" data-row-id="estimated"/);
  assert.match(chart, /ƯỚC LƯỢNG từ trung vị nhóm tương tự/);
  assert.match(chart, /Ước lượng/);
  assert.doesNotMatch(chart, /data-row-id="unknown"/);
  assert.equal(rows[1].mileage,0);
});
