// Plays the whole game, from the first click to the ending and one rally after it, only with events a person could cause.
// Runs inside the page of the dev server; tools/whole.mjs starts it. It loses the first two matches on purpose.
const { Rival } = await import('/src/ai/rival.ts'), { STYLES } = await import('/src/ai/styles.ts'), { Coach } = await import('/src/ai/coach.ts'), { noInput } = await import('/src/sim/athlete.ts');
const cv = document.querySelector('canvas'), held = {}, t0 = performance.now(); window.report = []; window.snap = null; window.done = false;
const say = (s) => report.push(`${((performance.now() - t0) / 1000).toFixed(0).padStart(4)} s  ${s}`), ev = (code, on) => dispatchEvent(new KeyboardEvent(on ? 'keydown' : 'keyup', { code, key: code, bubbles: true }));
const key = (code, on) => { if (!!held[code] !== on) ev(code, (held[code] = on)); }, tap = (code) => { ev(code, true); ev(code, false); };
let down = false; const button = (on) => { if (on !== down) { down = on; (on ? cv : window).dispatchEvent(new MouseEvent(on ? 'mousedown' : 'mouseup', { button: 0, bubbles: true })); } };
const cam = () => fh.stage.cam, metres = 2 * 16.4 * Math.tan((23 * Math.PI) / 180);
const aim = (x) => { const c = fh.controls, b = cam().position.clone().set(x, 0, -5.5).project(cam()), o = c.locked ? { movementX: ((x - c.aim) * innerHeight) / metres / c.sense, movementY: 0 } : { clientX: ((b.x + 1) / 2) * innerWidth, clientY: ((1 - b.y) / 2) * innerHeight }; dispatchEvent(new MouseEvent('mousemove', { ...o, bubbles: true })); };
const act = (i) => { key('KeyA', i.mx < -0.4); key('KeyD', i.mx > 0.4); key('KeyW', i.mz < -0.4); key('KeyS', i.mz > 0.4); key('KeyQ', i.lean < 0); key('KeyE', i.lean > 0); if (i.slide) tap('ShiftLeft'); if (i.jump) tap('Space'); if (i.pick) tap(`Digit${i.pick}`); if (i.special) cv.dispatchEvent(new MouseEvent('mousedown', { button: 2, bubbles: true })); if (Math.abs(fh.controls.aim - Math.max(-4.3, Math.min(4.3, i.ax))) > 0.05) aim(i.ax); button(!!i.down); };

