/** Real-browser regression for empty prepared datasets; all writes stay in memory. */
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { CdpBrowser } from './cdp-browser.mjs';

const root = path.resolve('dashboard/dist');
const outputDir = path.resolve('dashboard/qa/empty-dataset');
mkdirSync(outputDir, { recursive: true });
const baseUrl = 'http://127.0.0.1:8504';
const emptyId = 'used-cars-v1-0000000000000090';
const initialIndex = JSON.parse(readFileSync(path.join(root, 'data/index.json'), 'utf8'));
const fullSummary = initialIndex.datasets.find((dataset) => dataset.id === 'used-cars-v1-fa6cc76e87f47f19');
const fullDataset = JSON.parse(readFileSync(path.join(root, `data/${fullSummary.id}.json`), 'utf8'));
const timestamp = () => new Date().toISOString();
const token = 'qa-empty-dataset-local-token';
const pause = (ms = 100) => new Promise((resolve) => setTimeout(resolve, ms));
const emptyDataset = structuredClone(fullDataset);
emptyDataset.id = emptyId;
emptyDataset.manifest = { ...emptyDataset.manifest, dataset_id: emptyId, accepted: 0, excluded: 90, input_observations: 90, snapshot_ids: ['qa_empty_snapshot'] };
emptyDataset.rows = [];
emptyDataset.excluded_rows = Array.from({ length: 90 }, (_, index) => ({
  ...fullDataset.rows[index % fullDataset.rows.length], observation_id: `qa_excluded_${index}`, listing_id: `qa_listing_${index}`,
  seats: null, quality_flags: [], reasons: index < 8 ? ['seats_unknown', 'not_used'] : ['seats_unknown'], validation_errors: [],
}));
emptyDataset.quality = {
  ...emptyDataset.quality, dataset_id: emptyId, accepted: 0, excluded: 90, input_observations: 90,
  distinct_listings: 0, distinct_groups: 0, excluded_by_reason: { seats_unknown: 90, not_used: 8 }, review_flags: {},
  missingness: {}, input_missingness: { seats: { count: 90, fraction: 1 } }, coverage: {}, numeric_summary: {},
  observation_time: { min: null, max: null },
};
const emptySummary = {
  ...fullSummary, id: emptyId, accepted: 0, excluded: 90, input_observations: 90,
  snapshot_count: 1, snapshot_ids: ['qa_empty_snapshot'], sources: [], brand_count: 0, location_count: 0,
  observation_time: { min: null, max: null }, median_price: null, median_age: null,
};
const fixture = {
  index: { ...initialIndex, default_dataset_id: fullSummary.id, datasets: [fullSummary, emptySummary] },
  state: {
    available: true, token,
    configuration: { sources: ['bonbanh', 'chotot'], max_pages: { min: 1, max: 100, default: 30 }, delay: { min: 2, max: 60, default: 2 } },
    active_job: null, last_job: null, jobs: [],
    runs: [{ run_id: 'qa_empty_snapshot', source: 'chotot', created_at: timestamp(), status: 'complete', resumable: false, raw_available: true, raw_observations: 90, stats: { done: 90, pending: 0, inflight: 0, failed: 0, skipped: 0, items: 90, rejected: 0 } }],
  },
  completePrepare(empty) {
    const job = {
      id: `qa_prepare_${empty ? 'empty' : 'full'}`, type: 'prepare', status: 'completed', source: null,
      run_id: 'qa_empty_snapshot', created_at: timestamp(), started_at: timestamp(), finished_at: timestamp(),
      request: { run_id: 'qa_empty_snapshot' }, progress: {}, logs: [], error: null,
      result: {
        dataset_id: empty ? emptyId : fullSummary.id, index: structuredClone(this.index),
        accepted: empty ? 0 : fullSummary.accepted, excluded: empty ? 90 : fullSummary.excluded,
        input_observations: empty ? 90 : fullSummary.input_observations,
        excluded_by_reason: empty ? { seats_unknown: 90, not_used: 8 } : fullDataset.quality.excluded_by_reason,
        empty_dataset: empty,
      },
    };
    this.state.last_job = job; this.state.jobs = [job];
  },
};
function json(response, status, value) {
  response.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' });
  response.end(JSON.stringify(value));
}
const requests = [];
const server = createServer(async (request, response) => {
  const pathname = new URL(request.url, baseUrl).pathname;
  requests.push({ method: request.method, pathname });
  if (pathname === '/api/crawler/state') return json(response, 200, fixture.state);
  if (pathname.startsWith('/api/')) return json(response, 405, { error: 'Read-only QA fixture.' });
  if (pathname === '/data/index.json') return json(response, 200, fixture.index);
  if (pathname === `/data/${emptyId}.json`) return json(response, 200, emptyDataset);
  const file = path.resolve(root, '.' + (pathname === '/' ? '/index.html' : pathname));
  if (file !== root && !file.startsWith(root + path.sep)) { response.writeHead(403); response.end(); return; }
  try {
    const mime = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.json': 'application/json; charset=utf-8', '.svg': 'image/svg+xml' }[path.extname(file)] || 'application/octet-stream';
    response.writeHead(200, { 'Content-Type': mime, 'Cache-Control': 'no-store' }); response.end(readFileSync(file));
  } catch { response.writeHead(404); response.end('Not found'); }
});
const browser = new CdpBrowser({ baseUrl, port: 9339, outputDir });
const results = [];
async function check(name, action) {
  try { await action(); results.push({ name, status: 'passed' }); console.log(`PASS ${name}`); }
  catch (error) { results.push({ name, status: 'failed', error: error.message }); console.error(`FAIL ${name}: ${error.message}`); }
}
async function click(selector) {
  assert.ok(await browser.evaluate((selector) => { const element = document.querySelector(selector); if (!element || element.disabled) return false; element.click(); return true; }, selector), `Absent/disabled control ${selector}`);
  await pause();
}
async function change(selector, value) {
  await browser.evaluate(({ selector, value }) => { const element = document.querySelector(selector); if (!element) throw new Error(`Missing ${selector}`); element.value = value; element.dispatchEvent(new Event('change', { bubbles: true })); }, { selector, value });
  await pause();
}
async function selectDataset(id) {
  await change('#dataset-select', id);
  await browser.waitFor((`document.querySelector('#dataset-select').value === ${JSON.stringify(id)} && !document.querySelector('.loading-state')`));
}
async function nav(page) {
  await click(`.nav-link[data-page="${page}"]`);
  await browser.waitFor(`document.querySelector('.nav-link[data-page="${page}"]').getAttribute('aria-current') === 'page'`);
}
async function assertSafeEmptyPage(page) {
  const ui = await browser.evaluate(() => ({
    text: document.querySelector('#page-content').innerText,
    filterHidden: document.querySelector('#filter-panel').hidden,
    notice: document.querySelector('#empty-dataset-notice')?.innerText || '',
    overflow: document.documentElement.scrollWidth > innerWidth + 1,
  }));
  assert.ok(ui.notice.toLocaleLowerCase('vi').includes('chưa có tin hợp lệ'), `${page} lacks the explicit empty dataset explanation`);
  assert.ok(ui.notice.includes('90'), `${page} lacks input/exclusion count`);
  assert.equal(ui.filterHidden, true, `${page} shows meaningless listing filters`);
  assert.ok(!/\b(?:Infinity|NaN|undefined)\b/.test(ui.text), `${page} has invalid numeric placeholders`);
  assert.equal(ui.overflow, false, `${page} overflows the viewport`);
}
try {
  await new Promise((resolve, reject) => { server.once('error', reject); server.listen(8504, '127.0.0.1', resolve); });
  await browser.start();
  await browser.send('Network.setCacheDisabled', { cacheDisabled: true });
  await browser.send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 1100, deviceScaleFactor: 1, mobile: false });
  await browser.navigate();
  await browser.waitFor(() => document.querySelectorAll('.metric-card').length > 0);
  await check('Switching to a zero-row dataset explains all excluded observations on all analysis routes', async () => {
    await selectDataset(emptyId);
    await browser.waitFor(() => Boolean(document.querySelector('#empty-dataset-notice')));
    for (const page of ['overview', 'explore', 'eda', 'quality']) { await nav(page); await assertSafeEmptyPage(page); }
    await nav('overview'); await browser.screenshot('empty-overview-desktop.png', { width: 1440, height: 1100 });
  });
  await check('Empty dataset action opens the complete exclusions table and translated reasons', async () => {
    await nav('overview'); await click('[data-action="go-excluded"]');
    await browser.waitFor(() => location.hash === '#quality' && document.querySelector('[data-action="quality-tab"][data-tab="excluded"]')?.getAttribute('aria-selected') === 'true');
    const info = await browser.evaluate(() => ({
      description: document.querySelector('.table-description')?.innerText,
      rowCount: document.querySelectorAll('tbody tr').length,
      reasons: document.querySelector('#excluded-reason')?.innerText,
      text: document.querySelector('#page-content').innerText,
    }));
    assert.ok(info.description.includes('90 / 90'), info.description);
    assert.equal(info.rowCount, 10);
    assert.ok(info.reasons.includes('Thiếu số chỗ'));
    assert.ok(info.reasons.includes('Xe mới'));
    assert.ok(!info.text.includes('seats_unknown'), 'Raw internal reason leaked instead of translated label');
    await change('#excluded-reason', 'not_used');
    assert.ok(await browser.evaluate(() => document.querySelector('.table-description').innerText.includes('8 / 90')));
    assert.equal(await browser.evaluate(() => document.querySelectorAll('tbody tr').length), 8);
    await change('#excluded-reason', ''); await browser.screenshot('empty-exclusions-desktop.png', { width: 1440, height: 1100 });
  });
  await check('Completed zero-row prepare displays warning with counts and translated reasons', async () => {
    fixture.completePrepare(true); await nav('crawl');
    await browser.waitFor(() => document.querySelector('#crawler-activity')?.innerText.includes('Chưa có tin hợp lệ'));
    const text = await browser.evaluate(() => document.querySelector('#crawler-activity').innerText);
    assert.ok(text.includes('90'), 'Missing excluded/input count');
    assert.ok(text.includes('0'), 'Missing accepted count');
    assert.ok(text.includes('Thiếu số chỗ'), 'Missing translated dominant reason');
    assert.ok(text.includes('Xe mới'), 'Missing translated secondary reason');
    assert.ok(text.includes('8'), 'Missing secondary reason count');
    assert.ok(!text.includes('Dataset đã sẵn sàng'), 'Empty prepare still announces ready for analysis');
    assert.ok(await browser.evaluate(() => Boolean(document.querySelector('[data-action="crawl-open-exclusions"]'))));
    await browser.screenshot('empty-prepare-desktop.png', { width: 1440, height: 1100 });
  });
  await check('Crawler warning opens its dataset directly at exclusions', async () => {
    await click('[data-action="crawl-open-exclusions"]');
    await browser.waitFor(() => location.hash === '#quality' && document.querySelector('[data-action="quality-tab"][data-tab="excluded"]')?.getAttribute('aria-selected') === 'true');
    assert.equal(await browser.evaluate(() => document.querySelector('#dataset-select').value), emptyId);
    assert.ok(await browser.evaluate(() => document.querySelector('.table-description').innerText.includes('90 / 90')));
  });
  await check('Nonempty prepare still announces a ready dataset and opens analysis', async () => {
    fixture.completePrepare(false); await nav('crawl'); await click('[data-action="crawl-refresh"]');
    await browser.waitFor(() => document.querySelector('#crawler-activity')?.innerText.includes('Dataset đã sẵn sàng'));
    assert.ok(!await browser.evaluate(() => document.querySelector('#crawler-activity').innerText.includes('Chưa có tin hợp lệ')));
    await click('[data-action="crawl-open-dataset"]');
    await browser.waitFor(`location.hash === '#overview' && document.querySelector('#dataset-select').value === ${JSON.stringify(fullSummary.id)}`);
    assert.equal(await browser.evaluate(() => document.querySelector('#empty-dataset-notice')), null);
    assert.equal(await browser.evaluate(() => document.querySelector('#filter-panel').hidden), false);
    assert.equal(await browser.evaluate(() => document.querySelector('.filter-summary b').textContent), String(fullSummary.accepted));
  });
  await check('Empty dataset and prepare warning remain readable without mobile overflow', async () => {
    await browser.send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: false });
    await selectDataset(emptyId); await assertSafeEmptyPage('mobile overview');
    await browser.screenshot('empty-overview-mobile.png', { width: 390, height: 1000 });
    fixture.completePrepare(true);
    await browser.evaluate(() => { location.hash = 'crawl'; });
    await browser.waitFor(() => Boolean(document.querySelector('#crawler-activity')));
    await click('[data-action="crawl-refresh"]');
    await browser.waitFor(() => document.querySelector('#crawler-activity')?.innerText.includes('Chưa có tin hợp lệ'));
    assert.ok(await browser.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
    await pause(4300);
    await browser.send('Emulation.setDeviceMetricsOverride', { width: 390, height: 1100, deviceScaleFactor: 1, mobile: false });
    await browser.evaluate(() => { const top = document.querySelector('#crawler-activity').closest('section').getBoundingClientRect().top + scrollY; scrollTo({ top: top - 125, behavior: 'instant' }); });
    await browser.screenshot('empty-prepare-mobile.png', { width: 390, height: 1100 });
  });
  await check('No browser exceptions, external requests, or mutation calls', async () => {
    assert.equal(browser.events.filter((event) => event.method === 'Runtime.exceptionThrown').length, 0);
    const external = browser.events.filter((event) => event.method === 'Network.requestWillBeSent' && /^https?:/.test(event.params.request.url) && !event.params.request.url.startsWith(baseUrl + '/'));
    assert.equal(external.length, 0, JSON.stringify(external));
    assert.ok(requests.every((request) => request.method === 'GET'), 'Fixture unexpectedly received a mutation');
  });
} catch (error) {
  results.push({ name: 'QA harness execution', status: 'failed', error: error.message }); console.error(error);
} finally {
  writeFileSync(path.join(outputDir, 'results.json'), JSON.stringify(results, null, 2));
  await browser.close();
  await new Promise((resolve) => server.close(resolve));
  console.log(JSON.stringify({ passed: results.filter((result) => result.status === 'passed').length, failed: results.filter((result) => result.status === 'failed').length }));
}
if (results.some((result) => result.status === 'failed')) process.exitCode = 1;
