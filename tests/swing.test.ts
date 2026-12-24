import test from 'node:test';
import assert from 'node:assert/strict';
import { COURT, DT, speedOf, SWING, THROW, pushTime, radius, turnTime } from '../src/sim/tune.ts';
import type { Input } from '../src/sim/athlete.ts';
import { Match } from '../src/sim/match.ts';
import { find, incoming, play } from './help.ts';

/** Catches perfectly, lets go `after` seconds later and tells how the ball leaves. */
const heave = (after: number, at: (t: number, since: number) => Partial<Input> = () => ({}), value = 3) => {
  const { m, arrives } = incoming({ value, z: 6 });
  const log = play(m, arrives + 2.6, { hold: [[arrives, arrives + after]], at: (t) => (t < arrives ? {} : at(t, t - arrives)) });
  return { log, arrives, c: find(log, 'catch')!, th: find(log, 'throw') };
};

test('a tap returns the ball on the first turn', () => {
  const { c, th } = heave(0.05);
  assert.ok(th); assert.equal(th.turn, 1);
  assert.ok(Math.abs(th.at - c.at - turnTime(4)) < 0.03, `${th.at - c.at}`);
});

test('after an ordinary catch the push comes first', () => {
  const { m, arrives } = incoming({ value: 5, z: 4 });
  const log = play(m, 3, { hold: [[arrives - 0.1, arrives]] });
  const c = find(log, 'catch')!, th = find(log, 'throw')!;
  assert.ok(Math.abs(th.at - c.at - pushTime(5) - turnTime(6)) < 0.03, `${th.at - c.at}`);
});

test('held on, the ball leaves on the next pass after letting go', () => {
  const { c, th } = heave(turnTime(4) * 1.5);
  assert.equal(th!.turn, 2);
  assert.ok(Math.abs(th!.at - c.at - 2 * turnTime(4)) < 0.04);
});

test('after three turns the ball crumbles and the rally is lost for half its value', () => {
  const { log, th } = heave(3);
  assert.equal(th, undefined);
  const p = find(log, 'point')!;
  assert.equal(p.why, 'crumbled'); assert.equal(p.side, 1); assert.equal(p.points, 2);
  assert.ok(find(log, 'pass'));
});

test('letting go exactly on the pass makes a clean, faster throw', () => {
  const T = turnTime(4);
  const early = heave(T - 0.03).th!, late = heave(T + 0.04).th!, tap = heave(0.05).th!;
  assert.equal(early.clean, true); assert.equal(late.clean, true); assert.equal(tap.clean, false);
  assert.equal(early.turn, 1); assert.equal(late.turn, 1);
  assert.ok(Math.abs(early.speed / tap.speed - THROW.clean) < 0.01);
  assert.ok(Math.abs(tap.speed - speedOf(4) * THROW.perfect) < 0.01);
  assert.equal(heave(T + SWING.clean + 0.03).th!.turn, 2);
});

test('every further turn adds speed', () => {
  const T = turnTime(4), one = heave(0.05).th!, two = heave(T * 1.4).th!, three = heave(T * 2.4).th!;
  assert.ok(Math.abs(two.speed / one.speed - 1 - THROW.turn) < 0.01);
  assert.ok(Math.abs(three.speed / one.speed - 1 - 2 * THROW.turn) < 0.01);
});

test('the ball does what your body does when it leaves', () => {
  const T = turnTime(4);
  assert.equal(heave(0.05).th!.kind, 'drive');
  assert.equal(heave(0.05, () => ({ mx: 1 })).th!.kind, 'curve');
  assert.equal(heave(0.05, () => ({ mz: -1 })).th!.kind, 'drive', 'running forwards is not a curve');
  assert.equal(heave(0.05, (_t, s) => ({ mx: 1, slide: s > T - 0.3 })).th!.kind, 'skim');
  assert.equal(heave(0.05, (_t, s) => ({ jump: s > T - 0.2 })).th!.kind, 'lob');
  assert.equal(heave(0.05, (_t, s) => ({ jump: s > T - 0.6 && s < T - 0.5 })).th!.kind, 'smash');
});

test('you are slower while the ball swings', () => {
  const { m, arrives } = incoming({ value: 3 });
  play(m, arrives + 0.35, { hold: [[arrives, 9]], at: (t) => ({ mx: t > arrives ? 1 : 0 }) });
  assert.ok(m.a[0].vx > 3 && m.a[0].vx < 4.2, `${m.a[0].vx}`);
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
