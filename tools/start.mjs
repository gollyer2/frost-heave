// How long the game takes from opening the page to "Click to begin", and what blocks it meanwhile.
//   node tools/start.mjs [address] [chromium|firefox]
import { readdirSync } from 'node:fs';
import { join } from 'node:path';
import { chromium, firefox } from 'playwright-core';
const [url = 'http://localhost:5190/', kind = 'chromium'] = process.argv.slice(2), base = join(process.env.LOCALAPPDATA, 'ms-playwright'), dirs = readdirSync(base);
const pick = (re) => dirs.filter((n) => re.test(n)).sort((a, b) => +a.split('-')[1] - +b.split('-')[1]).pop();
const bro = kind === 'firefox' ? await firefox.launch({ executablePath: join(base, pick(/^firefox-\d+$/), 'firefox', 'firefox.exe'), headless: true, firefoxUserPrefs: { 'webgl.force-enabled': true, 'webgl.disable-fail-if-major-performance-caveat': true } }) : await chromium.launch({ executablePath: join(base, pick(/^chromium-\d+$/), 'chrome-win64', 'chrome.exe'), headless: true, args: ['--headless=new', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--enable-gpu', '--mute-audio'] });
const page = await bro.newPage({ viewport: { width: 1280, height: 720 } }), bad = [];
page.on('console', (m) => { if (['error', 'warning'].includes(m.type())) bad.push(m.text().slice(0, 300)); }); page.on('pageerror', (e) => bad.push(String(e.stack || e).slice(0, 600)));
await page.addInitScript(() => { window.long = []; let last = performance.now(); const tick = () => { const n = performance.now(); if (n - last > 120) window.long.push([Math.round(last), Math.round(n - last)]); last = n; setTimeout(tick, 4); }; tick(); });
const t0 = Date.now(); await page.goto(url); await page.waitForFunction(() => document.querySelector('.said')?.textContent === 'Click to begin', null, { timeout: 90000 }); const t1 = Date.now();
const long = await page.evaluate(() => window.long), gpu = await page.evaluate(() => { const g = document.createElement('canvas').getContext('webgl2'), e = g?.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'no webgl2'; });
await page.evaluate(() => { window.long.length = 0; }); await page.mouse.click(300, 300); await page.waitForTimeout(6000); const later = await page.evaluate(() => window.long);
console.log(`${kind} ${gpu}\nready after ${((t1 - t0) / 1000).toFixed(1)} s; blocked (at, ms): ${JSON.stringify(long)}\nfirst 6 s on the title, blocked: ${JSON.stringify(later)}`); for (const b of bad.slice(0, 6)) console.log('!', b);
await bro.close();
