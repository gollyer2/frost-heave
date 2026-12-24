// The rivals as somebody to play against: no trick beats them every time, and nobody is out of reach.
import assert from 'node:assert/strict';
import test from 'node:test';
import { Rival } from '../src/ai/rival.ts';
import { atLevel, LEVELS, STYLES, type Level, type RivalName, type Style } from '../src/ai/styles.ts';
import { forecast } from '../src/sim/forecast.ts';
import { Match } from '../src/sim/match.ts';
import { Barrier, BEST, GOOD, Mixer, odds, SHARP, SLOW, Spin, SpinBarrier, trick } from '../tools/people.ts';

const ALL = Object.entries(STYLES) as [RivalName, Style][];
/** Share of the matches that this person wins when they play like that. */
const wins = (who: RivalName, level: Level, person: Style, Who: typeof Mixer | typeof Barrier, n: number) => odds(who, (seed) => new Who(0, person, seed), n, level).wins, pc = (p: number) => `${Math.round(p * 100)} %`;

for (const [name] of ALL) {
  const st = atLevel(STYLES[name], 1);
  test(`${name}: a serve next to the ice is no free point`, () => {
    let got = 0; const n = 60; for (let k = 0; k < n; k++) { const m = new Match({ first: 0 }), a = new Barrier(0, GOOD, 5 + k), z = new Rival(1, st, 300 + k); let done = 0; while (!done && m.t < 20) { m.step(a.input(m), z.input(m)); for (const e of m.events) { if (e.t === 'catch' && e.side === 1) done = 1; else if (e.t === 'point') done = 2; } } got += +(done === 1); }
    assert.ok(got / n >= 0.7, `got ${got} of ${n}`);
  });
  test(`${name}, Hard: whoever is quick can win, but neither with three turns every time nor always next to the barriers`, () => {
    const mix = wins(name, 2, SHARP, Mixer, 50), spin = wins(name, 2, SHARP, Spin, 50), ice = wins(name, 2, SHARP, SpinBarrier, 50), all = `a bit of everything ${pc(mix)}, three turns ${pc(spin)}, three turns at the ice ${pc(ice)}`;
    assert.ok(mix > 0.15 && mix < 0.8, all); assert.ok(spin < mix + 0.12 && spin < 0.62, all); assert.ok(ice < mix + 0.05 && ice < 0.5, all);
  });
  test(`${name}: every level is harder than the one before, and the last one cannot be won`, () => {
    const n = 40, easy = wins(name, 0, SLOW, Mixer, n), normal = wins(name, 1, GOOD, Mixer, n), sharp = ([1, 2, 3] as Level[]).map((l) => wins(name, l, SHARP, Mixer, n)), top = wins(name, 4, BEST, Mixer, 24), said = `Easy ${pc(easy)} (slow), Normal ${pc(normal)} (good), Normal to Very hard ${sharp.map(pc).join(', ')} (quick), Near impossible ${pc(top)} (perfect)`;
    assert.ok(easy >= 0.4, said); assert.ok(normal >= 0.2 && normal <= 0.75, said); assert.ok(sharp[0] > sharp[1] + 0.08 && sharp[1] > sharp[2] + 0.08, said); assert.ok(sharp[0] >= 0.6 && sharp[2] <= 0.35, said); assert.ok(top <= 0.05, said);
  });
  test(`${name}, Near impossible: no single trick wins either, however well it is done`, () => {
    for (const kind of ['drive', 'curve', 'skim', 'lob', 'smash'] as const) for (const at of ['gap', 'body'] as const) { const o = odds(name, trick(BEST, kind, at, 1), 14, 4); assert.ok(o.wins <= 0.08, `${kind} ${at === 'gap' ? 'where he is not' : 'at him'}: ${pc(o.wins)}, ${o.mine.toFixed(1)} : ${o.theirs.toFixed(1)}`); }
  });
}

test('light balls are not dropped: the first exchanges of a rally are safe', () => {
  for (const [name, st] of ALL) { let got = 0, n = 0; for (let k = 0; k < 40; k++) { const m = new Match({ first: 0 }), a = new Mixer(0, GOOD, 21 + k), z = new Rival(1, st, 500 + k); let v = 0; while (m.phase !== 'over' && m.t < 60) { m.step(a.input(m), z.input(m)); for (const e of m.events) { if (e.t === 'throw' && e.side === 0) v = m.balls[0]?.value ?? 9; else if (v && v <= 2 && (e.t === 'catch' || e.t === 'point')) { n++; got += +(e.t === 'catch' && e.side === 1); v = 0; } else if (e.t === 'catch' || e.t === 'point') v = 0; } } } assert.ok(got / n > 0.9, `${name} got ${got} of ${n}`); }
});

test('somebody clever leaves a gap on purpose, and gets what comes through it', () => {
  // Always to the side where she is not. After a few of those she stands beside the middle, and the gap is no gap.
  let off = 0, n = 0, got = 0; for (let k = 0; k < 24; k++) { const m = new Match({ first: 0 }), a = new Barrier(0, GOOD, 140 + k), z = new Rival(1, STYLES.oda, 170 + k); let t = 0, open = false; while (m.phase !== 'over' && m.t < 200) { m.step(a.input(m), z.input(m)); for (const e of m.events) { if (e.t === 'throw' && e.side === 0) { open = ++t > 8 && (m.balls[0]?.value ?? 9) <= 4; if (open) { n++; off += +(Math.abs(m.a[1].x) > 0.5); } } else if (open && (e.t === 'catch' || e.t === 'point')) { got += +(e.t === 'catch'); open = false; } } } }
  assert.ok(n > 80 && off / n > 0.7, `beside the middle ${off} of ${n}`); assert.ok(got / n > 0.88, `got ${got} of ${n}`);
});

