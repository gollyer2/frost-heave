import test from 'node:test';
import assert from 'node:assert/strict';
import { launch } from '../src/sim/ball.ts';
import { forecast } from '../src/sim/forecast.ts';
import { Match } from '../src/sim/match.ts';
import { COURT, DT, POWER, speedOf, turnTime } from '../src/sim/tune.ts';
import { count, find, incoming, play, type Plan } from './help.ts';

/** Presses at the right moment and keeps the button down. */
const takes = (arrives: number, off = 0, long = 9): Plan => ({ hold: [[arrives - DT + off, arrives - DT + off + long]] });
const clicks = (t: number): Partial<Plan> => ({ at: (q) => ({ special: Math.abs(q - t) < DT / 2 }) });

// ---- earning one

test('three perfect catches fill the charge, and it never holds more than one ball', () => {
  let got = 0;
  for (let k = 1; k <= 4; k++) {
    const { m, arrives } = incoming({ value: 2 }); m.a[0].perfects = got; const log = play(m, arrives + 0.05, takes(arrives));
    assert.equal(find(log, 'catch')!.perfect, true); got = m.a[0].perfects; assert.equal(got, Math.min(k, POWER.need)); assert.equal(count(log, 'ready'), k === POWER.need ? 1 : 0, `catch ${k}`);
  }
});

test('the right button turns the swinging ball into the special you carry, and that costs the charge', () => {
  const { m, arrives } = incoming({ value: 2 }); m.powers = [['time'], []]; m.a[0].perfects = 3;
  const log = play(m, arrives + 0.2, { ...takes(arrives), ...clicks(arrives + 0.1) }), e = find(log, 'power')!;
  assert.equal(e.side, 0); assert.equal(e.power, 'time'); assert.equal(m.held(0)!.power, 'time'); assert.equal(m.a[0].perfects, 0);
});

test('without the charge, without a special or without a ball the right button does nothing', () => {
  for (const [perfects, own, late] of [[2, 'echo', 0.1], [3, null, 0.1], [3, 'echo', -0.3]] as const) {
    const { m, arrives } = incoming({ value: 2 }); m.powers = [own ? [own] : [], []]; m.a[0].perfects = perfects;
    const log = play(m, arrives + 0.2, { ...takes(arrives, 0.05), ...clicks(arrives + late) });
    assert.equal(count(log, 'power'), 0); assert.equal(m.held(0)!.power, null); assert.equal(m.a[0].perfects, perfects);
  }
});

test('whoever carries several takes them in turn', () => {
  const seen: string[] = [], m = new Match({ first: 0 }); m.powers = [['time', 'echo', 'crystal'], []];
  for (let k = 0; k < 4; k++) { m.a[0].perfects = 3; const { m: q, arrives } = incoming({ value: 2 }); q.powers = m.powers; q.used = m.used; q.a[0].perfects = 3; const e = find(play(q, arrives + 0.2, { ...takes(arrives), ...clicks(arrives + 0.1) }), 'power')!; seen.push(e.power); m.used = q.used; }
  assert.deepEqual(seen, ['time', 'echo', 'crystal', 'time']);
});

test('an ordinary catch lets the power out, a perfect one keeps it for you', () => {
  for (const [off, left] of [[0, 'time'], [0.05, null]] as const) {
    const { m, b } = incoming({ value: 3 }); b.power = 'time';
    const first = play(m, 3, {}, {}, () => {}); void first;
    // The moment it arrives is another one now, so it is measured again.
    const again = incoming({ value: 3 }); again.b.power = 'time'; const at = arrival(again.m, again.b);
    const q = incoming({ value: 3 }); q.b.power = 'time'; const log = play(q.m, at + 0.1, takes(at, off));
    assert.equal(find(log, 'catch')!.perfect, off === 0); assert.equal(q.m.held(0)!.power, left);
  }
});

