// Walks through the whole game in a hidden browser with a clock of its own, and photographs the page, menus and all.
//   node tools/walk.mjs NAME "run 3; shot title; key Enter; run 1; shot cup" [width height] [query]
// run S: S seconds pass. shot L: a picture. key K, click X Y (0..1), js CODE.
import { mkdirSync, readdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { chromium } from 'playwright-core';
const [name, plan, w = '960', h = '540', query = ''] = process.argv.slice(2);
const base = join(process.env.LOCALAPPDATA, 'ms-playwright'), rev = readdirSync(base).filter((n) => /^chromium-\d+$/.test(n)).sort().pop();
const bro = await chromium.launch({ executablePath: join(base, rev, 'chrome-win64', 'chrome.exe'), headless: true, args: ['--headless=new', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--enable-gpu', '--mute-audio', '--autoplay-policy=no-user-gesture-required'] });
const page = await bro.newPage({ viewport: { width: +w, height: +h } }); page.setDefaultTimeout(90000);
page.on('console', (m) => { if (['error', 'warning'].includes(m.type())) console.log('PAGE', m.type(), m.text().slice(0, 1500)); }); page.on('pageerror', (e) => console.log('ERROR', String(e.stack || e).slice(0, 1500)));
await page.goto(`${process.env.URL_ ?? 'http://localhost:5190/'}?still&menu&${query}`);
await page.waitForFunction(() => /Click|could not/.test(document.querySelector('#load .said')?.textContent ?? ''), null, { timeout: 60000 });
if (!/shot load/.test(plan)) { await page.mouse.click(5, 5); await page.evaluate(() => document.querySelector('#load')?.remove()); }
await page.evaluate(() => { window.T = 1000; window.run = async (s) => { const n = Math.round(s * 60); for (let i = 0; i < n; i++) { window.T += 1000 / 60; fh.app.frame(window.T); if (i % 30 === 29) await new Promise((f) => setTimeout(f)); } }; });
const pics = [];
for (const step of plan.split(/;\s*(?=(?:run|shot|key|click|js)\b)/).map((s) => s.trim()).filter(Boolean)) {
  const [what, ...rest] = step.split(' '), a = rest.join(' ');
  if (what === 'run') await page.evaluate((s) => window.run(s), +a); else if (what === 'key') await page.keyboard.press(a); else if (what === 'click') await page.mouse.click(+rest[0] * +w, +rest[1] * +h); else if (what === 'js') { const r = await page.evaluate(`(async()=>{${a}})()`).catch((e) => `FAILED ${e}`); if (r !== undefined) console.log(typeof r === 'string' ? r : JSON.stringify(r)); }
  else if (what === 'shot') { await page.waitForTimeout(320); await page.evaluate(() => { fh.app.frame(window.T); }); pics.push([a, (await page.screenshot({ type: 'jpeg', quality: 92 })).toString('base64')]); }
}
if (pics.length) {
  const out = await page.evaluate(async (pics) => { const im = await Promise.all(pics.map(async ([l, b]) => { const i = new Image(); i.src = 'data:image/jpeg;base64,' + b; await i.decode(); return [l, i]; })); const n = im.length, cols = n === 1 ? 1 : n <= 6 ? 2 : 3, W = im[0][1].width, H = im[0][1].height, c = document.createElement('canvas'); c.width = cols * W; c.height = Math.ceil(n / cols) * H; const g = c.getContext('2d'); im.forEach(([l, i], k) => { const x = (k % cols) * W, y = Math.floor(k / cols) * H; g.drawImage(i, x, y); g.font = '600 15px sans-serif'; g.fillStyle = '#c2185b'; g.fillText(l, x + 6, y + 16); }); return c.toDataURL('image/jpeg', 0.92); }, pics);
  mkdirSync('shots/film', { recursive: true }); writeFileSync(`shots/film/${name}.jpg`, Buffer.from(out.split(',')[1], 'base64')); console.log(`shots/film/${name}.jpg`);
}
await bro.close();
