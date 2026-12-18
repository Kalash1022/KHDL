import assert from 'node:assert/strict';
import { mkdirSync, readFileSync, readdirSync, writeFileSync, statSync } from 'node:fs';
import path from 'node:path';
import { CdpBrowser } from './cdp-browser.mjs';
import { filterRows, sortRows } from '../dist/data-utils.js';

const qaDir = path.resolve('dashboard/qa');
const downloadDir = path.join(qaDir, 'downloads');
mkdirSync(downloadDir, { recursive: true });
const browser = new CdpBrowser({ baseUrl: process.env.DASHBOARD_URL || 'http://127.0.0.1:8501', outputDir: qaDir });
const latestId = 'used-cars-v1-fa6cc76e87f47f19';
const oldId = 'used-cars-v1-d803ce41bc150544';
const loadData = (id) => JSON.parse(readFileSync(path.resolve(`dashboard/dist/data/${id}.json`), 'utf8'));
let dataset = loadData(latestId);
const results = [];
const pause = (ms = 100) => new Promise((resolve) => setTimeout(resolve, ms));
async function step(name, action) {
  try { await action(); results.push({ name, status: 'passed' }); console.log(`PASS ${name}`); }
  catch (error) { results.push({ name, status: 'failed', error: error.message }); console.log(`FAIL ${name}: ${error.message}`); }
}
async function click(selector) {
  const success = await browser.evaluate((selector) => {
    const element = document.querySelector(selector);
    if (!element || element.disabled) return false;
    if (typeof element.click === 'function') element.click();
    else element.dispatchEvent(new MouseEvent('click', { bubbles: true }));
    return true;
  }, selector);
  assert.ok(success, `Control absent/disabled: ${selector}`);
  await pause();
}
async function change(selector, value) {
  await browser.evaluate(({ selector, value }) => {
    const element = document.querySelector(selector);
    if (!element) throw new Error(`No element ${selector}`);
    element.value = value;
    element.dispatchEvent(new Event('change', { bubbles: true }));
  }, { selector, value });
  await pause();
}
async function search(value) {
  await browser.evaluate((value) => {
    const element = document.querySelector('[data-search]'); element.value = value;
    element.dispatchEvent(new Event('input', { bubbles: true }));
  }, value);
  await pause(300);
}
async function nav(page) {
  await click(`.nav-link[data-page="${page}"]`);
  await browser.waitFor(`document.querySelector('.nav-link[data-page="${page}"]').getAttribute('aria-current') === 'page'`);
}
async function count() {
  return browser.evaluate(() => Number(document.querySelector('.filter-title .filter-summary b').textContent.replaceAll('.', '')));
}
async function reset() {
  await browser.evaluate(() => document.querySelector('[data-action="reset-filters"]').click());
  await pause();
}
async function press(key, modifiers = 0) {
  await browser.send('Input.dispatchKeyEvent', { type: 'keyDown', key, code: key, modifiers });
  await browser.send('Input.dispatchKeyEvent', { type: 'keyUp', key, code: key, modifiers });
  await pause();
}
async function downloadAfter(action, extension) {
  const before = new Map(readdirSync(downloadDir).map((name) => [name, statSync(path.join(downloadDir, name)).mtimeMs]));
  await action();
  const end = Date.now() + 10000;
  while (Date.now() < end) {
    const name = readdirSync(downloadDir).find((name) => name.endsWith(extension) && (!before.has(name) || statSync(path.join(downloadDir, name)).mtimeMs > before.get(name)));
    if (name) return path.join(downloadDir, name);
    await pause(100);
  }
  throw new Error(`No completed ${extension} download`);
}

