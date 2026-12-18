/** Browser checks against an in-memory localhost API fixture. Never runs a crawler. */
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { CdpBrowser } from './cdp-browser.mjs';

const root = path.resolve('dashboard/dist');
const outputDir = path.resolve('dashboard/qa/crawler');
mkdirSync(outputDir, { recursive: true });
const pause = (ms = 100) => new Promise((resolve) => setTimeout(resolve, ms));
const clone = (value) => structuredClone(value);
const timestamp = () => new Date().toISOString();
const initialIndex = JSON.parse(readFileSync(path.join(root, 'data/index.json'), 'utf8'));
// Exercise a fixed exported version even after local crawls add newer datasets.
initialIndex.default_dataset_id = 'used-cars-v1-fa6cc76e87f47f19';
const initialDataset = JSON.parse(readFileSync(path.join(root, `data/${initialIndex.default_dataset_id}.json`), 'utf8'));
const newDatasetId = 'used-cars-v1-0000000000000001';
const token = 'qa-local-crawler-token';
const stats = () => ({ done: 0, pending: 10, inflight: 0, failed: 0, skipped: 0, items: 0, rejected: 0 });
const fixture = {
  requests: [], failNext: null, available: true, index: clone(initialIndex), extraDataset: null,
  state: {
    available: true, token,
    configuration: { sources: ['bonbanh', 'chotot', 'oto', 'all'], unlimited_sources: ['bonbanh','chotot','oto','all'], max_pages: { min: 1, max: null, default: null }, delay: { min: 0.5, max: 60, default: 0.5 } },
    active_job: null, last_job: null, jobs: [],
    runs: [
      { run_id: 'qa_existing_20261129', source: 'bonbanh', created_at: timestamp(), status: 'paused', resumable: true, raw_available: true, stats: { ...stats(), done: 12, items: 8 }, snapshot_file: 'raw/bonbanh_qa_existing_20261129.csv' },
      { run_id: 'qa_completed_20261129', source: 'chotot', created_at: timestamp(), status: 'complete', resumable: false, raw_available: true, stats: { ...stats(), done: 20, pending: 0, items: 15 }, snapshot_file: 'raw/chotot_qa_completed_20261129.csv' },
    ],
  },
  createJob(type, request) {
    const job = {
      id: `qa_job_${this.state.jobs.length + 1}`, type, status: 'running', created_at: timestamp(), started_at: timestamp(), finished_at: null,
      source: type === 'crawl' ? request.source || 'bonbanh' : null,
      run_id: type === 'crawl' ? request.resume || request.resume_run_id || request.run_id || `qa_new_run_${this.state.jobs.length + 1}` : null,
      request, progress: stats(), logs: [{ time: timestamp(), level: 'INFO', message: 'QA fixture started; no external traffic.' }], result: null, error: null,
    };
    this.state.jobs.unshift(job); this.state.active_job = job; this.state.last_job = job;
    return job;
  },
  complete(job, status = 'completed') {
    job.status = status; job.finished_at = timestamp();
    if (job.type === 'prepare' && status === 'completed') {
      this.extraDataset = clone(initialDataset); this.extraDataset.id = newDatasetId;
      this.extraDataset.manifest.dataset_id = newDatasetId;
      const summary = { ...clone(this.index.datasets[0]), id: newDatasetId, snapshot_count: 9 };
      this.index = { ...this.index, default_dataset_id: newDatasetId, datasets: [summary, ...this.index.datasets] };
      job.result = { dataset_id: newDatasetId, index: clone(this.index) };
    } else if (job.type === 'crawl') {
      job.result = { run_id: job.run_id, source: job.source, status: status === 'stopped' ? 'interrupted' : 'paused', ...job.progress };
      const saved = this.state.runs.find((run) => run.run_id === job.run_id);
      const run = { run_id: job.run_id, source: job.source, created_at: timestamp(), status: 'interrupted', resumable: true, raw_available: true, stats: clone(job.progress), snapshot_file: `raw/${job.source}_${job.run_id}.csv` };
      if (job.source !== 'all') { if (saved) Object.assign(saved, run); else this.state.runs.unshift(run); }
    }
    this.state.active_job = null; this.state.last_job = job;
  },
};

