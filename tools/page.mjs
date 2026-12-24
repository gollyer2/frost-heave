// Takes the pictures for the game's page out of the running game (npm run dev):  node tools/page.mjs [cover 1 2 3 4 5]   ->  page/
import { mkdirSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { chromium } from 'playwright-core';

const WON = (...who) => Object.fromEntries(who.map((w) => [w, { score: [15, 9], rally: 14 }]));
const SAVE = (o = {}) => ({ learned: ['first', 'bruno', 'sanna', 'pim', 'magnus', 'oda'], won: {}, lost: {}, power: null, heaviest: 0, row: 0, hers: null, set: { sound: 0.8, music: 0.6, sense: 1, quality: 'high', pace: 1, shake: 1 }, ...o });
// A match that plays by itself: two computer players, the page as you see it.
const DUEL = async ({ who, seed, wit = 0.4 }) => {
  const { Rival } = await import('/src/ai/rival.ts'), { STYLES } = await import('/src/ai/styles.ts'), { TOUR } = await import('/src/game/tour.ts'), app = fh.app; app.toCup(TOUR.find((s) => s.who === who)); await run(2); app.begin(); await run(0.6); if (app.where === 'lesson') app.skip(); await run(0.4); if (app.where !== 'match') app.go(); await run(1.5);
  const p = fh.play; p.players[1].brain = new Rival(1, STYLES[who], seed + 50); p.players[0].brain = new Rival(0, { ...STYLES.oda, wit, powers: undefined }, seed); p.controls = null; window.seen = []; const was = p.onEvent; p.onEvent = (e, m) => { window.seen.push({ ...e, at: m.t }); was(e, m); };
};
const SHOTS = {
  cover: { size: [1260, 1000], save: SAVE(), async play() {
    document.querySelector('#ui').style.visibility = 'hidden'; await run(2.45); const { BallView } = await import('/src/draw/ball.ts'), { dyeOf } = await import('/src/draw/dyes.ts'), THREE = fh.stage.cam.constructor, w = fh.world, cam = fh.stage.cam;
    const b = new BallView(w.sun), dyes = [dyeOf('you'), dyeOf('oda')]; w.scene.add(b.group); b.group.visible = true; b.fresh(); b.set(9, [0, 1, 0, 1, 0, 1, 0, 1, 0], dyes); for (let i = 0; i < 90; i++) b.update(1.05, 0.53, 6.4, 1 / 60); b.mesh.quaternion.set(0.35, 0.5, 0.2, 0.76).normalize(); b.update(1.05, 0.53, 6.4, 0);
    fh.camera.mode = 'free'; cam.position.set(-0.05, 1.35, 1.9); cam.fov = 38; cam.updateProjectionMatrix(); cam.lookAt(-0.05, 1.28, 10); cam.updateMatrixWorld();
  } },
};
const want = process.argv.slice(2).length ? process.argv.slice(2) : Object.keys(SHOTS);
const base = join(process.env.LOCALAPPDATA, 'ms-playwright'), rev = readdirSync(base).filter((n) => /^chromium-\d+$/.test(n)).sort().pop(); mkdirSync('page', { recursive: true });
const bro = await chromium.launch({ executablePath: join(base, rev, 'chrome-win64', 'chrome.exe'), headless: true, args: ['--headless=new', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--enable-gpu', '--mute-audio', '--disable-background-timer-throttling', '--disable-renderer-backgrounding'] });
for (const name of want) {
  const s = SHOTS[name], [w, h] = s.size ?? [1920, 1080], page = await bro.newPage({ viewport: { width: w, height: h } }); page.setDefaultTimeout(120000); page.on('pageerror', (e) => console.log('ERROR', String(e.stack ?? e).slice(0, 700)));
  await page.addInitScript((save) => localStorage.setItem('frost-heave-1', JSON.stringify(save)), s.save); await page.goto('http://localhost:5190/?still&menu&quality=high');
  await page.waitForFunction(() => /Click|could not/.test(document.querySelector('#load .said')?.textContent ?? ''), null, { timeout: 60000 }); await page.mouse.click(5, 5);
  await page.evaluate(() => { document.querySelector('#load')?.remove(); window.T = 1000; window.run = async (s) => { const n = Math.max(1, Math.round(s * 60)); for (let i = 0; i < n; i++) { window.T += 1000 / 60; fh.app.frame(window.T); if (i % 30 === 29) await new Promise((f) => setTimeout(f)); } }; });
  if (s.duel) await page.evaluate(DUEL, s.duel); const said = await page.evaluate(s.play, s.arg); if (said) console.log(name, said);
  await page.waitForTimeout(400); await page.evaluate(() => { fh.stage.render(window.T / 1000, 0); }); const path = `page/${name}.${name === 'cover' ? 'png' : 'jpg'}`; await page.screenshot(name === 'cover' ? { path } : { path, type: 'jpeg', quality: 92 }); console.log(path); await page.close();
}
await bro.close();