try {
  await browser.start();
  await browser.send('Page.setDownloadBehavior', { behavior: 'allow', downloadPath: downloadDir });
  await browser.send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false });
  await browser.navigate();
  await browser.waitFor(() => document.querySelectorAll('.metric-card').length > 0);
  await step('Default dataset uses latest790, correct summary', async () => {
    assert.equal(await count(), 790);
    assert.equal(await browser.evaluate(() => document.querySelector('#dataset-select').value), latestId);
    assert.equal(await browser.evaluate(() => document.querySelectorAll('#dataset-select option').length), 3);
    assert.ok(await browser.evaluate(() => document.querySelector('.metric-grid').innerText.includes('665,5')));
    await browser.screenshot('overview-desktop.png');
  });
  await step('Global filters update overview, explorer, EDA and quality', async () => {
    await change('#filter-brand', 'Toyota'); assert.equal(await count(), 131);
    assert.equal(await browser.evaluate(() => document.querySelector('.metric-value').textContent.trim()), '131');
    await nav('explore'); assert.equal(await count(), 131);
    assert.equal(await browser.evaluate(() => document.querySelectorAll('tbody tr').length), 12);
    await nav('eda'); assert.equal(await count(), 131);
    assert.ok(await browser.evaluate(() => document.querySelector('#eda-histogram svg').getAttribute('aria-label').includes('131 tin')));
    await nav('quality'); assert.equal(await count(), 131);
    assert.ok(await browser.evaluate(() => document.querySelector('.pipeline').innerText.includes('1.687')));
    assert.ok(await browser.evaluate(() => document.querySelector('.pipeline').innerText.includes('897')));
    assert.ok(await browser.evaluate(() => document.querySelector('.section-heading').innerText.includes('131 tin')));
  });
  await step('Each model/location/fuel/year/price filter matches source rows', async () => {
    const cases = [
      ['model', 'Camry'], ['location', 'Hà Nội'], ['fuel', 'electric'],
      ['yearFrom', '2020'], ['yearTo', '2018'], ['priceMin', '700'], ['priceMax', '1000'],
    ];
    for (const [key, value] of cases) {
      await reset(); await change(`#filter-${key}`, value);
      assert.equal(await count(), filterRows(dataset.rows, { [key]: value }).length, key);
    }
    await reset(); await change('#filter-brand', 'Toyota'); await change('#filter-model', 'Camry');
    await change('#filter-location', 'Hà Nội'); await change('#filter-priceMax', '1000');
    assert.equal(await count(), filterRows(dataset.rows, { brand: 'Toyota', model: 'Camry', location: 'Hà Nội', priceMax: '1000' }).length);
  });
  await step('Invalid range and empty state are clear; reset recovers', async () => {
    await reset(); await change('#filter-priceMin', '1000'); await change('#filter-priceMax', '500');
    assert.equal(await count(), 0);
    assert.ok(await browser.evaluate(() => Boolean(document.querySelector('.filter-error'))));
    await nav('explore'); assert.ok(await browser.evaluate(() => Boolean(document.querySelector('.empty-state'))));
    assert.equal(await browser.evaluate(() => document.querySelector('.export-button').disabled), true);
    await nav('eda'); assert.ok(await browser.evaluate(() => Boolean(document.querySelector('.chart-empty'))));
    await nav('quality'); assert.ok(await browser.evaluate(() => document.querySelector('.pipeline').innerText.includes('1.687')));
    await reset(); assert.equal(await count(), 790);
  });
  await step('Dataset switching resets filters and matches719/118 old data', async () => {
    await change('#dataset-select', oldId);
    await browser.waitFor(() => document.querySelector('.filter-title .filter-summary b')?.textContent === '719');
    dataset = loadData(oldId); assert.equal(await count(), 719);
    await change('#filter-brand', 'Toyota'); assert.equal(await count(), 118);
    await change('#dataset-select', latestId);
    await browser.waitFor(() => document.querySelector('.filter-title .filter-summary b')?.textContent === '790');
    dataset = loadData(latestId); assert.equal(await count(), 790);
    assert.equal(await browser.evaluate(() => document.querySelector('#filter-brand').value), '');
  });
  await step('Explorer sort, page size and pagination match rows', async () => {
    await nav('explore');
    let expected = sortRows(dataset.rows, 'price', 'asc');
    assert.equal(await browser.evaluate(() => document.querySelector('[data-action="detail"]').dataset.id), expected[0].observation_id);
    await click('[data-action="sort"][data-key="price"]'); expected = sortRows(dataset.rows, 'price', 'desc');
    assert.equal(await browser.evaluate(() => document.querySelector('[data-action="detail"]').dataset.id), expected[0].observation_id);
    await click('[data-action="table-page"][data-page="2"]');
    assert.equal(await browser.evaluate(() => document.querySelector('[data-action="detail"]').dataset.id), expected[12].observation_id);
    await change('[data-page-size]', '25');
    assert.equal(await browser.evaluate(() => document.querySelectorAll('tbody tr').length), 25);
    assert.ok(await browser.evaluate(() => document.querySelector('.table-footer').innerText.includes('1–25')));
  });
  await step('Explorer search, single record detail, focus trap and Escape', async () => {
    await search('5911362'); assert.equal(await count(), 1);
    await browser.evaluate(() => document.querySelector('[data-action="detail"]').focus());
    await click('[data-action="detail"]');
    assert.ok(await browser.evaluate(() => document.querySelector('[role="dialog"]').innerText.includes('5911362')));
    assert.equal(await browser.evaluate(() => document.activeElement.dataset.action), 'close-drawer');
    await press('Tab', 8);
    assert.equal(await browser.evaluate(() => document.activeElement.classList.contains('source-link')), true);
    await press('Tab'); assert.equal(await browser.evaluate(() => document.activeElement.dataset.action), 'close-drawer');
    await press('Escape'); assert.equal(await browser.evaluate(() => Boolean(document.querySelector('[role="dialog"]'))), false);
    assert.equal(await browser.evaluate(() => document.activeElement.dataset.action), 'detail');
    await nav('overview');
    const widths = await browser.evaluate(() => ({ total: document.documentElement.scrollWidth, viewport: innerWidth }));
    assert.ok(widths.total <= widths.viewport + 1, `Single-value chart overflow ${JSON.stringify(widths)}`);
    await browser.screenshot('overview-single-record.png');
    await nav('explore'); await search('khong co xe 00000'); assert.equal(await count(), 0);
    assert.ok(await browser.evaluate(() => Boolean(document.querySelector('.empty-state'))));
    await reset();
  });
  await step('Filtered CSV download contains correct header and131 rows', async () => {
    await change('#filter-brand', 'Toyota');
    const file = await downloadAfter(() => click('.export-button'), '.csv');
    const csv = readFileSync(file, 'utf8');
    assert.ok(csv.startsWith('\uFEFFsource,listing_id,brand,model'));
    assert.equal(csv.trim().split('\r\n').length, 132);
    assert.ok(csv.split('\r\n').slice(1).every((row) => row.includes(',Toyota,')));
    assert.ok(statSync(file).size > 1000);
  });
  await step('EDA four tabs, zoom, scatter selector and clickable point', async () => {
    await reset(); await nav('eda');
    await click('[data-action="eda-tab"][data-tab="price"]');
    await click('[data-price-focus]');
    assert.ok(await browser.evaluate(() => document.querySelector('.panel-subtitle').innerText.includes('trên 2 tỷ')));
    assert.equal(await browser.evaluate(() => document.querySelector('[data-price-focus]').checked), true);
    await click('[data-action="eda-tab"][data-tab="relations"]');
    await change('[data-scatter-field]', 'mileage');
    assert.ok(await browser.evaluate(() => document.querySelector('#eda-scatter svg').getAttribute('aria-label').includes('quãng đường')));
    await click('#eda-scatter [data-row-id]'); assert.ok(await browser.evaluate(() => Boolean(document.querySelector('[role="dialog"]')))); await press('Escape');
    await click('[data-action="eda-tab"][data-tab="groups"]');
    await change('[data-box-field]', 'fuel');
    assert.ok(await browser.evaluate(() => document.querySelector('#eda-boxplot svg').getAttribute('aria-label').includes('fuel')));
    await click('[data-action="eda-tab"][data-tab="coverage"]');
    assert.ok(await browser.evaluate(() => document.querySelectorAll('#page-content .chart svg').length >= 2));
    await browser.screenshot('eda-coverage-desktop.png');
  });
  await step('PNG chart download is a real PNG', async () => {
    const file = await downloadAfter(() => click('[data-action="export-chart"]'), '.png');
    const bytes = readFileSync(file); assert.equal(bytes.subarray(0, 8).toString('hex'), '89504e470d0a1a0a');
    assert.ok(bytes.length > 10000);
  });
  await step('Quality separates filtered rows and full897 exclusions, reason filter/export', async () => {
    await change('#filter-brand', 'Toyota'); await nav('quality'); assert.equal(await count(), 131);
    assert.ok(await browser.evaluate(() => document.querySelector('.pipeline').innerText.includes('897')));
    const flagged = dataset.rows.filter((row) => row.brand === 'Toyota' && row.quality_flags.length).length;
    assert.equal(await browser.evaluate(() => document.querySelector('.quality-metrics .metric-value').textContent.trim()), String(flagged));
    await click('[data-action="quality-tab"][data-tab="excluded"]');
    assert.ok(await browser.evaluate(() => document.querySelector('.table-description').innerText.includes('897 / 897')));
    await change('[data-excluded-reason]', 'duplicate_listing');
    const duplicates = dataset.excluded_rows.filter((row) => row.reasons.includes('duplicate_listing')).length;
    assert.ok(await browser.evaluate((n) => document.querySelector('.table-description').innerText.includes(`${n} / 897`), duplicates));
    await click('[data-action="excluded-detail"]');
    assert.ok(await browser.evaluate(() => document.querySelector('[role="dialog"]').innerText.includes('Lý do loại'))); await press('Escape');
    const file = await downloadAfter(() => click('[data-action="export-excluded"]'), '.csv');
    assert.ok(readFileSync(file, 'utf8').includes('reasons,validation_errors'));
    await browser.screenshot('quality-desktop.png');
  });
  await step('Mobile390 navigation and every page avoid horizontal document overflow', async () => {
    await reset();
    await browser.send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: false });
    for (const page of ['overview', 'explore', 'eda', 'quality']) {
      await click('[data-action="toggle-nav"]');
      assert.equal(await browser.evaluate(() => document.body.classList.contains('nav-open')), true);
      await nav(page);
      const geometry = await browser.evaluate(() => ({ total: document.documentElement.scrollWidth, viewport: innerWidth, navOpen: document.body.classList.contains('nav-open') }));
      assert.ok(geometry.total <= geometry.viewport + 1, `${page} overflow ${JSON.stringify(geometry)}`);
      assert.equal(geometry.navOpen, false);
      await browser.screenshot(`${page}-mobile.png`, { width: 390, height: 844, mobile: false });
    }
    await click('[data-action="toggle-nav"]'); await press('Escape');
    assert.equal(await browser.evaluate(() => document.body.classList.contains('nav-open')), false);
  });
  await step('No uncaught JS exceptions or failed local asset responses', async () => {
    const exceptions = browser.events.filter((event) => event.method === 'Runtime.exceptionThrown');
    const responses = browser.events.filter((event) => event.method === 'Network.responseReceived' && event.params.response.status >= 400);
    assert.equal(exceptions.length, 0, JSON.stringify(exceptions));
    assert.equal(responses.length, 0, JSON.stringify(responses));
  });
} catch (error) {
  results.push({ name: 'Harness execution', status: 'failed', error: error.message });
  console.error(error, browser.browserOutput);
} finally {
  writeFileSync(path.join(qaDir, 'browser-results.json'), JSON.stringify(results, null, 2));
  console.log(JSON.stringify({ passed: results.filter((r) => r.status === 'passed').length, failed: results.filter((r) => r.status === 'failed').length }));
  await browser.close();
}
if (results.some((result) => result.status === 'failed')) process.exitCode = 1;
