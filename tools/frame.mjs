// Plays the packed zip the way itch.io shows it: unpacked in an empty folder, from another address, in a frame that opens on a click.
//   node tools/frame.mjs            checks it in Chrome and stops
//   node tools/frame.mjs --serve    only serves it, at http://127.0.0.1:5300/ (for tools/ff.mjs or your own browser)
import { execFileSync } from 'node:child_process';
import { createReadStream, existsSync, mkdirSync, mkdtempSync, readdirSync, rmSync, statSync } from 'node:fs';
import { createServer } from 'node:http';
import { tmpdir } from 'node:os';
import { extname, join, normalize, resolve } from 'node:path';

const dir = mkdtempSync(join(tmpdir(), 'frost-heave-zip-')), W = +(process.argv[3] ?? 1280), H = +(process.argv[4] ?? 720);
execFileSync(join(process.env.SystemRoot, 'System32', 'tar.exe'), ['-xf', resolve('frost-heave.zip'), '-C', dir]);
const KIND = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.glb': 'model/gltf-binary', '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.woff2': 'font/woff2', '.ogg': 'audio/ogg', '.mp3': 'audio/mpeg', '.m4a': 'audio/mp4', '.json': 'application/json', '.svg': 'image/svg+xml' };
const lost = [], PLACE = '/html/1234567/';
const game = createServer((q, a) => {
  const p = decodeURIComponent(new URL(q.url, 'http://x').pathname), f = p.startsWith(PLACE) ? normalize(join(dir, p.slice(PLACE.length) || 'index.html')) : '';
  if (!f.startsWith(dir) || !existsSync(f) || statSync(f).isDirectory()) { lost.push(p); a.writeHead(404).end(); return; }
  a.writeHead(200, { 'content-type': KIND[extname(f)] ?? 'application/octet-stream', 'content-length': statSync(f).size, 'cache-control': 'max-age=60' }); createReadStream(f).pipe(a);
});
const outer = createServer((q, a) => { a.writeHead(200, { 'content-type': 'text/html' }).end(`<!doctype html><meta charset="utf-8"><title>Frost Heave by itch</title><style>body{margin:0;background:#dfe8f3;font:16px sans-serif}#w{width:${W}px;height:${H}px;margin:0 auto;background:#111;display:grid;place-items:center}iframe{border:0;width:100%;height:100%}p{max-width:${W}px;margin:20px auto;height:900px}</style>
<div id="w"><button id="run" style="font-size:22px;padding:12px 26px">Run game</button></div><p>The page goes on below the game, so arrow keys and the wheel could scroll it.</p>
<script>document.querySelector('#run').onclick=()=>{document.querySelector('#w').innerHTML='<iframe id="game_drop" allow="autoplay; fullscreen *; geolocation; microphone; camera; midi; monetization; xr-spatial-tracking; gamepad; gyroscope; accelerometer; xr; cross-origin-isolated; web-share" allowfullscreen scrolling="no" src="http://localhost:5301${PLACE}index.html"></iframe>'}</script>`); });
await Promise.all([new Promise((f) => game.listen(5301, 'localhost', f)), new Promise((f) => outer.listen(5300, '127.0.0.1', f))]);
const tidy = () => { game.close(); outer.close(); rmSync(dir, { recursive: true, force: true }); };
if (process.argv.includes('--serve')) { console.log('http://127.0.0.1:5300/'); process.on('SIGINT', () => { tidy(); process.exit(); }); process.on('SIGTERM', () => { tidy(); process.exit(); }); await new Promise(() => {}); }

