// The rivals as somebody to play against: no trick beats them every time, and nobody is out of reach.
import assert from 'node:assert/strict';
import test from 'node:test';
import { Rival } from '../src/ai/rival.ts';
import { easier, STYLES, type Style } from '../src/ai/styles.ts';
import { better, type Won } from '../src/game/save.ts';
import { Match } from '../src/sim/match.ts';
import { Barrier, GOOD, Mixer, SLOW } from '../tools/people.ts';

const ALL = Object.entries(STYLES) as [string, Style][];
/** Share of the matches that this kind of person wins. */
function wins(Who: new (side: 0 | 1, style: Style, seed: number) => Rival, st: Style, n: number, person = GOOD) {
  let w = 0; for (let k = 0; k < n; k++) { const m = new Match({ first: (k % 2) as 0 | 1 }), a = new Who(0, person, 11 + k * 2), z = new Rival(1, st, 900 + k * 2); m.powers = [[], st.powers ?? []]; while (m.phase !== 'over' && m.t < 900) m.step(a.input(m), z.input(m)); w += +(m.score[0] > m.score[1]); } return w / n;
}

for (const [name, st] of ALL) {
  test(`${name}: a serve next to the ice is no free point`, () => {
    let got = 0; const n = 60; for (let k = 0; k < n; k++) { const m = new Match({ first: 0 }), a = new Barrier(0, GOOD, 5 + k), z = new Rival(1, st, 300 + k); let done = 0; while (!done && m.t < 20) { m.step(a.input(m), z.input(m)); for (const e of m.events) { if (e.t === 'catch' && e.side === 1) done = 1; else if (e.t === 'point') done = 2; } } got += +(done === 1); }
    assert.ok(got / n >= 0.7, `got ${got} of ${n}`);
  });
  const barrier = () => wins(Barrier, st, 70), mixer = () => wins(Mixer, st, 70);
  test(`${name}: always next to the barriers loses more often than it wins, a bit of everything does better, and wins often enough`, () => {
    const b = barrier(), x = mixer(); assert.ok(b < 0.5, `always next to the barriers wins ${Math.round(b * 100)} %`); assert.ok(x > b + 0.08, `mixing wins ${Math.round(x * 100)} %, repeating ${Math.round(b * 100)} %`); assert.ok(x > 0.3, `mixing wins only ${Math.round(x * 100)} %`);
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

test('the easy rivals are the same people with slower eyes: a slower person wins about half of the matches or more', () => {
  for (const [name, st] of ALL) { const e = easier(st), hard = wins(Mixer, st, 50, SLOW), easy = wins(Mixer, e, 50, SLOW); assert.deepEqual([e.body, e.turns, e.depth, e.powers], [st.body, st.turns, st.depth, st.powers]); assert.ok(easy >= 0.44 && easy > hard + 0.15, `${name}: ${Math.round(easy * 100)} % easy, ${Math.round(hard * 100)} % hard`); }
});

test('they count how many of your throws they knew, and how many they saw', () => {
  const count = (Who: typeof Barrier | typeof Mixer) => { let knew = 0, saw = 0; for (let k = 0; k < 12; k++) { const m = new Match({ first: 0 }), a = new Who(0, GOOD, 9 + k), z = new Rival(1, STYLES.magnus, 60 + k); while (m.phase !== 'over' && m.t < 300) m.step(a.input(m), z.input(m)); knew += z.knew; saw += z.saw; } return knew / saw; };
  const b = count(Barrier), x = count(Mixer); assert.ok(b > 0.4, `barriers ${b}`); assert.ok(x < 0.2, `mixed ${x}`);
});

test('a match won against hard rivals counts for more than any easy one', () => {
  const hard: Won = { score: [15, 13], rally: 5 }, easy: Won = { score: [15, 1], rally: 5, easy: true };
  assert.ok(better(undefined, easy) && better(easy, hard) && !better(hard, easy)); assert.ok(better(hard, { score: [15, 9], rally: 2 }) && !better(hard, { score: [15, 14], rally: 2 })); assert.ok(!better({ score: [15, 0], rally: 1, easy: true }, easy));
});
