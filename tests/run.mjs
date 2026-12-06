// Serves this folder, opens each page in headless Chromium and fails on any
// three.js warning or error except the ones listed in ALLOWED.
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { extname, join, normalize } from 'node:path';
import { chromium } from 'playwright';

const root = new URL('.', import.meta.url).pathname;
const types = { '.html': 'text/html', '.js': 'text/javascript', '.glb': 'model/gltf-binary', '.wasm': 'application/wasm' };
const shell = (src) => `<!doctype html><div id=root></div><script type=module src=${src}></script>`;
const virtual = { '/pages/r3f.html': shell('/dist/App.js'), '/pages/r3f-webgpu.html': shell('/dist/Gpu.js') };

const ALLOWED = [
  /THREE\.Clock: This module has been deprecated/, // created inside React Three Fiber 9.8, not by user code
  /GL Driver Message/,                              // software GL noise in headless Chromium
];

const server = createServer(async (req, res) => {
  const path = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  if (path === '/favicon.ico') return res.writeHead(204).end();
  if (virtual[path]) return res.writeHead(200, { 'content-type': 'text/html' }).end(virtual[path]);
  try {
    const body = await readFile(join(root, normalize(path)));
    res.writeHead(200, { 'content-type': types[extname(path)] ?? 'application/octet-stream' }).end(body);
  } catch { res.writeHead(404).end(); }
}).listen(0);
const base = `http://localhost:${server.address().port}`;

const pages = ['/pages/webgl.html', '/pages/webgpu.html?gl', '/pages/r3f.html', '/pages/r3f-webgpu.html'];
// Set CHROMIUM_PATH to use an already-installed Chromium instead of 'npx playwright install'.
const browser = await chromium.launch(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {});
let failed = false;
for (const url of pages) {
  const page = await browser.newPage();
  const problems = [];
  page.on('console', (m) => { if (['warning', 'error'].includes(m.type()) && !ALLOWED.some((r) => r.test(m.text()))) problems.push(m.text()); });
  page.on('pageerror', (e) => problems.push(e.message));
  await page.goto(base + url);
  const result = await page.waitForFunction(() => window.__done, null, { timeout: 30000 }).then((h) => h.jsonValue()).catch(() => 'TIMEOUT');
  const ok = result !== 'TIMEOUT' && problems.length === 0;
  failed ||= !ok;
  console.log(`${ok ? 'PASS' : 'FAIL'} ${url} → ${result}`);
  problems.forEach((p) => console.log('   ', p.slice(0, 300)));
  await page.close();
}
await browser.close();
server.close();
process.exit(failed ? 1 : 0);
