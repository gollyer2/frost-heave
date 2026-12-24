// Plays the whole game by itself in real time (about twenty minutes) and photographs every place it comes to.
//   node tools/whole.mjs [WIDTHxHEIGHT] [bruno | sanna | pim | magnus | final] [UNTIL]     The dev server has to run. Pictures: shots/whole/
// With a name it begins where everybody before that rival is beaten. `final` is Oda: the final, the ending and one rally.
// UNTIL: stops at the page of the cup that proposes this rival, so the parts can run side by side.
import { mkdirSync, readFileSync, readdirSync, rmSync } from 'node:fs';
import { join } from 'node:path';
import { chromium } from 'playwright-core';
const [size = '1280x720', from = '', until = ''] = process.argv.slice(2), out = `shots/whole${from && '_' + from}`, [width, height] = size.split('x').map(Number), base = join(process.env.LOCALAPPDATA, 'ms-playwright'), rev = readdirSync(base).filter((n) => /^chromium-\d+$/.test(n)).sort().pop();
const bro = await chromium.launch({ executablePath: join(base, rev, 'chrome-win64', 'chrome.exe'), headless: true, args: ['--headless=new', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--enable-gpu', '--mute-audio'] }), page = await bro.newPage({ viewport: { width, height } });
page.on('console', (m) => { if (['error', 'warning'].includes(m.type())) console.log('PAGE', m.type(), m.text().slice(0, 600)); }); page.on('pageerror', (e) => console.log('ERROR', String(e.stack || e).slice(0, 900)));
rmSync(out, { recursive: true, force: true }); mkdirSync(out, { recursive: true });
await page.goto('http://localhost:5190/');
const cup = ['bruno', 'sanna', 'pim', 'magnus'], beaten = from === 'final' ? cup : cup.slice(0, Math.max(0, cup.indexOf(from)));
if (from) { await page.evaluate((b) => localStorage.setItem('frost-heave-4', JSON.stringify({ learned: ['first-2', ...b.map((k) => `${k}-2`)], won: Object.fromEntries(b.map((k) => [k, { score: [15, 11], rally: 9, level: 1 }])) })), beaten); await page.reload(); }
await page.evaluate(([f, u]) => { window.from = f; window.until = u; }, [from, until]); await page.waitForFunction(() => document.querySelector('.said')?.textContent === 'Click to begin', null, { timeout: 60000 }); await page.mouse.click(width / 2, height / 2);
await page.evaluate(`(async()=>{${readFileSync('tools/whole.js', 'utf8')}})()`);
let n = 0, shot = 0; const end = Date.now() + 26 * 60000;
while (Date.now() < end) {
  const { lines, snap, done } = await page.evaluate((n) => { const s = window.snap; window.snap = null; return { lines: window.report.slice(n), snap: s, done: window.done }; }, n); n += lines.length; for (const l of lines) console.log(l);
  if (snap) await page.screenshot({ path: `${out}/${String(++shot).padStart(2, '0')}_${snap}.jpg`, type: 'jpeg', quality: 85 }); if (done) break; await page.waitForTimeout(250);
}
console.log(await page.evaluate(() => JSON.stringify({ save: JSON.parse(localStorage.getItem('frost-heave-4')), done: window.done }))); await bro.close();