function json(response, status, body) {
  response.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' });
  response.end(JSON.stringify(body));
}
const server = createServer(async (request, response) => {
  const pathname = new URL(request.url, 'http://127.0.0.1').pathname;
  if (pathname.startsWith('/api/crawler/')) {
    if (request.method === 'GET' && pathname.endsWith('/state')) {
      if (!fixture.available) return json(response, 404, { error: 'No local crawler backend.' });
      return json(response, 200, fixture.state);
    }
    let body = '';
    for await (const chunk of request) body += chunk;
    const payload = body ? JSON.parse(body) : {};
    fixture.requests.push({ method: request.method, pathname, headers: request.headers, body: payload });
    if (request.headers['x-dashboard-token'] !== token) return json(response, 403, { error: 'Invalid QA fixture token.' });
    if (fixture.failNext) { const failure = fixture.failNext; fixture.failNext = null; return json(response, failure.status, { error: failure.error }); }
    if (pathname.endsWith('/stop')) {
      const job = fixture.state.active_job;
      if (!job) return json(response, 409, { error: 'Không có tác vụ đang chạy.' });
      job.status = 'stopping'; json(response, 200, { job });
      setTimeout(() => fixture.complete(job, 'stopped'), 300); return;
    }
    if (fixture.state.active_job) return json(response, 409, { error: 'Đang có tác vụ khác chạy.' });
    if (pathname.endsWith('/start')) return json(response, 202, { job: fixture.createJob('crawl', payload) });
    if (pathname.endsWith('/prepare')) return json(response, 202, { job: fixture.createJob('prepare', payload) });
    return json(response, 404, { error: 'Unknown fixture endpoint.' });
  }
  if (pathname === '/data/index.json') return json(response, 200, fixture.index);
  if (pathname === `/data/${newDatasetId}.json` && fixture.extraDataset) return json(response, 200, fixture.extraDataset);
  const file = path.resolve(root, '.' + (pathname === '/' ? '/index.html' : pathname));
  if (file !== root && !file.startsWith(root + path.sep)) { response.writeHead(403); response.end(); return; }
  try {
    const mime = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.json': 'application/json; charset=utf-8', '.svg': 'image/svg+xml' }[path.extname(file)] || 'application/octet-stream';
    response.writeHead(200, { 'Content-Type': mime, 'Cache-Control': 'no-store' }); response.end(readFileSync(file));
  } catch { response.writeHead(404); response.end('Not found'); }
});