/** When a ball gets within reach, on a match that nobody plays. */
function arrival(m: Match, b: { since: number }): number { let at = -1; play(m, 4, {}, {}, (t) => { if (at < 0 && b.since >= 0) at = t; }); return at; }

// ---- time

test('a Time Snowball stops at the line, ticks twice, and flies the same way on at double speed', () => {
  for (const kind of ['drive', 'curve', 'lob', 'skim'] as const) {
    const plain = incoming({ value: 3, kind, aim: 2, from: -1, run: 4 }), way = forecast(plain.b);
    const { m, b } = incoming({ value: 3, kind, aim: 2, from: -1, run: 4 }); b.power = 'time'; m.a[0].x = -4;
    const log = play(m, 2.4), halt = find(log, 'halt')!, tick = find(log, 'tick')!, go = find(log, 'go')!;
    assert.ok(Math.abs(halt.z) < 0.15, `${kind} stops at ${halt.z}`);
    assert.ok(Math.abs(tick.at - halt.at - POWER.beat / 2) < 2 * DT); assert.ok(Math.abs(go.at - halt.at - POWER.beat) < 2 * DT);
    const p = find(log, 'point')!, end = way[way.length - 1], cross = way.find((q) => q.z >= 0)!;
    assert.equal(p.why, 'past'); assert.ok(Math.abs(p.x - end.x) < 0.05, `${kind} lands at ${p.x}, not ${end.x}`);
    assert.ok(Math.abs(p.at - go.at - (end.t - cross.t) / POWER.rush) < 0.03, `${kind} takes ${p.at - go.at}, not ${(end.t - cross.t) / 2}`);
  }
});

test('a Time Snowball thrown from right at the line still flies a bit before it stops', () => {
  const { m, b } = incoming({ value: 9 }); b.z = 0.3; b.power = 'time'; launch(b, 'drive', 0, 6, speedOf(9));
  const halt = find(play(m, 2), 'halt')!; assert.ok(halt.z > 0.7 && halt.z < 1.6, `${halt.z}`);
});

test('a Time Snowball can be plucked out of the air while it hangs', () => {
  const { m, b } = incoming({ value: 5, z: 0.55 }); b.power = 'time'; let halted = -1;
  play(m, 1, {}, {}, (t) => { if (halted < 0 && b.wait > 0) halted = t; });
  const q = incoming({ value: 5, z: 0.55 }); q.b.power = 'time'; const log = play(q.m, halted + 0.5, { hold: [[halted + 0.4, 9]] }), c = find(log, 'catch')!;
  assert.ok(c, 'not caught'); assert.equal(c.perfect, false);
});

test('nobody is skipped by a heavy, clean, quick Time Snowball', () => {
  for (let k = 0; k < 24; k++) {
    const { m, b } = incoming({ value: 9, speed: 30, z: 2 + k * 0.31 }); b.power = 'time';
    assert.equal(find(play(m, 3), 'point')!.why, 'hit', `at ${2 + k * 0.31}`);
  }
});

// ---- echo

/** Side 1 catches nothing here: a ball is thrown by side 1 with an echo behind it. */
function echoed(o: Parameters<typeof incoming>[0] = {}) { const q = incoming(o); q.b.power = 'echo'; q.m.shadow(q.b); return q; }

test('an Echo Snowball comes again, the same way, a moment later', () => {
  const { m } = echoed({ value: 4, kind: 'curve', aim: 3, from: 0, run: 5 }); m.a[0].x = -4; const e = m.balls[1], main = m.balls[0], a: [number, number][] = [], b: [number, number][] = [];
  assert.equal(e.echo, true); assert.equal(e.state, 'wait');
  play(m, 1.3, {}, {}, () => { if (main.state === 'fly') a.push([main.x, main.z]); if (e.state === 'fly') b.push([e.x, e.z]); });
  assert.ok(b.length > 40); for (let k = 0; k < Math.min(a.length, b.length) - 2; k++) assert.ok(Math.hypot(a[k][0] - b[k + 1][0], a[k][1] - b[k + 1][1]) < 1e-6, `step ${k}`);
});

