import test from 'node:test';
import assert from 'node:assert/strict';
import { Match } from '../src/sim/match.ts';
import { newBall, launch } from '../src/sim/ball.ts';
import { DT, PACK, turnTime } from '../src/sim/tune.ts';
import { count, find, incoming, play } from './help.ts';

test('a hit scores the full value of the ball', () => {
  for (const v of [1, 4, 9]) {
    const { m } = incoming({ value: v });
    const p = find(play(m, 1.2), 'point')!;
    assert.equal(p.why, 'hit'); assert.equal(p.side, 1); assert.equal(p.points, v);
    assert.deepEqual(m.score, [0, v]);
  }
});

test('past the rival into the bank scores half, rounded up', () => {
  for (const [v, half] of [[1, 1], [2, 1], [3, 2], [5, 3], [9, 5]]) {
    const { m } = incoming({ value: v, aim: 3 });
    const p = find(play(m, 1.6), 'point')!;
    assert.equal(p.why, 'past'); assert.equal(p.points, half);
  }
});

test('a burst knows which way the ball was going', () => {
  const hit = find(play(incoming({ value: 4 }).m, 1.2), 'point')!, past = find(play(incoming({ value: 4, from: 0.5, aim: 3 }).m, 1.6), 'point')!;
  assert.ok(hit.vz > 8, `hit ${hit.vz}`); assert.ok(past.vz > 8, `past ${past.vz}`); assert.ok(past.vx > 1, `past ${past.vx}`);
});

test('the loser of the rally serves next', () => {
  const { m } = incoming({ to: 0 });
  const log = play(m, 5);
  assert.equal(m.phase, 'serve'); assert.equal(m.server, 0);
  assert.equal(count(log, 'point'), 1);
  assert.equal(find(log, 'serve')!.side, 0);
  assert.ok(find(log, 'serve')!.at - find(log, 'point')!.at < 3);
});

test('a longer press packs a heavier ball, three layers at most', () => {
  for (const [s, v] of [[0.1, 1], [PACK.layer + 0.1, 2], [PACK.layer * 2 + 0.1, 3], [3, 3]]) {
    const m = new Match({ first: 0 });
    const log = play(m, s + 1.5, { hold: [[0.1, 0.1 + s]] });
    const th = find(log, 'throw');
    assert.ok(th, 'no serve');
    assert.equal(th.value, v); assert.equal(th.turn, 1); assert.equal(m.phase === 'serve', false);
    assert.ok(Math.abs(th.at - 0.1 - Math.max(s, PACK.first) - turnTime(v)) < 0.05, `${th.at}`);
  }
});

test('only the server can start', () => {
  const m = new Match({ first: 1 });
  play(m, 2, { hold: [[0.1, 0.4]] });
  assert.equal(m.phase, 'serve'); assert.equal(m.balls.filter((b) => b.state !== 'gone').length, 0);
});

test('the match ends at the target and nothing moves the score after it', () => {
  const { m } = incoming({ value: 9 });
  m.score = [3, 8];
  const log = play(m, 6);
  assert.deepEqual(m.score, [3, 17]); assert.equal(m.phase, 'over'); assert.equal(find(log, 'over')!.side, 1);
  assert.equal(find(log, 'serve'), undefined);
});

test('the same buttons give the same match', () => {
  const run = () => {
    const m = new Match({ first: 0 });
    const log = play(m, 12, { hold: [[0.2, 0.9], [2.1, 2.3], [3.4, 4], [6, 6.2], [8, 8.4]], at: (t) => ({ mx: Math.sin(t * 3), mz: Math.cos(t * 2), slide: t % 2 < 0.1, jump: t % 3 < 0.1, ax: 2 }) },
      { hold: [[1.6, 1.8], [2.9, 3.3], [5, 5.2], [7, 7.3], [9, 9.4]], at: (t) => ({ mx: Math.cos(t * 2.3), mz: Math.sin(t), slide: t % 2.5 < 0.1, ax: -1 }) });
    return JSON.stringify([log, m.a, m.balls, m.score]);
  };
  assert.equal(run(), run());
});

test('no ball skips through anyone, up to 40 metres a second', () => {
  for (const speed of [14, 23, 31.7, 40]) for (const x of [-0.35, 0, 0.35]) for (let k = 0; k < 6; k++) {
    const m = new Match({ first: 1 });
    m.a[0].z = 6 + k * 0.05; m.phase = 'rally';
    const b = newBall(1, 1); b.state = 'fly'; b.x = x; b.y = 1.05; b.z = -4; b.bands = [1];
    launch(b, 'drive', x, 6, speed); m.balls = [b];
    assert.equal(find(play(m, 1.4), 'point')?.why, 'hit', `speed ${speed}, ${x} m beside the middle`);
  }
});

test('a ball that is dodged by a step to the side does not hit', () => {
  const { m } = incoming({ value: 1 });
  m.a[0].x = 0.75;
  assert.equal(find(play(m, 1.6), 'point')?.why, 'past');
});

test('time stands for both sides alike: a mirrored rally has a mirrored result', () => {
  const run = (to: 0 | 1) => {
    const { m, arrives } = incoming({ to, value: 4 });
    const plan = { hold: [[arrives + 0.02, arrives + 0.6]] as [number, number][] };
    const log = play(m, 2.4, to === 0 ? plan : {}, to === 1 ? plan : {});
    return log.map((e) => [e.t, Math.round(e.at * 1000)]);
  };
  assert.deepEqual(run(0), run(1));
});

test('events are only those of the last step', () => {
  const m = new Match({ first: 0 });
  play(m, 0.5, { hold: [[0.1, 0.2]] });
  const p = play(m, 5 * DT);
  assert.ok(p.length <= 1);
});
