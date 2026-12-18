import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';

const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

/** Minimal dependency-free Chrome DevTools client for local dashboard QA. */
export class CdpBrowser {
  constructor({ baseUrl = 'http://127.0.0.1:8000', port = 9337, outputDir = 'dashboard/qa' } = {}) {
    this.baseUrl = baseUrl;
    this.port = port;
    this.outputDir = path.resolve(outputDir);
    this.pending = new Map();
    this.events = [];
    this.nextId = 1;
  }

  async start() {
    const candidates = [
      process.env.CHROME_PATH,
      'C:/Program Files/Google/Chrome/Application/chrome.exe',
      'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
    ].filter(Boolean);
    const executable = candidates.find((candidate) => existsSync(candidate));
    if (!executable) throw new Error('No installed Chrome or Edge executable found.');
    mkdirSync(this.outputDir, { recursive: true });
    this.process = spawn(executable, [
      '--headless=new', '--disable-gpu', '--disable-gpu-sandbox', '--in-process-gpu',
      '--no-sandbox', '--no-first-run', '--no-default-browser-check',
      '--disable-background-networking', '--disable-sync', '--metrics-recording-only',
      '--disable-extensions', `--remote-debugging-port=${this.port}`,
      `--user-data-dir=${path.join(this.outputDir, 'browser-profile')}`, 'about:blank',
    ], { windowsHide: true, stdio: ['ignore', 'ignore', 'pipe'] });
    this.browserOutput = '';
    this.process.stderr.on('data', (chunk) => { this.browserOutput += chunk.toString(); });
    let target;
    for (let attempt = 0; attempt < 100; attempt++) {
      try {
        const response = await fetch(`http://127.0.0.1:${this.port}/json/list`);
        const targets = await response.json();
        target = targets.find((item) => item.type === 'page');
        if (target?.webSocketDebuggerUrl) break;
      } catch { /* Chrome is still starting. */ }
      await delay(100);
    }
    if (!target?.webSocketDebuggerUrl) throw new Error(`Chrome did not start: ${this.browserOutput}`);
    this.socket = new WebSocket(target.webSocketDebuggerUrl);
    await new Promise((resolve, reject) => {
      this.socket.addEventListener('open', resolve, { once: true });
      this.socket.addEventListener('error', reject, { once: true });
    });
    this.socket.addEventListener('message', ({ data }) => {
      const message = JSON.parse(data);
      if (message.id) {
        const request = this.pending.get(message.id);
        if (!request) return;
        clearTimeout(request.timeout);
        this.pending.delete(message.id);
        if (message.error) request.reject(new Error(JSON.stringify(message.error)));
        else request.resolve(message.result);
      } else this.events.push(message);
    });
    await this.send('Page.enable');
    await this.send('Runtime.enable');
    await this.send('Network.enable');
    return this;
  }

  send(method, params = {}) {
    const id = this.nextId++;
    return new Promise((resolve, reject) => {
      const timeout = setTimeout(() => {
        this.pending.delete(id);
        reject(new Error(`CDP timeout: ${method}`));
      }, 15000);
      this.pending.set(id, { resolve, reject, timeout });
      this.socket.send(JSON.stringify({ id, method, params }));
    });
  }

  async evaluate(expression, arg) {
    const source = typeof expression === 'function'
      ? `(${expression.toString()})(${JSON.stringify(arg)})`
      : expression;
    const result = await this.send('Runtime.evaluate', {
      expression: source, returnByValue: true, awaitPromise: true,
    });
    if (result.exceptionDetails) throw new Error(JSON.stringify(result.exceptionDetails));
    return result.result.value;
  }

  async waitFor(expression, timeoutMs = 10000) {
    const deadline = Date.now() + timeoutMs;
    while (Date.now() < deadline) {
      if (await this.evaluate(expression)) return;
      await delay(100);
    }
    throw new Error(`Timed out waiting for: ${expression.toString()}`);
  }

  async navigate(url = this.baseUrl) {
    await this.send('Page.navigate', { url });
    await this.waitFor(() => document.readyState === 'complete');
  }

  async screenshot(name, { width = 1440, height = 1000, mobile = false } = {}) {
    await this.send('Emulation.setDeviceMetricsOverride', {
      width, height, deviceScaleFactor: 1, mobile,
    });
    await delay(200);
    const result = await this.send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false });
    const file = path.join(this.outputDir, name);
    writeFileSync(file, Buffer.from(result.data, 'base64'));
    return file;
  }

  async close() {
    try { if (this.socket?.readyState === WebSocket.OPEN) await this.send('Browser.close'); } catch { /* already closed */ }
    this.socket?.close();
    for (const request of this.pending.values()) clearTimeout(request.timeout);
    this.pending.clear();
    if (this.process && this.process.exitCode === null) this.process.kill();
  }
}
