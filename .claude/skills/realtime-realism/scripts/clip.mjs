// Renders the demo as film frames, the same way a real shot would be: every frame is a function of time.
// Usage: node clip.mjs THREE_DIR OUT_DIR [worker/of]   then: ffmpeg -framerate 24 -i OUT_DIR/f%04d.png -crf 16 -pix_fmt yuv420p clip.mp4
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module'; import { fileURLToPath } from 'node:url';
const { chromium } = createRequire(import.meta.url)('playwright'), [, , three, out, part = '0/1'] = process.argv, [k, n] = part.split('/').map(Number), root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'); fs.mkdirSync(out, { recursive: true });
const mix = (a, b, t) => (Array.isArray(a) ? a.map((v, i) => mix(v, b[i], t)) : a + (b - a) * t), ALL = ['model', 'paint', 'reflect', 'parallax', 'leaf', 'ripple', 'smoke', 'haze', 'rays', 'blur'];
export const CLIP = [ // frames, options shared by the shot, and camera moves from a to b
  { frames: 24, d: { at: -40, speed: 9, off: ALL, look: [0.4, 0.75, 0] }, a: { cam: [5.6, 1.3, 4.6], fov: 38 }, b: { cam: [5.2, 1.25, 4.3], fov: 37 } },
  { frames: 40, d: { at: -40, speed: 9, t0: 1, look: [0.4, 0.75, 0] }, a: { cam: [5.2, 1.25, 4.3], fov: 37 }, b: { cam: [4.2, 0.95, 3.7], fov: 36 } },
  { frames: 36, d: { at: -24, speed: 25, fire: true, look: [0.2, 0.75, 0] }, a: { cam: [-2.4, 0.9, 5.4], fov: 40 }, b: { cam: [0.6, 1.0, 5.6], fov: 40 } },
  { frames: 40, d: { at: -12, speed: 7, smoke: true, look: [-1.7, 0.95, 0] }, a: { cam: [4.4, 0.8, 5.4], fov: 40 }, b: { cam: [2.2, 1.15, 6.6], fov: 41 } },
];
const T = { '.html': 'text/html', '.js': 'text/javascript' }, srv = http.createServer((q, s) => { const u = decodeURIComponent(new URL(q.url, 'http://x').pathname), f = u.startsWith('/three/') ? path.join(three, u.slice(7)) : path.join(root, u); fs.readFile(f, (e, b) => { s.writeHead(e ? 404 : 200, { 'content-type': T[path.extname(f)] ?? 'application/octet-stream' }); s.end(b); }); }).listen(0, '127.0.0.1');
await new Promise((r) => srv.once('listening', r)); const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage(); p.on('pageerror', (e) => { console.log('ERR', e.message); process.exitCode = 1; });
await p.goto(`http://127.0.0.1:${srv.address().port}/assets/demo.html?still`); await p.waitForFunction('window.ready', null, { timeout: 90000 }); let f = 0, first = true;
for (const s of CLIP) for (let i = 0; i < s.frames; i++, f++) { if (f % n !== k || fs.existsSync(path.join(out, `f${String(f).padStart(4, '0')}.png`))) continue; const u = i / (s.frames - 1), e = u * u * (3 - 2 * u), d = { ...s.d, t: (s.d.t0 ?? 0) + i / 24, cam: mix(s.a.cam, s.b.cam, e), fov: mix(s.a.fov, s.b.fov, e) }; if (first) { await p.evaluate((d) => draw({ ...d, off: [] }), d); await p.evaluate((d) => draw(d), d); first = false; }
  const url = await p.evaluate((d) => { draw(d); return document.querySelector('canvas').toDataURL('image/png'); }, d); fs.writeFileSync(path.join(out, `f${String(f).padStart(4, '0')}.png`), Buffer.from(url.split(',')[1], 'base64')); }
await b.close(); srv.close();
