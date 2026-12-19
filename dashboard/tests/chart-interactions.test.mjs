import test from 'node:test';
import assert from 'node:assert/strict';
import {zoomView,panView} from '../dist/chart-interactions.js';
import {histogramChart,scatterChart,boxplotChart} from '../dist/charts.js';

test('zoom preserves the value under the cursor and stays within original data bounds',()=>{
 const before={x:.1,y:.2,w:.8,h:.6},anchor={x:.3,y:.7};
 const after=zoomView(before,2,anchor);
 assert.equal(after.x+anchor.x*after.w,before.x+anchor.x*before.w);
 assert.equal(after.y+anchor.y*after.h,before.y+anchor.y*before.h);
 const max=zoomView(after,1e6,{x:1,y:1});
 assert.equal(max.w,1/16);assert.equal(max.h,1/16);
 assert.deepEqual(zoomView(max,1e-6),{x:0,y:0,w:1,h:1});
});
test('axis zoom leaves the other axis unchanged; pan cannot lose the data',()=>{
 const original={x:0,y:0,w:1,h:1},view=zoomView(original,4,{x:.5,y:.5},'x');
 assert.equal(view.h,1);assert.equal(view.y,0);assert.equal(view.w,.25);
 assert.deepEqual(panView(view,100,-100),{x:.75,y:0,w:.25,h:1});
 assert.equal(zoomView(view,4,{x:0,y:0},'y').w,.25);
});
test('numeric charts expose clipped plot layers while retaining labels and record identities',()=>{
 const rows=Array.from({length:12},(_,i)=>({observation_id:`row-${i}`,brand:'Mazda',model:'626',car_age:i,price:(52+i)*1e6}));
 for(const chart of [histogramChart(rows),scatterChart(rows),boxplotChart(rows)]){
  assert.match(chart,/data-plot=/);assert.match(chart,/data-plot-content/);assert.match(chart,/clip-path="url\(#plot-clip-/);assert.match(chart,/data-x-tick/);
 }
 const scatter=scatterChart(rows);
 assert.match(scatter,/data-row-id="row-0"/);assert.match(scatter,/<title>Mazda 626/);
 assert.match(histogramChart([]),/chart-empty/);
});