/** Does in every exercise what it asks for. */
function pupil() {
  const c = new Coach(0, 5), kinds = ['curve', 'skim', 'smash']; let thrown = 0; const free = c.input.bind(c);
  return { input(m) {
    const L = fh.app.lesson, k = L?.task; for (const e of m.events) if (e.t === 'throw' && e.side === 0) thrown++;
    c.drill = { gives: { kind: k?.kinds ? kinds[thrown % 3] : 'drive', value: 1, turn: k?.pics[0] === 'hold' && k.times === 2 ? 2 : 1, beside: k?.serve === 0 ? (m.a[1].x > 0 ? -3.2 : 3.2) : 0 }, takes: !(k?.drill.gives?.value === 8) };
    if (k?.spots) { const s = k.spots[L.n] ?? [0, 5], a = m.a[0], i = noInput(0), d = Math.hypot(s[0] - a.x, s[1] - a.z); if (d > 0.1) { i.mx = (s[0] - a.x) / d; i.mz = (s[1] - a.z) / d; } return i; }
    if (m.phase === 'serve' && m.server === 0) { const i = noInput(0), a = m.a[0]; if (a.hands === 'free' && m.phaseT > 0.5) i.press = i.down = true; else if (a.hands === 'pack') i.down = a.handsT < 1.1; i.ax = m.a[1].x > 0 ? -3.4 : 3.4; i.az = -7; return i; }
    if (k?.drill.gives?.value === 8 && m.balls.some((b) => b.state === 'fly' && b.by === 1)) { const i = noInput(0); i.mx = 1; return i; }
    // Waits until it is too far to run, and slides.
    const far = k?.drill.gives?.away && m.balls.find((b) => b.state === 'fly' && b.by === 1); if (far) { const i = noInput(0), a = m.a[0], eta = (a.z - 0.6 - far.z) / Math.max(1, far.vz), dx = far.x + far.vx * eta - a.x; i.down = true; if (eta < 0.42) { i.mx = Math.sign(dx); i.slide = Math.abs(dx) > 1.2; } return i; }
    if (k?.charged) c.drill.gives = { kind: 'drive', value: 1, turn: 1, beside: k.charged === 'crystal' ? (m.a[1].x > 0 ? -3.4 : 3.4) : 0 };
    // Up to the front circle, and holds the mitts open there.
    const hang = /front circle/.test(k?.text ?? '') && m.balls.find((b) => b.by === 1 && b.power === 'time' && b.rush === 1); if (hang) { const i = noInput(0), a = m.a[0], dx = hang.x - a.x, dz = 1.2 - a.z, d = Math.hypot(dx, dz); if (d > 0.15) { i.mx = dx / d; i.mz = dz / d; } i.down = true; return i; }
    // Points somewhere else while a ball of theirs waits.
    const i = free(m); if (k?.charged) i.special = m.held(0)?.state === 'held' && !m.held(0).power; if (m.balls.some((b) => b.by === 0 && b.wait > 0)) i.ax = m.a[1].x > 0 ? -3.5 : 3.5; return i;
  } };
}
/** One last ball, as big as it gets. */
const last = () => ({ input(m) { const i = noInput(0), a = m.a[0]; i.ax = m.a[1].x; i.az = -6.6; if (m.phase === 'serve' && m.server === 0) i.down = a.hands === 'free' ? m.phaseT > 0.4 : a.hands === 'pack' && a.handsT < 4.3; return i; } });
let losses = window.from ? 2 : 0, rally = 0;
const mind = () => {
  const w = fh.app.where, s = Math.floor(Math.random() * 1e6); if (w === 'lesson') return pupil(); if (w === 'home') return last(); if (w === 'rally') { const r = new Rival(0, { ...STYLES.oda, see: 0.1, hand: 0.01, fumble: 0 }, s); return { input: (m) => { for (const e of m.events) if (e.t === 'catch') rally++; return rally > 8 ? noInput(0) : r.input(m); } }; }
  return new Rival(0, losses < 2 ? { ...STYLES.bruno, see: 0.5, hand: 0.25 } : { ...STYLES.oda, see: 0.1, hand: 0.008, fumble: 0, craft: 1, looks: 6 }, s);
};
let play = null, was = '', brain = null, menuAt = 0, lastT = 0, seenMenu = '';
const watch = (t) => {
  if (lastT && t - lastT > 45) say(`      a picture took ${Math.round(t - lastT)} ms (${was})`); lastT = t;
  const a = fh.app, now = `${a.where}${a.where === 'lesson' ? ` ${(a.lesson?.at ?? -1) + 1}` : ''}${['title', 'winters', 'rally', 'home'].includes(a.where) ? '' : ' ' + a.stop.name}`;
  if (fh.play !== play || now.split(' ')[0] !== was.split(' ')[0]) { play = fh.play; button(false); for (const k in held) key(k, false); brain = play ? mind() : null; if (play && !play.hooked) { play.hooked = true; const m = play.match, step = m.step.bind(m); m.step = (x, y) => { step(x, y); if (brain && fh.controls.live && !fh.play.still) act(brain.input(m)); for (const e of m.events) if (e.t === 'power') say(`      ${e.side ? 'rival' : 'you'}: ${e.power}`); else if (e.t === 'over') { say(`over ${m.score.join(' : ')}`); if (e.side === 1) losses++; } else if (e.t === 'point' && a.where === 'rally' && rally > 8) setTimeout(() => { say(`rally of ${rally}, best ${a.save.row}`); done = true; }, 1500); }; } }
  if (now !== was) { was = now; say(`${now}${a.where === 'match' ? ` on level ${a.save.set.level}, with ${play.match.powers[0].join(' ')} against ${play.match.powers[1].join(' ')}` : ''}`); if (a.where === 'cup' && until && a.stop.who === until) { say(`won ${JSON.stringify(a.save.won)}, level ${a.save.set.level}`); setTimeout(() => { done = true; }, 2600); } setTimeout(() => (snap = (a.where === 'after' ? 'film_' + a.stop.name : now).replace(/ /g, '_')), a.where === 'after' ? 4300 : 1600); }
  if (fh.play?.still) { button(false); button(true); }
  // Menus: the entry the game proposes, half a second after it has appeared; something kinder after a defeat, one level up after a clear win.
  const all = [...document.querySelectorAll('.screen:not(.out) nav button:not([disabled])')], text = all.map((b) => b.innerText.replace(/\s+/g, ' ').trim()).join(' | ');
  if (text !== seenMenu) { seenMenu = text; menuAt = t; if (text && a.where === 'after') setTimeout(() => (snap = `after_${a.stop.name}`), 1300); } else if (text && !fh.controls.live && t - menuAt > 1900) { menuAt = t + 3000; const i = all.findIndex((b) => /, on Easy|slower|but on/.test(b.innerText)); say(`menu: ${text}${i > 0 ? `  -> ${all[i].innerText.trim()}` : ''}`); if (i > 0) for (let k = 0; k < i; k++) tap('ArrowDown'); tap('Enter'); }
  if (!done) requestAnimationFrame(watch);
};
addEventListener('error', (e) => say(`ERROR ${e.message}`)); addEventListener('unhandledrejection', (e) => say(`ERROR ${e.reason}`));
requestAnimationFrame(watch);
