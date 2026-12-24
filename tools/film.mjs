// Plays the game in a hidden browser, step by step, and photographs it. The dev server has to run (npm run dev).
//   node tools/film.mjs NAME "code" [width height] [query]
// In the code: go(s) plays on, until(event, side) plays until that happens, look(label) takes a picture for the sheet,
// strip(n, every) takes n pictures that many seconds apart, cam(x,y,z, tx,ty,tz, fov) puts the camera somewhere, say(...) prints.
import { mkdirSync, readdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { chromium } from 'playwright-core';

const [name, code, w = '640', h = '360', query = 'bot&seed=3'] = process.argv.slice(2);
const base = join(process.env.LOCALAPPDATA, 'ms-playwright'), rev = readdirSync(base).filter((n) => /^chromium-\d+$/.test(n)).sort().pop();
const bro = await chromium.launch({ executablePath: join(base, rev, 'chrome-win64', 'chrome.exe'), headless: true, args: ['--headless=new', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--enable-gpu', '--mute-audio', '--disable-background-timer-throttling', '--disable-renderer-backgrounding'] });
const page = await bro.newPage({ viewport: { width: +w, height: +h } });
page.on('console', (m) => { if (['error', 'warning'].includes(m.type())) console.log('PAGE', m.type(), m.text().slice(0, 1500)); });
page.on('pageerror', (e) => console.log('ERROR', String(e.stack || e).slice(0, 1500)));
await page.goto(`${process.env.URL_ ?? 'http://localhost:5190/'}?still&${query}`);
await page.waitForFunction(() => window.fh?.play, null, { timeout: 60000 });
const out = await page.evaluate(async ({ code }) => {
  const fh = window.fh, pics = [], log = []; let T = 0;
  const canvas = document.querySelector('canvas'), seen = []; const was = fh.play.onEvent; fh.play.onEvent = (e, m) => { seen.push({ ...e, at: m.t }); was(e, m); };
  const draw = (dt) => { T += dt; fh.play.draw(dt); const m = fh.play.match, s = fh.world.stadium; if (s) { s.update(dt, fh.sound.heat, 0); s.board.show(m.score[0], m.score[1], m.balls.reduce((q, b) => Math.max(q, b.value), 0)); } fh.stage.render(T); };
  const go = (s) => { const n = Math.max(1, Math.round(s * 60)); for (let i = 0; i < n; i++) { fh.play.advance((s / n) * 1000, 0); fh.play.t = fh.play.t; draw(s / n); } };
  const until = (t, side, max = 40) => { const from = seen.length; for (let i = 0; i < max * 60; i++) { go(1 / 60); const e = seen.slice(from).find((q) => q.t === t && (side === undefined || q.side === side)); if (e) return e; } return null; };
  const look = (label = '') => { fh.play.draw(0); fh.stage.render(T); const c = document.createElement('canvas'); c.width = canvas.width; c.height = canvas.height; const g = c.getContext('2d'); g.drawImage(canvas, 0, 0); if (label) { g.font = `600 ${Math.round(c.height / 20)}px sans-serif`; g.fillStyle = '#fff'; g.strokeStyle = '#000'; g.lineWidth = 3; g.strokeText(label, 8, c.height / 18); g.fillText(label, 8, c.height / 18); } pics.push(c); };
  const strip = (n, every) => { for (let i = 0; i < n; i++) { look((i * every).toFixed(2)); go(every); } };
  const cam = (x, y, z, tx, ty, tz, fov = 40) => { fh.camera.mode = 'free'; const c = fh.stage.cam; c.position.set(x, y, z); c.fov = fov; c.updateProjectionMatrix(); c.lookAt(tx, ty, tz); c.updateMatrixWorld(); };
  const say = (...l) => log.push(l.map((q) => (typeof q === 'string' ? q : JSON.stringify(q))).join(' '));
  await new Function('fh', 'go', 'until', 'look', 'strip', 'cam', 'say', 'seen', `return (async()=>{${code}\n})()`)(fh, go, until, look, strip, cam, say, seen);
  if (!pics.length) return { log };
  const n = pics.length, cols = n === 1 ? 1 : n <= 4 ? 2 : n <= 9 ? 3 : 4, pw = pics[0].width, ph = pics[0].height, rows = Math.ceil(n / cols), s = document.createElement('canvas'); s.width = cols * pw; s.height = rows * ph; const g = s.getContext('2d'); pics.forEach((p, i) => g.drawImage(p, (i % cols) * pw, Math.floor(i / cols) * ph));
  return { log, pic: s.toDataURL('image/jpeg', 0.92) };
}, { code }).catch((e) => ({ log: ['FAILED ' + String(e.stack || e).slice(0, 1500)] }));
for (const l of out.log) console.log(l);
if (out.pic) { mkdirSync('shots/film', { recursive: true }); writeFileSync(`shots/film/${name}.jpg`, Buffer.from(out.pic.split(',')[1], 'base64')); console.log(`shots/film/${name}.jpg`); }
await bro.close();