test('throwing the special from the mitts makes the echo', () => {
  const { m, arrives } = incoming({ value: 2 }); m.powers = [['echo'], []]; m.a[0].perfects = 3;
  const log = play(m, arrives + 2, { hold: [[arrives - DT, arrives + 0.25]], ...clicks(arrives + 0.1) }, { at: () => ({ mx: 1 }) });
  const th = find(log, 'throw')!, e = find(log, 'echo')!; assert.ok(Math.abs(e.at - th.at - POWER.echo) < 2 * DT, `${e.at - th.at}`);
});

test('an echo that hits you counts half, one that goes past counts nothing', () => {
  for (const [value, half] of [[1, 1], [4, 2], [7, 4]] as const) {
    const { m, arrives } = echoed({ value }), log = play(m, arrives + 1, { hold: [[arrives - DT, 9]] });
    const p = find(log, 'point')!; assert.equal(p.side, 1); assert.equal(p.why, 'hit'); assert.equal(p.points, half); assert.equal(m.a[0].hands, 'down');
  }
  const { m, arrives } = echoed({ value: 4 }), log = play(m, arrives + 1.4, { hold: [[arrives - DT, 9]], at: (t) => ({ mx: t > arrives + 0.3 ? 1 : 0 }) });
  assert.equal(count(log, 'point'), 0); assert.equal(count(log, 'fade'), 1); assert.ok(m.held(0) || m.phase === 'rally');
});

test('caught in the same rhythm, the echo melts into the ball you hold', () => {
  const { m, arrives } = echoed({ value: 4 }), second = arrives + POWER.echo;
  const log = play(m, second + 0.1, { hold: [[arrives - DT, second - 0.1], [second - 0.02, 9]] }), e = find(log, 'merge')!;
  assert.ok(e, 'no merge'); assert.equal(e.side, 0); assert.equal(e.value, 6); assert.equal(m.held(0)!.value, 6); assert.equal(m.held(0)!.bands.length, 6); assert.equal(count(log, 'throw'), 0);
});

test('with empty mitts a caught echo is only powder', () => {
  const { m, arrives } = echoed({ value: 1 }), b = m.balls[0]; b.state = 'gone'; const second = arrives + POWER.echo;
  const log = play(m, second + 0.1, { hold: [[second - 0.02, 9]] }), e = find(log, 'merge')!;
  assert.ok(e); assert.equal(e.value, 0); assert.equal(m.held(0), undefined); assert.equal(count(log, 'point'), 0); assert.equal(m.a[0].hands, 'free');
});

test('hammering the button does not catch an echo', () => {
  const { m, arrives } = echoed({ value: 6 }), second = arrives + POWER.echo;
  // Pressed far too early, and again at once: the second press comes while the mitts still snap at nothing.
  const log = play(m, second + 0.4, { hold: [[arrives - DT, second - 0.32], [second - 0.3, second - 0.08], [second - 0.05, 9]] });
  assert.equal(count(log, 'merge'), 0); assert.equal(find(log, 'point')?.why, 'hit');
});

test('pressing again before the ball has left holds on to it', () => {
  const { m, arrives } = incoming({ value: 1 }), T = turnTime(2);
  const log = play(m, arrives + 0.95, { hold: [[arrives - DT, arrives + 0.1], [arrives + 0.2, 9]] });
  assert.ok(T < 0.7); assert.equal(count(log, 'throw'), 0); assert.ok(m.held(0));
});

// ---- crystal

test('a Crystal Snowball comes back off the bank and scores only on a hit', () => {
  const { m, b } = incoming({ value: 5, aim: 3, from: 2 }); b.power = 'crystal'; m.a[0].x = -3; m.a[1].x = -4;
  const log = play(m, 9); assert.equal(count(log, 'point'), 0); assert.equal(count(log, 'glass'), POWER.banks - 1); assert.equal(count(log, 'shatter'), 1);
  assert.deepEqual(m.score, [0, 0]); assert.equal(m.server, 1);
});

