import assert from 'node:assert/strict';
import { mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { CdpBrowser } from './cdp-browser.mjs';

const browser = new CdpBrowser({ baseUrl: 'http://127.0.0.1:8501' });
const results = [];
const pause = (ms = 100) => new Promise((resolve) => setTimeout(resolve, ms));
async function check(name, run) {
  try { await run(); results.push({ name, status: 'passed' }); console.log(`PASS ${name}`); }
  catch (error) { results.push({ name, status: 'failed', error: error.message }); console.log(`FAIL ${name}: ${error.message}`); }
}
async function click(selector) {
  await browser.evaluate((selector) => document.querySelector(selector).click(), selector);
  await pause();
}
async function nav(page) { await click(`.nav-link[data-page="${page}"]`); }
try {
  await browser.start();
  await browser.send('Network.setCacheDisabled', { cacheDisabled: true });
  const downloadPath = path.resolve('dashboard/qa/downloads'); mkdirSync(downloadPath, { recursive: true });
  await browser.send('Page.setDownloadBehavior', { behavior: 'allow', downloadPath });
  await browser.send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: false });
  await browser.navigate();
  await browser.waitFor(() => document.querySelectorAll('.metric-card').length > 0);
  await check('Fresh390 filters collapsed, disclosure expands, filters apply, no overflow', async () => {
    assert.equal(await browser.evaluate(() => document.querySelector('#filter-fields').hidden), true);
    assert.equal(await browser.evaluate(() => document.querySelector('[data-action="toggle-filters"]').getAttribute('aria-expanded')), 'false');
    assert.equal(await browser.evaluate(() => getComputedStyle(document.querySelector('[data-action="toggle-filters"]')).display !== 'none'), true);
    await browser.screenshot('overview-mobile-collapsed-current.png', { width: 390, height: 844 });
    await click('[data-action="toggle-filters"]');
    assert.equal(await browser.evaluate(() => document.querySelector('#filter-fields').hidden), false);
    assert.equal(await browser.evaluate(() => document.querySelector('[data-action="toggle-filters"]').getAttribute('aria-expanded')), 'true');
    await browser.evaluate(() => { const element = document.querySelector('#filter-brand'); element.value = 'Toyota'; element.dispatchEvent(new Event('change', { bubbles: true })); });
    assert.equal(await browser.evaluate(() => document.querySelector('.filter-summary b').textContent), '131');
    assert.equal(await browser.evaluate(() => document.querySelector('#filter-fields').hidden), false);
    assert.ok(await browser.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
    await click('[data-action="toggle-filters"]');
    assert.equal(await browser.evaluate(() => document.querySelector('#filter-fields').hidden), true);
    assert.ok(await browser.evaluate(() => document.querySelector('.active-filters').innerText.includes('Toyota')));
    await click('[data-action="reset-filters"]');
  });
  await check('Single-price5911362 histogram rectangles stay inside SVG', async () => {
    await nav('explore');
    await browser.evaluate(() => { const input = document.querySelector('[data-search]'); input.value = '5911362'; input.dispatchEvent(new Event('input', { bubbles: true })); });
    await pause(300); await nav('overview');
    assert.equal(await browser.evaluate(() => document.querySelector('.filter-summary b').textContent), '1');
    const bounds = await browser.evaluate(() => {
      const svg = document.querySelector('#overview-price svg'), view = svg.viewBox.baseVal;
      return [...svg.querySelectorAll('rect')].map((rectangle) => ({
        x: rectangle.x.baseVal.value, y: rectangle.y.baseVal.value,
        width: rectangle.width.baseVal.value, height: rectangle.height.baseVal.value,
        viewWidth: view.width, viewHeight: view.height,
      }));
    });
    assert.equal(bounds.length, 25);
    assert.ok(bounds.every((rectangle) => rectangle.x >= 0 && rectangle.x + rectangle.width <= rectangle.viewWidth && rectangle.y >= 0 && rectangle.y + rectangle.height <= rectangle.viewHeight), JSON.stringify(bounds));
    assert.ok(await browser.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
    await browser.screenshot('single-record-mobile-current.png', { width: 390, height: 1000 });
    await click('[data-action="reset-filters"]');
  });
  await check('Toyota131 reasons PNG footer correctly states full897 exclusions', async () => {
    await browser.evaluate(() => { const element = document.querySelector('#filter-brand'); element.value = 'Toyota'; element.dispatchEvent(new Event('change', { bubbles: true })); });
    await nav('quality');
    assert.equal(await browser.evaluate(() => document.querySelector('.filter-summary b').textContent), '131');
    assert.equal(await browser.evaluate(() => document.querySelector('#quality-reasons').dataset.scope), 'dataset');
    assert.ok(await browser.evaluate(() => document.querySelector('#quality-reasons svg').textContent.includes('toàn bộ dataset')));
    await browser.evaluate(() => {
      globalThis.__qaCanvasCalls = [];
      const original = CanvasRenderingContext2D.prototype.fillText;
      CanvasRenderingContext2D.prototype.fillText = function (...args) { globalThis.__qaCanvasCalls.push(args[0]); return original.apply(this, args); };
    });
    await click('[data-action="export-chart"][data-chart-id="quality-reasons"]');
    await browser.waitFor(() => globalThis.__qaCanvasCalls.some((text) => text.includes('897 quan sát bị loại')));
    const footer = await browser.evaluate(() => globalThis.__qaCanvasCalls.at(-1));
    assert.ok(footer.includes('897 quan sát bị loại · toàn bộ dataset'), footer);
    assert.ok(!footer.includes('131'), footer);
    results.push({ name: 'Canvas footer evidence', status: 'info', text: footer });
    await click('[data-action="reset-filters"]');
  });
  await check('Current desktop overview renders updated chart sizes cleanly', async () => {
    await browser.send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 1500, deviceScaleFactor: 1, mobile: false });
    await browser.navigate();
    await browser.waitFor(() => document.querySelectorAll('.metric-card').length > 0);
    assert.equal(await browser.evaluate(() => document.querySelector('#overview-price svg').viewBox.baseVal.width), 620);
    assert.equal(await browser.evaluate(() => document.querySelector('#overview-brands svg').viewBox.baseVal.width), 560);
    assert.equal(await browser.evaluate(() => document.querySelector('#filter-fields').hidden), false);
    assert.ok(await browser.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
    await browser.screenshot('overview-desktop-current.png', { width: 1440, height: 1500 });
  });
  await check('No new browser exceptions or asset failures', async () => {
    assert.equal(browser.events.filter((event) => event.method === 'Runtime.exceptionThrown').length, 0);
    assert.equal(browser.events.filter((event) => event.method === 'Network.responseReceived' && event.params.response.status >= 400).length, 0);
  });
} finally {
  writeFileSync(path.resolve('dashboard/qa/targeted-regression-results.json'), JSON.stringify(results, null, 2));
  await browser.close();
}
if (results.some((result) => result.status === 'failed')) process.exitCode = 1;