const browser = new CdpBrowser({ baseUrl: 'http://127.0.0.1:8503', outputDir });
const results = [];
async function check(name, run) {
  try { await run(); results.push({ name, status: 'passed' }); console.log(`PASS ${name}`); }
  catch (error) { results.push({ name, status: 'failed', error: error.message }); console.log(`FAIL ${name}: ${error.message}`); }
}
async function click(selector) {
  const clicked = await browser.evaluate((selector) => {
    const element = document.querySelector(selector); if (!element || element.disabled) return false;
    element.click(); return true;
  }, selector);
  assert.ok(clicked, `Missing/disabled control ${selector}`); await pause();
}
async function fill(selector, value) {
  await browser.evaluate(({ selector, value }) => {
    const element = document.querySelector(selector); element.value = value;
    element.dispatchEvent(new Event('input', { bubbles: true }));
    element.dispatchEvent(new Event('change', { bubbles: true }));
  }, { selector, value });
  await pause();
}
async function nav(page) {
  await click(`.nav-link[data-page="${page}"]`);
  await browser.waitFor(`document.querySelector('.nav-link[data-page="${page}"]').getAttribute('aria-current') === 'page'`);
}
async function waitUntil(test, message, timeout = 10000) {
  const end = Date.now() + timeout;
  while (Date.now() < end) { if (test()) return; await pause(50); }
  throw new Error(`Timed out: ${message}`);
}
async function ready() { await browser.waitFor(() => document.querySelector('#crawl-start') && !document.querySelector('#crawl-start').disabled); }
const lastRequest = () => fixture.requests.at(-1);
try {
  await new Promise((resolve, reject) => { server.once('error', reject); server.listen(8503, '127.0.0.1', resolve); });
  await browser.start();
  await browser.send('Network.setCacheDisabled', { cacheDisabled: true });
  await browser.send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 1100, deviceScaleFactor: 1, mobile: false });
  await browser.navigate('http://127.0.0.1:8503/#crawl'); await ready();
  await check('Crawl route defaults to all sources, no URL cap and 0.5 second delay', async () => {
    assert.equal(await browser.evaluate(() => document.querySelector('#crawl-source').value), 'all');
    assert.equal(await browser.evaluate(() => document.querySelector('#crawl-delay').value), '0.5');
    assert.equal(await browser.evaluate(() => document.querySelector('#crawl-max-pages').disabled), true);
    assert.deepEqual(await browser.evaluate(() => [...document.querySelectorAll('#crawl-source option')].map((option) => option.value)), ['all', 'bonbanh', 'chotot', 'oto']);
    assert.equal(await browser.evaluate(() => document.querySelector('#filter-panel').hidden), true);
    assert.equal(await browser.evaluate(() => document.querySelector('[data-run-id="qa_completed_20261129"]').disabled), true);
    assert.equal(await browser.evaluate(() => document.querySelector('[data-run-id="qa_existing_20261129"]').disabled), false);
    await browser.screenshot('crawl-desktop-initial.png', { width: 1440, height: 1100 });
  });
  await check('Invalid delay never posts a start request', async () => {
    const count = fixture.requests.length;
    await fill('#crawl-delay', '0'); await click('#crawl-start'); assert.equal(fixture.requests.length, count);
    await fill('#crawl-delay', '61'); await click('#crawl-start'); assert.equal(fixture.requests.length, count);
    await fill('#crawl-delay', '3.5');
  });
  await check('Start posts selected source, URL limit, delay and token; busy controls lock', async () => {
    await fill('#crawl-source', 'chotot');
    await click('#crawl-start'); await waitUntil(() => fixture.requests.length > 0, 'start request');
    const request = lastRequest();
    assert.equal(request.pathname, '/api/crawler/start'); assert.equal(request.headers['x-dashboard-token'], token);
    assert.deepEqual(request.body, { source: 'chotot', max_pages: null, delay: 3.5 });
    await browser.waitFor(() => Boolean(document.querySelector('[data-action="crawl-stop"]')));
    assert.equal(await browser.evaluate(() => document.querySelector('#crawl-start').disabled), true);
    assert.equal(await browser.evaluate(() => document.querySelector('#crawl-prepare').disabled), true);
    assert.ok(await browser.evaluate(() => document.querySelector('#crawler-activity').innerText.includes('Đang chạy')));
  });
  await check('Polling updates real progress and escaped logs; navigation preserves running job', async () => {
    fixture.state.active_job.progress = { ...stats(), done: 7, pending: 18, items: 4, failed: 1 };
    fixture.state.active_job.logs.push({ time: timestamp(), level: 'INFO', message: 'QA progress <b>literal</b>' });
    await browser.waitFor(() => document.querySelector('.job-log')?.innerText.includes('QA progress <b>literal</b>'));
    assert.equal(await browser.evaluate(() => document.querySelector('.job-log b')), null);
    assert.ok(await browser.evaluate(() => [...document.querySelectorAll('.job-progress-item')].some((item) => item.innerText.includes('Tin được lưu') && item.querySelector('strong').textContent === '4')));
    await nav('overview'); assert.equal(await browser.evaluate(() => document.querySelector('.filter-summary b').textContent), '790');
    await nav('crawl'); assert.ok(await browser.evaluate(() => Boolean(document.querySelector('[data-action="crawl-stop"]'))));
    await browser.screenshot('crawl-desktop-running.png', { width: 1440, height: 1100 });
  });
  await check('Stop posts job ID and shows saving before stopped state', async () => {
    const jobId = fixture.state.active_job.id;
    await click('[data-action="crawl-stop"]');
    assert.equal(lastRequest().pathname, '/api/crawler/stop'); assert.deepEqual(lastRequest().body, { job_id: jobId });
    assert.ok(await browser.evaluate(() => document.querySelector('#crawler-activity').innerText.includes('Đang dừng')));
    await browser.waitFor(() => document.querySelector('#crawler-activity').innerText.includes('Đã dừng'));
    await ready(); assert.equal(fixture.state.active_job, null);
  });
  await check('Resume existing checkpoint posts resume/retry and preserves source', async () => {
    await click('[data-action="crawl-resume"][data-run-id="qa_existing_20261129"]');
    assert.equal(await browser.evaluate(() => document.querySelector('#crawl-source').value), 'bonbanh');
    assert.equal(await browser.evaluate(() => document.querySelector('#crawl-source').disabled), true);
    await fill('#crawl-delay', '2.5');
    await click('[data-crawl-field="retry_failed"]'); await click('#crawl-start');
    assert.deepEqual(lastRequest().body, { source: 'bonbanh', max_pages: null, delay: 2.5, resume: 'qa_existing_20261129', retry_failed: true });
    fixture.complete(fixture.state.active_job);
    await ready(); await click('[data-action="crawl-new"]');
    assert.equal(await browser.evaluate(() => document.querySelector('#crawl-source').disabled), false);
  });
  await check('Concurrent batch posts all sources and displays individual progress and stop', async () => {
    await fill('#crawl-source', 'all'); await fill('#crawl-delay', '0.5'); await click('#crawl-start');
    assert.deepEqual(lastRequest().body, {source:'all',max_pages:null,delay:0.5});
    fixture.state.active_job.children=['bonbanh','chotot','oto'].map((source,index)=>({source,run_id:`child${index}`,status:'active',stats:{...stats(),items:100+index}}));
    await browser.waitFor(() => document.querySelector('#crawler-activity').innerText.includes('101 tin'));
    assert.ok(await browser.evaluate(() => document.querySelector('#crawler-activity').innerText.includes('102 tin')));
    await click('[data-action="crawl-stop"]'); await ready();
  });
  await check('All sources remain unlimited when switching or resuming Oto.com.vn', async () => {
    await fill('#crawl-source', 'oto');
    assert.equal(await browser.evaluate(() => document.querySelector('#crawl-max-pages-field').hidden), true);
    assert.equal(await browser.evaluate(() => document.querySelector('#crawl-max-pages').disabled), true);
    assert.equal(await browser.evaluate(() => document.querySelector('#crawl-all-note').hidden), false);
    assert.equal(await browser.evaluate(() => getComputedStyle(document.querySelector('#crawl-max-pages-field')).display), 'none');
    await fill('#crawl-source', 'bonbanh');
    assert.equal(await browser.evaluate(() => document.querySelector('#crawl-max-pages-field').hidden), true);
    assert.equal(await browser.evaluate(() => document.querySelector('#crawl-max-pages').disabled), true);
    await fill('#crawl-source', 'oto');
    await browser.screenshot('crawl-oto-unlimited.png', { width: 1440, height: 1100 });
    await click('#crawl-start');
    assert.equal(lastRequest().body.source, 'oto');
    assert.equal(lastRequest().body.max_pages, null);
    await browser.waitFor(() => document.querySelector('#crawler-activity').innerText.includes('Thu thập từ Oto.com.vn'));
    const runId = fixture.state.active_job.run_id;
    fixture.complete(fixture.state.active_job); await ready();
    await browser.waitFor(() => [...document.querySelectorAll('#prepare-run option')].some(option => option.textContent.includes('Oto.com.vn')));
    assert.ok(await browser.evaluate(runId => document.querySelector(`[data-run-id="${runId}"]`).closest('.run-item').innerText.includes('Oto.com.vn'), runId));
    await click(`[data-action="crawl-resume"][data-run-id="${runId}"]`);
    assert.equal(await browser.evaluate(() => document.querySelector('#crawl-source').disabled), true);
    assert.equal(await browser.evaluate(() => document.querySelector('#crawl-max-pages').disabled), true);
    assert.equal(await browser.evaluate(() => document.activeElement.id), 'crawl-start');
    await click('#crawl-start');
    assert.equal(lastRequest().body.resume, runId);
    assert.equal(lastRequest().body.max_pages, null);
    fixture.complete(fixture.state.active_job); await ready();
    await click('[data-action="crawl-new"]');
  });
  await check('Prepare request refreshes dataset selector and opens new dataset explicitly', async () => {
    await fill('#prepare-run', 'qa_existing_20261129'); await click('#crawl-prepare');
    assert.equal(lastRequest().pathname, '/api/crawler/prepare'); assert.deepEqual(lastRequest().body, { run_id: 'qa_existing_20261129' });
    assert.equal(await browser.evaluate(() => document.querySelector('#crawl-start').disabled), true);
    assert.equal(await browser.evaluate(() => Boolean(document.querySelector('[data-action="crawl-stop"]'))), false);
    fixture.complete(fixture.state.active_job);
    await browser.waitFor(`document.querySelectorAll('#dataset-select option').length === ${initialIndex.datasets.length + 1}`);
    assert.equal(await browser.evaluate(() => document.querySelector('#dataset-select').value), initialIndex.default_dataset_id);
    await browser.waitFor(() => Boolean(document.querySelector('[data-action="crawl-open-dataset"]')));
    await click('[data-action="crawl-open-dataset"]');
    await browser.waitFor(() => location.hash === '#overview' && document.querySelector('#dataset-select').value === 'used-cars-v1-0000000000000001');
    assert.equal(await browser.evaluate(() => document.querySelector('.filter-summary b').textContent), '790');
  });
  await check('Busy response and failed job expose clear recoverable error messages', async () => {
    await nav('crawl'); await ready();
    fixture.failNext = { status: 409, error: 'QA busy: đã có tác vụ khác chạy.' };
    await click('#crawl-start');
    await browser.waitFor(() => document.querySelector('#crawler-capability').innerText.includes('QA busy'));
    assert.equal(fixture.state.active_job, null); await ready();
    await click('#crawl-start'); const job = fixture.state.active_job;
    fixture.complete(job, 'failed'); job.result.status = 'blocked'; job.error = 'QA fixture: nguồn chặn truy cập.';
    await browser.waitFor(() => document.querySelector('#crawler-activity').innerText.includes('QA fixture: nguồn chặn truy cập.'));
    assert.ok(await browser.evaluate(() => document.querySelector('#crawler-activity').innerText.includes('Nguồn đã chặn truy cập')));
    await ready();
  });
  await check('Static backend404 disables controls with Python server instructions and recovers', async () => {
    fixture.available = false; await click('[data-action="crawl-refresh"]');
    await browser.waitFor(() => document.querySelector('#crawler-capability').innerText.includes('python -m car_data dashboard'));
    assert.equal(await browser.evaluate(() => document.querySelector('#crawl-start').disabled), true);
    assert.equal(await browser.evaluate(() => document.querySelector('#crawl-prepare').disabled), true);
    fixture.available = true; await click('[data-action="crawl-refresh"]'); await ready();
  });
  await check('Existing four-page overview/explorer/EDA/quality smoke remains correct', async () => {
    await nav('overview'); assert.equal(await browser.evaluate(() => document.querySelector('.filter-summary b').textContent), '790');
    await fill('#filter-brand', 'Toyota'); assert.equal(await browser.evaluate(() => document.querySelector('.filter-summary b').textContent), '131');
    await nav('explore'); assert.equal(await browser.evaluate(() => document.querySelectorAll('tbody tr').length), 12);
    await nav('eda'); assert.ok(await browser.evaluate(() => document.querySelector('#eda-histogram svg').getAttribute('aria-label').includes('131 tin')));
    await nav('quality'); assert.ok(await browser.evaluate(() => document.querySelector('.pipeline').innerText.includes('897')));
    await click('[data-action="reset-filters"]');
  });
  await check('Description fills are informational and conflicts have accurate review labels', async () => {
    fixture.extraDataset.rows.forEach(row => { row.quality_flags = ['description_filled_mileage']; });
    fixture.extraDataset.rows[0].quality_flags = ['description_conflict_mileage'];
    await browser.navigate('http://127.0.0.1:8503/?description-qa=1#quality');
    await browser.waitFor(() => Boolean(document.querySelector('.quality-metrics')));
    assert.equal(await browser.evaluate(() => document.querySelector('.quality-metrics .metric-value').textContent.trim()), '1');
    assert.ok(await browser.evaluate(() => document.querySelector('.status-review').textContent.includes('Mâu thuẫn với mô tả: Kilomet')));
    await click('[data-action="detail"]');
    assert.ok(await browser.evaluate(() => document.querySelector('.drawer-body').innerText.includes('Mâu thuẫn với mô tả: Kilomet')));
    await click('[data-action="close-drawer"]'); await nav('explore');
    await browser.evaluate(id => [...document.querySelectorAll('.vehicle-title')].find(button => button.dataset.id !== id).click(), fixture.extraDataset.rows[0].observation_id);
    assert.ok(await browser.evaluate(() => document.querySelector('.drawer-body').innerText.includes('Bổ sung từ mô tả: Kilomet')));
    assert.ok(await browser.evaluate(() => document.querySelector('.drawer-body').innerText.includes('description_audit.csv')));
    await click('[data-action="close-drawer"]');
  });
  await check('Mobile390 crawler page, configuration and navigation avoid overflow', async () => {
    await browser.send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: false });
    await browser.navigate('http://127.0.0.1:8503/#crawl'); await ready();
    assert.ok(await browser.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
    await browser.screenshot('crawl-mobile.png', { width: 390, height: 1100 });
    await click('[data-action="toggle-nav"]'); await nav('overview');
    assert.equal(await browser.evaluate(() => document.body.classList.contains('nav-open')), false);
    await click('[data-action="toggle-nav"]'); await nav('crawl');
    assert.equal(await browser.evaluate(() => document.body.classList.contains('nav-open')), false);
    assert.ok(await browser.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
    await fill('#crawl-max-pages', '40'); await fill('#crawl-delay', '4');
    assert.equal(await browser.evaluate(() => document.querySelector('#crawl-max-pages').value), '40');
  });
  await check('No browser exceptions or external HTTP requests; all writes used fixture token', async () => {
    assert.equal(browser.events.filter((event) => event.method === 'Runtime.exceptionThrown').length, 0);
    const external = browser.events.filter((event) => event.method === 'Network.requestWillBeSent' && /^https?:/.test(event.params.request.url) && !event.params.request.url.startsWith('http://127.0.0.1:8503/'));
    assert.equal(external.length, 0, JSON.stringify(external));
    assert.ok(fixture.requests.every((request) => request.headers['x-dashboard-token'] === token));
  });
} catch (error) {
  results.push({ name: 'QA harness execution', status: 'failed', error: error.message }); console.error(error);
} finally {
  writeFileSync(path.join(outputDir, 'results.json'), JSON.stringify(results, null, 2));
  writeFileSync(path.join(outputDir, 'requests.json'), JSON.stringify(fixture.requests, null, 2));
  await browser.close();
  await new Promise((resolve) => server.close(resolve));
  console.log(JSON.stringify({ passed: results.filter((result) => result.status === 'passed').length, failed: results.filter((result) => result.status === 'failed').length }));
}
if (results.some((result) => result.status === 'failed')) process.exitCode = 1;
