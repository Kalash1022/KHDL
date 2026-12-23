import test from 'node:test';
import assert from 'node:assert/strict';
import {reviewBrands} from '../dist/brand-review.js';
import {REVIEW_DATASET, REVIEW_SOURCE_SHA256, TITLE_BRAND_DECISIONS} from '../dist/brand-title-decisions.js';

const [id, reviewed] = Object.entries(TITLE_BRAND_DECISIONS)[0];
const sourceRow = {observation_id:id, source:'chotot', title:reviewed.title, brand:'Ha\u0303ng khác'};
const dataset = (rows, hash=REVIEW_SOURCE_SHA256, id=REVIEW_DATASET) => ({id, manifest:{artifacts:{'observations.csv':hash}}, rows});

test('reviewed title fills brand while preserving original and dataset', () => {
  const input = dataset([sourceRow]);
  const result = reviewBrands(input);
  assert.equal(result.rows[0].brand, reviewed.brand);
  assert.equal(result.rows[0].brand_original, sourceRow.brand);
  assert.match(result.rows[0].brand_review_method, /tiêu đề/);
  assert.equal(input.rows[0].brand, 'Ha\u0303ng khác');
});

test('review decisions require matching dataset, content hash, source and title', () => {
  const cases = [
    dataset([sourceRow], 'different'), dataset([sourceRow], REVIEW_SOURCE_SHA256, 'other'),
    dataset([{...sourceRow, source:'oto'}]), dataset([{...sourceRow, title:'changed'}]),
  ];
  for (const input of cases) assert.equal(reviewBrands(input).rows[0].brand, 'Hãng khác');
});

test('unreviewed lookalikes stay unknown even if title mentions an engine or styling', () => {
  for (const title of ['Xe bán tải máy isuzu', 'Xe kiểu dáng Toyota Prado']) {
    const result = reviewBrands(dataset([{...sourceRow, observation_id:'unreviewed', title}]));
    assert.equal(result.rows[0].brand, 'Hãng khác');
  }
});

test('same-brand spelling variants normalize without combining different brands', () => {
  const brands = ['Mini', 'MINI', 'Rolls Royce', 'Rolls-Royce', 'Lynk&Co', 'Lynk & Co', 'Baic', 'BAIC', 'Maybach', 'Mercedes Benz'];
  const result = reviewBrands(dataset(brands.map(brand=>({brand}))));
  assert.deepEqual(result.rows.map(r=>r.brand), ['MINI','MINI','Rolls-Royce','Rolls-Royce','Lynk & Co','Lynk & Co','BAIC','BAIC','Maybach','Mercedes Benz']);
});
