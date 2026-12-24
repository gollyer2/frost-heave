// Plays with real mouse and key events, as a person would, against a rival, in real time.
//   node tools/hands.mjs [seconds] [rival] [WIDTHxHEIGHT]
// It goes the way a player goes, from the title on, and names every picture that took too long and what had just happened.
import { readdirSync } from 'node:fs';
import { join } from 'node:path';
import { chromium } from 'playwright-core';
const [sec = '40', rival = 'bruno', size = '1280x720'] = process.argv.slice(2), [w, h] = size.split('x').map(Number);
const base = join(process.env.LOCALAPPDATA, 'ms-playwright'), rev = readdirSync(base).filter((n) => /^chromium-\d+$/.test(n)).sort().pop();
const bro = await chromium.launch({ executablePath: join(base, rev, 'chrome-win64', 'chrome.exe'), headless: true, args: ['--headless=new', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--enable-gpu', '--mute-audio', '--autoplay-policy=no-user-gesture-required'] });
const page = await bro.newPage({ viewport: { width: w, height: h } });
page.on('console', (m) => { if (['error', 'warning'].includes(m.type())) console.log('PAGE', m.type(), m.text().slice(0, 600)); });
page.on('pageerror', (e) => console.log('ERROR', String(e.stack || e).slice(0, 900)));
await page.goto('http://localhost:5190/'); await page.evaluate(() => localStorage.setItem('frost-heave-4', JSON.stringify({ learned: ['first-2', 'bruno-2', 'sanna-2', 'pim-2', 'magnus-2', 'oda-2'], won: Object.fromEntries(['bruno', 'sanna', 'pim', 'magnus'].map((k) => [k, { score: [15, 11], rally: 9, level: 1 }])) }))); await page.reload();
await page.waitForFunction(() => document.querySelector('.said')?.textContent === 'Click to begin', null, { timeout: 60000 }); await page.mouse.click(w / 2, h / 2); await page.waitForTimeout(900);
await page.evaluate(() => { window.slow = []; window.what = 'title'; let last = 0; const f = (t) => { if (last && t - last > 21) slow.push(`${Math.round(t - last)} ms: ${window.what}, ${fh.app.where}`); last = t; requestAnimationFrame(f); }; requestAnimationFrame(f); });
await page.evaluate(async (who) => { const { TOUR } = await import('/src/game/tour.ts'); window.what = 'cup'; fh.app.toCup(TOUR.find((s) => s.who === who)); }, rival); await page.waitForTimeout(1200);
await page.evaluate(() => { window.what = 'begin'; fh.app.begin(); }); await page.waitForFunction(() => fh.app.where === 'match' && fh.controls.live, null, { timeout: 20000 });
await page.evaluate(async () => { const { Rival } = await import('/src/ai/rival.ts'), { STYLES } = await import('/src/ai/styles.ts'); window.brain = new Rival(0, { ...STYLES.oda, wit: 0.4 }, 5); });
console.log(await page.evaluate(async (sec) => {
  const fh = window.fh, cv = document.querySelector('canvas'), log = {}, keys = { KeyA: false, KeyD: false, KeyW: false, KeyS: false, KeyQ: false, KeyE: false }; let down = false, frames = 0, worst = 0, last = 0; const gaps = [], spent = [];
  const old = fh.play.onEvent; fh.play.onEvent = (e, m) => { const k = `${e.t}${'side' in e ? e.side : ''}`; log[k] = (log[k] || 0) + 1; if (e.t === 'catch' && e.side === 0) (log.off ??= []).push(+e.off.toFixed(3)); window.what = k + (e.kind ? ' ' + e.kind : ''); old(e, m); };
  const key = (c, on) => { if (keys[c] === on) return; keys[c] = on; dispatchEvent(new KeyboardEvent(on ? 'keydown' : 'keyup', { code: c, bubbles: true })); };
  const v = fh.stage.cam.position.clone();
  await new Promise((done) => { const t0 = performance.now(); const f = (t) => { if (last) { gaps.push(t - last); worst = Math.max(worst, t - last); } last = t; frames++;
    const m = fh.play.match, i = window.brain.input({ ...m, a: m.a, balls: m.balls, events: m.events, phase: m.phase, server: m.server, t: m.t, held: (s) => m.held(s) });
    key('KeyA', i.mx < -0.4); key('KeyD', i.mx > 0.4); key('KeyW', i.mz < -0.4); key('KeyS', i.mz > 0.4); key('KeyQ', i.lean < 0); key('KeyE', i.lean > 0);
    v.set(i.ax, 0, -5.5).project(fh.stage.cam); dispatchEvent(new MouseEvent('mousemove', { clientX: (v.x + 1) / 2 * innerWidth, clientY: (1 - v.y) / 2 * innerHeight }));
    if (i.slide) dispatchEvent(new KeyboardEvent('keydown', { code: 'ShiftLeft' })), dispatchEvent(new KeyboardEvent('keyup', { code: 'ShiftLeft' }));
    if (i.jump) dispatchEvent(new KeyboardEvent('keydown', { code: 'Space' })), dispatchEvent(new KeyboardEvent('keyup', { code: 'Space' }));
    if (i.down !== down) { down = i.down; (down ? cv : window).dispatchEvent(new MouseEvent(down ? 'mousedown' : 'mouseup', { button: 0, bubbles: true })); }
    if (performance.now() - t0 < sec * 1000) requestAnimationFrame(f); else done(); }; requestAnimationFrame(f); });
  gaps.sort((a, b) => a - b); const m = fh.play.match;
  return JSON.stringify({ score: m.score, phase: m.phase, simSeconds: +m.t.toFixed(1), log, frames, median: +gaps[gaps.length >> 1].toFixed(1), p99: +gaps[Math.floor(gaps.length * .99)].toFixed(1), worst: +worst.toFixed(0), sounds: fh.mixer.on, missing: fh.mixer.missing, lock: fh.controls.locked }) + '\ntoo long: ' + (window.slow.join(' | ') || 'none');
}, +sec));
await page.screenshot({ path: 'shots/film/hands.jpg', type: 'jpeg', quality: 90 });
await bro.close();