const { chromium } = await import('playwright-core');
const base = join(process.env.LOCALAPPDATA, 'ms-playwright'), rev = readdirSync(base).filter((n) => /^chromium-\d+$/.test(n)).sort().pop(), wrong = [], ok = (what, yes) => { console.log(yes ? '  ok ' : ' BAD ', what); if (!yes) wrong.push(what); };
const bro = await chromium.launch({ executablePath: join(base, rev, 'chrome-win64', 'chrome.exe'), headless: true, args: ['--headless=new', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--enable-gpu', '--mute-audio'] });
const page = await bro.newPage({ viewport: { width: W + 60, height: H + 80 } }), said = [];
// Chrome remarks on the list of permissions that itch.io gives its frame. That is none of the game's business.
const FRAME = /Unrecognized feature|Allow attribute will take precedence/;
page.on('console', (m) => { if (['error', 'warning'].includes(m.type()) && !FRAME.test(m.text())) said.push(m.text().slice(0, 300)); }); page.on('pageerror', (e) => said.push(String(e.stack ?? e).slice(0, 600)));
page.on('request', (r) => { if (!/^(http:\/\/(localhost:5301|127\.0\.0\.1:5300)|data:|blob:)/.test(r.url())) said.push('asked for ' + r.url()); });
try {
  await page.goto('http://127.0.0.1:5300/'); const t = Date.now(); await page.click('#run'); const box = await (await page.waitForSelector('#game_drop')).boundingBox();
  let frame; for (let i = 0; i < 100 && !frame; i++) { frame = page.frames().find((f) => f.url().includes('5301')); await page.waitForTimeout(50); }
  await frame.waitForFunction(() => /Click|could not/.test(document.querySelector('#load .said')?.textContent ?? ''), null, { timeout: 60000 }); console.log(`     loaded in ${((Date.now() - t) / 1000).toFixed(1)} s`);
  const still = async (where) => { for (const k of ['ArrowDown', 'PageDown', 'End']) await page.keyboard.press(k); await page.mouse.wheel(0, 400); await page.waitForTimeout(400); ok(`the page around it does not scroll: ${where}`, (await page.evaluate(() => scrollY)) === 0); };
  const at = (x, y) => [box.x + x * box.width, box.y + y * box.height], shot = async (n) => { mkdirSync('shots/frame', { recursive: true }); await page.screenshot({ path: `shots/frame/${n}.jpg`, type: 'jpeg', quality: 88 }); };
  await page.mouse.click(...at(0.5, 0.5)); await page.waitForTimeout(4200); await shot('1_title');
  ok('the title shows its menu', await frame.evaluate(() => /Play/.test(document.body.innerText)));
  ok('the game has the keyboard', await frame.evaluate(() => document.hasFocus()));
  await still('title'); await page.keyboard.press('ArrowUp'); await page.waitForTimeout(200);
  await page.keyboard.press('Enter'); await page.waitForTimeout(2500); await shot('2_opening'); await page.keyboard.press('Space'); await page.waitForTimeout(3500); await page.mouse.click(...at(0.5, 0.5)); await page.waitForTimeout(2500); await shot('3_lesson');
  ok('the lesson has begun', await frame.evaluate(() => /Feet first|ring|Behind the house/.test(document.body.innerText)));
  ok('the mouse is taken by the game', await frame.evaluate(() => !!document.pointerLockElement));
  await still('lesson');
  await page.keyboard.press('Escape'); await page.waitForTimeout(900); await shot('4_pause'); ok('Esc brings the pause', await frame.evaluate(() => /Go on|Resume|Pause|Settings/i.test(document.body.innerText))); await still('pause');
  await frame.getByText('Play on', { exact: true }).click(); await page.waitForTimeout(1500); await page.keyboard.press('Enter'); await page.waitForTimeout(2000); ok('Enter skips the lesson and stops at the cup', await frame.evaluate(() => /Midwinter Cup/.test(document.body.innerText)));
  ok('something is saved', await frame.evaluate(() => { try { return Object.keys(localStorage).length > 0; } catch { return false; } }));
} catch (e) { ok('plays through: ' + String(e.message ?? e).slice(0, 400), false); }
ok('no missing files' + (lost.length ? ': ' + [...new Set(lost)].join(', ') : ''), !lost.length); ok('no errors' + (said.length ? ':\n       ' + [...new Set(said)].join('\n       ') : ''), !said.length);
await bro.close(); tidy(); console.log(wrong.length ? `${wrong.length} things wrong` : 'plays in a frame'); process.exit(wrong.length ? 1 : 0);
