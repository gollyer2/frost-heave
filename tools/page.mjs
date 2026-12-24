// Takes the pictures for the game's page out of the running game (npm run dev):  node tools/page.mjs [cover 1 2 3 4 5]   ->  page/
// To choose a moment:  SCAN=9 EVERY=0.1 SEED=7 node tools/page.mjs 1   ->  nine moments on one sheet, shots/film/page_1.jpg (SKIP=2: from two seconds later on)
import { spawn } from 'node:child_process';
import { mkdirSync, readdirSync, statSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { chromium } from 'playwright-core';

const WON = (...who) => Object.fromEntries(who.map((w) => [w, { score: [15, 9], rally: 14, level: 1 }]));
const SAVE = (o = {}) => ({ learned: ['first-2', 'bruno-2', 'sanna-2', 'pim-2', 'magnus-2', 'oda-2'], won: {}, lost: {}, power: null, heaviest: 0, row: 0, hers: null, set: { sound: 0.8, music: 0.6, sense: 1, quality: 'high', pace: 1, shake: 1, level: 1 }, ...o });
// A match that plays by itself: two computer players, the page as you see it.
const DUEL = async ({ who, seed, wit = 0.4, hand }) => {
  const { Rival } = await import('/src/ai/rival.ts'), { STYLES } = await import('/src/ai/styles.ts'), { TOUR } = await import('/src/game/tour.ts'), app = fh.app; app.toCup(TOUR.find((s) => s.who === who)); await run(2); app.begin(); await run(0.6); if (app.where === 'lesson') app.skip(); await run(0.4); if (app.where !== 'match') app.go(); await run(1.5);
  const p = fh.play; p.players[1].brain = new Rival(1, STYLES[who], seed + 50); p.players[0].brain = new Rival(0, { ...STYLES.oda, wit, ...(hand ? { hand, see: 0.34 } : {}), powers: undefined }, seed);
  // The lane and the marker, as they are on the snow when a person plays: they show where this side really aims.
  const b0 = p.players[0].brain, think = b0.input.bind(b0), hand0 = { aim: 0, look() {}, pressed: false }; b0.input = (m) => { const i = think(m); hand0.aim = i.ax; return i; }; p.controls = hand0; window.seen = []; const was = p.onEvent; p.onEvent = (e, m) => { window.seen.push({ ...e, at: m.t }); was(e, m); };
};
// Nothing is being announced, and there is one ball.
const CLEAN = '(m) => m.balls.length === 1 && !fh.app.shout.classList.contains("in") && !fh.app.under.classList.contains("in") && m.phase === "rally"';
// The bank with the name in it, and a ball in front that has been caught nine times.
const COVER = async (after) => {
  document.querySelector('#ui').style.visibility = 'hidden'; await run(after); const { BallView } = await import('/src/draw/ball.ts'), { dyeOf } = await import('/src/draw/dyes.ts'), THREE = fh.stage.cam.constructor, w = fh.world, cam = fh.stage.cam;
  const b = new BallView(w.sun), dyes = [dyeOf('you'), dyeOf('oda')]; w.scene.add(b.group); b.group.visible = true; b.fresh(); b.set(9, [0, 1, 0, 1, 0, 1, 0, 1, 0], dyes); for (let i = 0; i < 90; i++) b.update(1.05, 0.53, 6.4, 1 / 60); b.mesh.quaternion.set(0.35, 0.5, 0.2, 0.76).normalize(); b.update(1.05, 0.53, 6.4, 0);
  fh.camera.mode = 'free'; cam.position.set(-0.05, 1.84, 1.9); cam.fov = 38; cam.updateProjectionMatrix(); cam.lookAt(-0.05, 1.23, 10); cam.updateMatrixWorld(); // High enough for the ball to lie under the letters.
};
// The match goes to nine points, and its last ball is shown again. Stops so many seconds after the start of the replay, or after the moment it strikes.
const AGAIN = async ({ hit, after, bare }) => {
  fh.play.match.target = 9; for (let i = 0; i < 9000 && !fh.app.film; i++) { await run(1 / 60); if (fh.app.ui.open) return 'NO REPLAY ' + fh.play.match.score.join(' : '); }
  const g = fh.app.film.g; if (hit) for (let i = 0; i < 900 && g.n < g.reel.struck - 6; i++) await run(1 / 60); if (bare) fh.app.hint.style.visibility = 'hidden'; if (after) await run(after);
  return `${fh.play.match.score.join(' : ')}, ${JSON.stringify(seen.filter((e) => e.t === 'point').pop())}, thrown at ${g.reel.thrown}, struck at ${g.reel.struck}, now at ${g.n}, ends at ${g.end}`;
};
const SHOTS = {
  cover: { size: [1260, 1000], save: SAVE(), play: COVER, arg: 2.45 },
  // The same as a small moving picture: the letters hit the bank, then you do. node tools/page.mjs gif (needs ffmpeg)
  gif: { only: true, size: [1260, 1000], save: SAVE(), play: COVER, arg: 0.35, film: { every: 0.06, n: 66, wide: 630, hold: 1.6 } },
  // A heavy ball comes at you, as you see it when you play.
  1: { save: SAVE({ heaviest: 7 }), duel: { who: 'bruno', seed: 11 }, arg: +(process.env.AT ?? 0.24), async play(after) { const r = await until((m) => m.score[0] + m.score[1] >= 7 && Math.min(...m.score) > 1 && m.balls.some((b) => b.state === 'fly' && b.by === 1 && b.value >= 6 && b.z > -1.5 && b.z < 0.4)); await run(after); return r; } },
  // The rival is thrown back, as the replay shows it.
  2: { save: SAVE({ won: WON('bruno', 'sanna'), power: 'time' }), duel: { who: 'pim', seed: 30, wit: 0.6 }, play: AGAIN, arg: { hit: true, after: 0.78, bare: true } },
  // The final: your own ball in the swing, the northern lights over it.
  3: { save: SAVE({ won: WON('bruno', 'sanna', 'pim', 'magnus'), power: 'crystal' }), duel: { who: 'oda', seed: 22 }, arg: +(process.env.AT ?? 0.45), async play(after) {
    const r = await until((m) => { const b = m.held(0); return clean(m) && b && b.state === 'held' && b.value >= 6 && Math.min(...m.score) > 1; }); fh.camera.mode = 'free';
    const a = fh.play.match.a[0], cam = fh.stage.cam; fh.camera.mode = 'free'; cam.position.set(a.x + 1.5, 0.75, a.z + 3.6); cam.fov = 56; cam.updateProjectionMatrix(); cam.lookAt(a.x * 0.6 - 0.2, 2.5, -8); cam.updateMatrixWorld(); await run(after); return r;
  } },
  // Not for the page: the last ball of a match once more, from the moment the snow has blown over the picture. HIT=1: from just before it strikes.
  again: { only: true, save: SAVE({ won: WON('bruno') }), duel: { who: process.env.WHO ?? 'sanna', seed: 21, wit: +(process.env.WIT ?? 0.4), hand: +(process.env.HAND ?? 0) }, play: AGAIN, arg: { hit: !!process.env.HIT, after: 0 } },
  // Every winter since you could walk.
  4: { save: SAVE({ learned: [] }), async play() { fh.app.first(); await run(8.6); } },
  // The ferryman swings a ball of clear ice.
  5: { save: SAVE({ won: WON('bruno', 'sanna', 'pim'), power: 'echo' }), duel: { who: 'magnus', seed: 21, hand: 0.11 }, play: AGAIN, arg: { hit: false, after: +(process.env.AT ?? 0.44), bare: true } },
};
const want = process.argv.slice(2).length ? process.argv.slice(2) : Object.keys(SHOTS).filter((n) => !SHOTS[n].only);
const base = join(process.env.LOCALAPPDATA, 'ms-playwright'), rev = readdirSync(base).filter((n) => /^chromium-\d+$/.test(n)).sort().pop(); mkdirSync('page', { recursive: true });
const bro = await chromium.launch({ executablePath: join(base, rev, 'chrome-win64', 'chrome.exe'), headless: true, args: ['--headless=new', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--enable-gpu', '--mute-audio', '--disable-background-timer-throttling', '--disable-renderer-backgrounding'] });
for (const name of want) {
  const s = SHOTS[name], [w, h] = s.size ?? [1920, 1080], page = await bro.newPage({ viewport: { width: w, height: h } }); page.setDefaultTimeout(120000); page.on('pageerror', (e) => console.log('ERROR', String(e.stack ?? e).slice(0, 700)));
  await page.addInitScript((save) => localStorage.setItem('frost-heave-3', JSON.stringify(save)), s.save); await page.goto('http://localhost:5190/?still&menu&quality=high');
  await page.waitForFunction(() => /Click|could not/.test(document.querySelector('#load .said')?.textContent ?? ''), null, { timeout: 60000 }); await page.mouse.click(5, 5);
  await page.evaluate(() => { document.querySelector('#load')?.remove(); window.T = 1000; window.run = async (s) => { const n = Math.max(1, Math.round(s * 60)); for (let i = 0; i < n; i++) { window.T += 1000 / 60; fh.app.frame(window.T); if (i % 30 === 29) await new Promise((f) => setTimeout(f)); } };
    // Plays on until that is so, at most two minutes.
    window.until = async (is) => { for (let i = 0; i < 7200; i++) { await run(1 / 60); if (fh.app.where === 'after' && fh.play.match.t > 9 && !fh.app.shout.classList.contains('in')) return 'OVER'; if (is(fh.play.match)) return `after ${(i / 60).toFixed(1)} s, ${fh.play.match.score.join(' : ')}, ball ${Math.max(0, ...fh.play.match.balls.map((b) => b.value))}`; } return 'NEVER'; }; });
  await page.evaluate((c) => { window.clean = eval(c); }, CLEAN); if (s.duel) await page.evaluate(DUEL, { ...s.duel, seed: +(process.env.SEED ?? s.duel.seed) }); const said = await page.evaluate(s.play, s.arg); if (said) console.log(name, said);
  if (s.film) {
    const { every, n, wide, hold } = s.film, path = `page/${name === 'gif' ? 'cover' : name}.gif`, ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(1 / every), '-i', '-', '-vf', `scale=${wide}:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=${process.env.COLOURS ?? 128}:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle`, path], { stdio: ['pipe', 'inherit', 'inherit'] });
    const shots = []; for (let i = 0; i < n; i++) { await page.evaluate((e) => run(e), every); shots.push(await page.screenshot({ type: 'png' })); }
    // It begins with the finished picture: a list of games may show only the first one until the mouse is over it.
    const end = shots.pop(); for (const p of [...Array(Math.round(hold / every)).fill(end), ...shots]) if (!ff.stdin.write(p)) await new Promise((f) => ff.stdin.once('drain', f));
    ff.stdin.end(); await new Promise((f) => ff.on('close', f)); console.log(path, `${(statSync(path).size / 1e6).toFixed(1)} MB`); await page.close(); continue;
  }
  if (process.env.SCAN) {
    if (process.env.SKIP) await page.evaluate((s) => run(s), +process.env.SKIP); const pics = []; for (let i = 0; i < +process.env.SCAN; i++) { if (i) await page.evaluate((e) => run(e), +(process.env.EVERY ?? 0.1)); await page.waitForTimeout(120); await page.evaluate(() => fh.app.frame(window.T)); pics.push((await page.screenshot({ type: 'jpeg', quality: 88 })).toString('base64')); }
    const sheet = await page.evaluate(async (pics) => { const im = await Promise.all(pics.map(async (b) => { const i = new Image(); i.src = 'data:image/jpeg;base64,' + b; await i.decode(); return i; })), W = 860, H = Math.round((W * im[0].height) / im[0].width), c = document.createElement('canvas'); c.width = W * 3; c.height = H * Math.ceil(im.length / 3); const g = c.getContext('2d'); im.forEach((i, k) => { g.drawImage(i, (k % 3) * W, Math.floor(k / 3) * H, W, H); g.font = '600 22px sans-serif'; g.fillStyle = '#c2185b'; g.fillText(String(k), (k % 3) * W + 8, Math.floor(k / 3) * H + 24); }); return c.toDataURL('image/jpeg', 0.9); }, pics);
    mkdirSync('shots/film', { recursive: true }); writeFileSync(`shots/film/page_${name}${process.env.TAG ?? ''}.jpg`, Buffer.from(sheet.split(',')[1], 'base64')); console.log(`shots/film/page_${name}${process.env.TAG ?? ''}.jpg`); await page.close(); continue;
  }
  await page.waitForTimeout(400); await page.evaluate(() => { fh.stage.render(window.T / 1000, 0); }); const path = `page/${name}.${name === 'cover' ? 'png' : 'jpg'}`; await page.screenshot(name === 'cover' ? { path } : { path, type: 'jpeg', quality: 92 }); console.log(path); await page.close();
}
await bro.close();