test('whoever knows where you always throw stands there already', () => {
  const at: number[] = []; for (let k = 0; k < 24; k++) { const m = new Match({ first: 0 }); class Right extends Barrier { protected override choose(...q: Parameters<Barrier['choose']>) { const t = super.choose(...q); t.ax = 4; return t; } } const a = new Right(0, GOOD, 40 + k), z = new Rival(1, STYLES.oda, 70 + k); let n = 0; while (m.phase !== 'over' && m.t < 200) { m.step(a.input(m), z.input(m)); for (const e of m.events) if (e.t === 'throw' && e.side === 0 && ++n > 6) at.push(m.a[1].x); } }
  const mean = at.reduce((q, x) => q + x, 0) / at.length; assert.ok(at.length > 60 && mean > 0.7, `${at.length} throws, stands at ${mean.toFixed(2)}`);
});

test('on every level they are the same people: only eyes, hands and head differ', () => {
  assert.equal(LEVELS.length, 5);
  for (const [name, st] of ALL) {
    const at = ([0, 1, 2, 3, 4] as Level[]).map((l) => atLevel(st, l)); for (const q of at.slice(0, 3)) assert.deepEqual([q.body, q.depth, q.slip, q.pack, q.powers], [st.body, st.depth, st.slip, st.pack, st.powers], name);
    for (let l = 1; l < 5; l++) for (const k of ['see', 'hand', 'fumble', 'letGo'] as const) assert.ok(at[l][k] <= at[l - 1][k], `${name}: ${k} on ${LEVELS[l]}`);
    for (const q of at) assert.ok(Math.abs(q.turns.reduce((a, b) => a + b) - 1) < 1e-9); assert.ok(st.powers!.every((p) => at[4].powers!.includes(p)) && at[4].powers!.length === 4);
  }
});

test('they count how many of your throws they knew, and how many they saw', () => {
  const count = (Who: typeof Barrier | typeof Mixer) => { let knew = 0, saw = 0; for (let k = 0; k < 12; k++) { const m = new Match({ first: 0 }), a = new Who(0, GOOD, 9 + k), z = new Rival(1, STYLES.magnus, 60 + k); while (m.phase !== 'over' && m.t < 300) m.step(a.input(m), z.input(m)); knew += z.knew; saw += z.saw; } return knew / saw; };
  const b = count(Barrier), x = count(Mixer); assert.ok(b > 0.4, `barriers ${b}`); assert.ok(x < 0.2, `mixed ${x}`);
});

test('Near impossible: nobody dives for an echo before it has set off, so it is no use to send it the other way at the last moment', () => {
  for (const who of ['magnus', 'oda'] as const) for (const kind of ['smash', 'skim'] as const) {
    let points = 0; const N = 10, st = atLevel(STYLES[who], 4);
    for (let k = 0; k < N; k++) {
      const m = new Match({ first: (k % 2) as 0 | 1, target: who === 'oda' ? 11 : 15 }), a = trick(BEST, kind, 'gap', 3)(1 + k * 2), z = new Rival(1, st, 778 + k * 2); m.powers = [['echo'], st.powers ?? []];
      while (m.phase !== 'over' && m.t < 900) { m.step(a.input(m), z.input(m)); for (const e of m.events) if (e.t === 'point' && e.side === 0 && e.echo) points += e.points; }
    }
    assert.ok(points / N < 4.5, `${who}, ${kind}: echoes score ${(points / N).toFixed(1)} points a match`);
  }
});

test('whoever slides for an echo slides towards it, never the other way', () => {
  let all = 0, away = 0;
  for (const level of [2, 4] as const) for (const who of ['magnus', 'oda'] as const) for (const kind of ['smash', 'skim'] as const) for (let k = 0; k < 5; k++) {
    const m = new Match({ first: (k % 2) as 0 | 1 }), a = trick(BEST, kind, 'gap', 3)(1 + k * 2), z = new Rival(1, { ...atLevel(STYLES[who], level), craft: 1 }, 778 + k * 2); m.powers = [['echo'], []]; // They always hold on to the first one here, so a slide is for the second and not for a throw of their own.
    while (m.phase !== 'over' && m.t < 900) {
      const i = z.input(m), me = m.a[1], e = m.balls.find((b) => b.echo && b.by === 0 && b.state === 'fly');
      if (e && i.slide && me.slide < 0 && me.hands === 'hold') { const at = forecast(e).reduce((p, q) => (Math.abs(q.z - me.z) < Math.abs(p.z - me.z) ? q : p)), dx = at.x - me.x; if (Math.abs(dx) > 1) { all++; away += +(Math.sign(i.mx) !== Math.sign(dx)); } }
      m.step(a.input(m), i);
    }
  }
  assert.ok(all > 20, `only ${all} slides`); assert.ok(away <= all * 0.03, `${away} of ${all} slides go the wrong way`);
});
