import test from 'node:test';
import assert from 'node:assert/strict';
import { COURT, DT, RUN, speedOf, SWING, THROW, pushTime, radius, turnTime } from '../src/sim/tune.ts';
import type { Input } from '../src/sim/athlete.ts';
import { Match } from '../src/sim/match.ts';
import { find, incoming, play } from './help.ts';

/** Catches perfectly, lets go `after` seconds later and tells how the ball leaves. */
const heave = (after: number, at: (t: number, since: number) => Partial<Input> = () => ({}), value = 3) => {
  const { m, arrives } = incoming({ value, z: 6 });
  const log = play(m, arrives + 2.6, { hold: [[arrives, arrives + after]], at: (t) => (t < arrives ? {} : at(t, t - arrives)) });
  return { log, arrives, c: find(log, 'catch')!, th: find(log, 'throw') };
};

test('a tap sends the ball straight back', () => {
  const { c, th } = heave(0.05);
  assert.ok(th); assert.equal(th.turn, 1); assert.ok(th.at - c.at < 0.2, `${th.at - c.at}`);
});

test('after an ordinary catch the push comes first', () => {
  const { m, arrives } = incoming({ value: 5, z: 4 });
  const log = play(m, 3, { hold: [[arrives - 0.1, arrives]] });
  const c = find(log, 'catch')!, th = find(log, 'throw')!;
  assert.ok(Math.abs(th.at - c.at - pushTime(5) - SWING.snap) < 0.04, `${th.at - c.at}`);
});

test('letting go is final: pressing again does not call the ball back, but it opens the mitts for the next one', () => {
  const { m, arrives } = incoming({ value: 1, z: 6 }); let open = false;
  const log = play(m, arrives + 0.5, { hold: [[arrives, arrives + 0.25], [arrives + 0.28, 9]] }, {}, (t) => { if (t > arrives + 0.45) open = m.a[0].hands === 'reach'; });
  assert.ok(find(log, 'throw')); assert.equal(m.held(0), undefined); assert.ok(open, m.a[0].hands);
});

test('after three turns the ball crumbles and the rally is lost for half its value', () => {
  const { log, th } = heave(3);
  assert.equal(th, undefined);
  const p = find(log, 'point')!;
  assert.equal(p.why, 'crumbled'); assert.equal(p.side, 1); assert.equal(p.points, 2);
  assert.ok(find(log, 'pass'));
});

test('letting go exactly on the pass makes a clean, faster throw', () => {
  const T = turnTime(4), plain = (turns: number) => speedOf(4) * THROW.perfect * (1 + THROW.turn * turns);
  const early = heave(T - 0.03).th!, late = heave(T + 0.04).th!, half = heave(T * 0.5).th!;
  assert.equal(early.clean, true); assert.equal(late.clean, true); assert.equal(half.clean, false);
  assert.ok(Math.abs(early.speed / plain(1) - THROW.clean) < 0.02); assert.ok(Math.abs(late.speed / plain(1) - THROW.clean) < 0.02);
  assert.ok(Math.abs(half.speed / plain(0.5) - 1) < 0.02); assert.equal(heave(T + SWING.clean + 0.03).th!.clean, false);
});

test('the further it goes round, the faster it leaves', () => {
  const T = turnTime(4), v = [0.1, 0.5, 1.3, 1.7, 2.3].map((n) => heave(T * n).th!.speed);
  for (let k = 1; k < v.length; k++) assert.ok(v[k] > v[k - 1] + 0.3, v.map((q) => q.toFixed(1)).join(' '));
  assert.ok(v[4] / v[0] > 1.2 && v[4] / v[0] < 1.35);
});

test('you are slower while the ball swings', () => {
  const { m, arrives } = incoming({ value: 3 });
  play(m, arrives + 0.35, { hold: [[arrives, 9]], at: (t) => ({ mx: t > arrives ? 1 : 0 }) });
  assert.ok(Math.abs(m.a[0].vx - RUN.side * RUN.holding) < 0.1, `${m.a[0].vx}`);
});

test('the ball stays an arm away from the body while it swings, and goes all the way round', () => {
  const { m, b, arrives } = incoming({ value: 3 });
  const seen = new Set<number>();
  play(m, arrives + turnTime(4) * 1.2, { hold: [[arrives, 9]] }, {}, (t) => {
    if (b.state !== 'held' || t < arrives + 0.12) return;
    const a = m.a[0], d = Math.hypot(b.x - a.x, b.z - a.z);
    assert.ok(d > 0.5 && d < 0.95, `${d} m`);
    seen.add(Math.floor(((Math.atan2(b.x - a.x, b.z - a.z) + Math.PI) / Math.PI) * 4) % 8);
  });
  assert.equal(seen.size, 8);
});

test('whoever swings a ball beside the ice steps away from it, so that the ball never goes through the wall', () => {
  for (const value of [1, 4, 9]) for (const side of [-1, 1]) {
    const m = new Match(); m.a[0].x = side * 4.35; m.a[0].z = 5; m.give(0, value); let last = m.a[0].x, worst = 0, fastest = 0;
    play(m, 1.4, { hold: [[0, 9]], at: () => ({ mx: side }) }, {}, (t) => {
      const b = m.held(0), a = m.a[0]; if (!b) return;
      if (t > 0.25) worst = Math.max(worst, Math.abs(b.x) + radius(b.value) - COURT.wide);
      fastest = Math.max(fastest, Math.abs(a.x - last) / DT); last = a.x;
    });
    assert.ok(worst < 0.03, `ball of ${value} at ${side}: ${worst.toFixed(2)} m inside the ice`);
    assert.ok(fastest < 7, `${fastest.toFixed(1)} m/s is a jump, not a step`);
  }
});

test('in the middle of the court a ball in the mitts takes nobody anywhere', () => {
  const m = new Match(); m.a[0].x = 2; m.give(0, 9); play(m, 0.6, { hold: [[0, 9]] }); assert.equal(m.a[0].x, 2);
});
