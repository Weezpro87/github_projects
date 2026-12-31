// Renders the demo with each technique on and off and fails if any of them errors or changes nothing.
// Usage: node shots.mjs THREE_DIR OUT_DIR [name,name]   THREE_DIR is node_modules/three (0.186.x). Needs Playwright with Chromium.
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module'; import { fileURLToPath } from 'node:url';
const { chromium } = createRequire(import.meta.url)('playwright'), [, , three, out, pick] = process.argv, root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'); fs.mkdirSync(out, { recursive: true });
export const SHOTS = {
  model: { off: 'model', d: { at: -8, cam: [6.2, 1.55, 5.2], look: [-0.4, 0.75, 0], fov: 36 } },
  paint: { off: 'paint', d: { at: -8, cam: [2.7, 1.25, 2.5], look: [0.7, 0.62, 0], fov: 30 } },
  reflect: { off: 'reflect', d: { at: 9, cam: [3.4, 1.0, 3.6], look: [0, 0.68, 0], fov: 32 } },
  parallax: { off: 'parallax', d: { at: -20, cam: [6.5, 0.75, 3.4], look: [3.2, 0, 1.2], fov: 38 } },
  leaf: { off: 'leaf', d: { at: -30, cam: [-2, 1.5, -2.4], look: [8, 4.6, -5.6], fov: 48 } },
  shadow: { q: 'cascades=1&map=1024', d: { at: -10, cam: [-5.5, 2.3, 3.4], look: [4, 0.4, 0], fov: 42 } },
  ripple: { off: 'ripple', d: { at: 7, cam: [3.6, 1.35, 9.4], look: [-0.6, 0.3, 2], fov: 36 } },
  smoke: { off: 'smoke', d: { at: -4, t: 0.7, speed: 3, smoke: true, cam: [3.2, 1.5, 7.6], look: [-3.0, 1.0, 0], fov: 42 } },
  haze: { off: 'haze', d: { at: -12, t: 0.4, speed: 1, fire: true, cam: [-6.4, 1.05, 2.3], look: [-1, 0.75, -0.2], fov: 32 } },
  rays: { off: 'rays', d: { at: -36, cam: [-7.5, 1.2, -1.6], look: [6, 3.4, -2.4], fov: 52 } },
  blur: { off: 'blur', d: { at: -20, t: 0.8, speed: 26, fire: true, cam: [-1.2, 1.15, 6.2], look: [0.1, 0.8, 0], fov: 38 } },
};
const T = { '.html': 'text/html', '.js': 'text/javascript' }, srv = http.createServer((q, s) => { const u = decodeURIComponent(new URL(q.url, 'http://x').pathname), f = u.startsWith('/three/') ? path.join(three, u.slice(7)) : path.join(root, u); fs.readFile(f, (e, b) => { s.writeHead(e ? 404 : 200, { 'content-type': T[path.extname(f)] ?? 'application/octet-stream' }); s.end(b); }); }).listen(0, '127.0.0.1');
await new Promise((r) => srv.once('listening', r)); const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }); let bad = 0;
const open = async (q) => { const p = await b.newPage({ viewport: { width: 1280, height: 720 } }), errs = []; p.on('console', (m) => { if (['error', 'warning'].includes(m.type()) && !/GL Driver Message|favicon|404/.test(m.text())) errs.push(m.text().slice(0, 1500)); }); p.on('pageerror', (e) => errs.push(e.message)); await p.goto(`http://127.0.0.1:${srv.address().port}/assets/demo.html?still&${q}`); await p.waitForFunction('window.ready', null, { timeout: 90000 }).catch(() => errs.push('page never became ready')); return { p, errs }; };
const snap = async ({ p }, d, name) => { await p.evaluate((d) => draw(d), d); const url = await p.evaluate(async (d) => { draw(d); return document.querySelector('canvas').toDataURL('image/png'); }, d); fs.writeFileSync(path.join(out, name + '.png'), Buffer.from(url.split(',')[1], 'base64')); return url; };
const main = await open(''); if (main.errs.length) { console.log('ERROR', main.errs.slice(0, 3).join('\n')); bad++; }
// a white room must make bare metal bright; catches the CSM add-on bug described in realism.js
if (!main.errs.length) { const g = await main.p.evaluate(() => { const r = new THREE.WebGLRenderer({ preserveDrawingBuffer: true }), s = new THREE.Scene(), e = new THREE.Scene(), c = new THREE.PerspectiveCamera(40, 1, 0.1, 100); r.setSize(64, 64); e.add(new THREE.Mesh(new THREE.BoxGeometry(50, 50, 50), new THREE.MeshBasicMaterial({ side: THREE.BackSide }))); s.environment = new THREE.PMREMGenerator(r).fromScene(e).texture; s.add(new THREE.Mesh(new THREE.SphereGeometry(1), new THREE.MeshStandardMaterial({ metalness: 1, roughness: 0.3 }))); c.position.z = 3; r.render(s, c); const k = document.createElement('canvas'), x = k.getContext('2d'); x.drawImage(r.domElement, 0, 0); r.dispose(); return x.getImageData(32, 32, 1, 1).data[1]; }); console.log(`${g > 200 ? 'PASS' : 'FAIL'} metal     reflects its surroundings (${g} of 255)`); bad += g <= 200; }
if (!main.errs.includes('page never became ready')) for (const n of (pick ? pick.split(',') : Object.keys(SHOTS))) { const S = SHOTS[n], t0 = Date.now(), a = await snap(main, S.d, n + '_on'); let c; if (S.q) { const o = await open(S.q); c = await snap(o, S.d, n + '_off'); await o.p.close(); } else c = await snap(main, { ...S.d, off: [S.off] }, n + '_off');
  const diff = await main.p.evaluate(async ([x, y]) => { const L = async (u) => { const i = new Image(); i.src = u; await i.decode(); const k = document.createElement('canvas'); k.width = i.width; k.height = i.height; const g = k.getContext('2d'); g.drawImage(i, 0, 0); return g.getImageData(0, 0, i.width, i.height).data; }, A = await L(x), B = await L(y); let n = 0; for (let i = 0; i < A.length; i += 4) if (Math.abs(A[i] - B[i]) + Math.abs(A[i + 1] - B[i + 1]) + Math.abs(A[i + 2] - B[i + 2]) > 24) n++; return (n / (A.length / 4)) * 100; }, [a, c]);
  const ok = diff > 0.25 && !main.errs.length; bad += !ok; console.log(`${ok ? 'PASS' : 'FAIL'} ${n.padEnd(9)} changes ${diff.toFixed(1)}% of the picture  ${Date.now() - t0}ms`); if (main.errs.length) { console.log(main.errs.splice(0).slice(0, 2).join('\n')); } }
await b.close(); srv.close(); process.exit(bad ? 1 : 0);