test('it can hit from behind', () => {
  const { m, b } = incoming({ value: 5, aim: 2.5, from: 2.5 }); b.power = 'crystal'; m.a[1].x = -4;
  let gone = false; const log = play(m, 4, { at: (_, q) => { if (q.balls[0]?.banks) gone = true; const to = gone ? (q.balls[0]?.x ?? 0) : 1.5; return { mx: Math.sign(to - q.a[0].x) * Math.min(1, Math.abs(to - q.a[0].x) * 3) }; } });
  const p = find(log, 'point')!; assert.equal(p.why, 'hit'); assert.equal(p.side, 1); assert.equal(p.points, 5); assert.ok(p.vz < 0);
});

test('and it can hit the one who threw it', () => {
  const { m, b } = incoming({ value: 5, aim: 2.5, from: 2.5 }); b.power = 'crystal'; m.a[0].x = -3;
  const log = play(m, 5, {}, { at: (_, q) => { const to = q.balls[0]?.x ?? 0; return { mx: Math.sign(to - q.a[1].x) * Math.min(1, Math.abs(to - q.a[1].x) * 3) }; } });
  const p = find(log, 'point')!; assert.equal(p.why, 'hit'); assert.equal(p.side, 0);
});

test('whoever threw it may catch it again', () => {
  const run: Plan['at'] = (_, q) => { const to = q.balls[0]?.x ?? 0; return { mx: Math.sign(to - q.a[1].x) * Math.min(1, Math.abs(to - q.a[1].x) * 3) }; };
  const one = incoming({ value: 5, aim: 2.5, from: 2.5 }); one.b.power = 'crystal'; one.m.a[0].x = -3; let at = -1; play(one.m, 5, {}, { at: run }, (t) => { if (at < 0 && one.b.banks && one.b.since >= 0) at = t; });
  const { m, b } = incoming({ value: 5, aim: 2.5, from: 2.5 }); b.power = 'crystal'; m.a[0].x = -3;
  const log = play(m, at + 0.1, {}, { at: run, hold: [[at - DT, 9]] }), c = find(log, 'catch')!; assert.ok(c, 'not caught'); assert.equal(c.side, 1); assert.equal(c.value, 6); assert.equal(c.perfect, true); assert.equal(m.held(1)!.power, 'crystal');
});

test('the forecast knows the way of a crystal, bounces and all', () => {
  const { m, b } = incoming({ value: 5, aim: 3, from: 1 }); b.power = 'crystal'; m.a[0].x = -4; m.a[1].x = -4; const way = forecast(b, 6), seen: [number, number][] = [];
  play(m, 6, {}, {}, () => { if (b.state === 'fly') seen.push([b.x, b.z]); });
  assert.ok(way.some((q) => q.z > COURT.half - 1)); assert.ok(way.some((q) => q.z < -COURT.half + 1));
  for (let k = 0; k < Math.min(way.length - 1, seen.length); k += 20) assert.ok(Math.hypot(way[k + 1].x - seen[k][0], way[k + 1].z - seen[k][1]) < 0.05, `step ${k}`);
});

test('when an echo ends the rally, nobody is left holding a ball that is gone', () => {
  const { m, arrives } = echoed({ value: 4 }), main = m.balls[0], other = m.a[1];
  // The first ball is back with the one who threw it when the echo strikes.
  main.state = 'held'; main.by = 1; other.hands = 'hold'; other.swing = { angle: 0, way: 1, passes: 0, sincePass: 9, gone: -1, perfect: false, slip: false, serve: false };
  const log = play(m, arrives + 1, {}, { hold: [[0, 9]] });
  assert.equal(find(log, 'point')!.why, 'hit'); assert.equal(m.held(1), undefined); assert.equal(other.hands, 'free'); assert.equal(other.swing, null);
});
