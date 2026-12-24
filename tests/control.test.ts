import test from 'node:test';
import assert from 'node:assert/strict';
import type { Input } from '../src/sim/athlete.ts';
import type { Match } from '../src/sim/match.ts';
import { AIM, COURT, POWER, pushOf } from '../src/sim/tune.ts';
import { count, find, incoming, play } from './help.ts';

// The player decides, the ball obeys: the same aim gives the same throw, every time.

/** Catches at the best moment, lets go `after` seconds later, and follows the ball to the bank. */
function thrown(after: number, at: (since: number) => Partial<Input>, value = 3) {
  const { m, b, arrives } = incoming({ value, z: 6 }), way: { x: number; y: number; z: number }[] = []; m.a[1].x = -4; m.a[1].z = -1;
  const log = play(m, arrives + after + 2.4, { hold: [[arrives, arrives + after]], at: (t) => (t < arrives ? {} : { az: 0, ...at(t - arrives) }) }, {}, () => { if (b.state === 'fly' && b.by === 0) way.push({ x: b.x, y: b.y, z: b.z }); });
  const th = find(log, 'throw')!, near = way.length ? way.reduce((q, p) => (Math.abs(p.z + AIM.deep) < Math.abs(q.z + AIM.deep) ? p : q)) : null;
  return { log, th, way, near, wait: th.at - arrives - after };
}

test('however you run, the ball flies straight through the place you point at', () => {
  for (const ax of [-4, -1.5, 0, 2.5, 4]) for (const [mx, mz] of [[0, 0], [1, 0], [-1, 0], [1, 1], [-1, -1]]) {
    const { th, near, way } = thrown(0.4, () => ({ ax, mx, mz }));
    assert.equal(th.kind, 'drive', `running ${mx},${mz} made it a ${th.kind}`);
    assert.ok(Math.abs(near!.x - ax) < 0.12, `aimed at ${ax}, running ${mx},${mz}: it passed at ${near!.x.toFixed(2)}`);
    const [p, q] = [way[0], near!]; for (const w of way) if (w.z < p.z && w.z > q.z) assert.ok(Math.abs(w.x - (p.x + ((q.x - p.x) * (w.z - p.z)) / (q.z - p.z))) < 0.06, 'not straight');
  }
});

test('the ball leaves as soon as you let go, wherever it is on its way round you', () => {
  for (let after = 0.02; after < 1.7; after += 0.07) { const { wait } = thrown(after, () => ({ ax: 1 })); assert.ok(wait <= 0.17, `held ${after.toFixed(2)} s: it left ${wait.toFixed(2)} s later`); }
});

test('what you do in the moment you let go is what counts, not what you do after it', () => {
  assert.equal(thrown(0.3, (s) => ({ lean: s < 0.32 ? 1 : 0 })).th.kind, 'curve');
  assert.equal(thrown(0.3, (s) => ({ lean: s > 0.32 ? 1 : 0 })).th.kind, 'drive');
  assert.equal(thrown(0.3, (s) => ({ jump: s > 0.32 })).th.kind, 'drive');
  const { near } = thrown(0.3, (s) => ({ ax: s < 0.32 ? 2 : -4 })); assert.ok(Math.abs(near!.x - 2) < 0.12, `${near!.x}`);
});

test('leaning bends the ball out to that side, and it comes back to where you point', () => {
  for (const lean of [-1, 1]) for (const ax of [-2, 0, 2]) {
    const { th, way, near } = thrown(0.3, () => ({ ax, lean })); assert.equal(th.kind, 'curve');
    const p = way[0], out = Math.max(...way.filter((w) => w.z > -AIM.deep).map((w) => (w.x - (p.x + ((near!.x - p.x) * (w.z - p.z)) / (near!.z - p.z))) * lean));
    assert.ok(out > 1, `leaning ${lean} it only bends ${out.toFixed(2)} m`); assert.ok(Math.abs(near!.x - ax) < 0.2, `aimed at ${ax}, passed at ${near!.x.toFixed(2)}`);
  }
});

test('a slide and a jump still make their own throws', () => {
  assert.equal(thrown(0.35, (s) => ({ slide: s > 0.2, mx: 1 })).th.kind, 'skim');
  assert.equal(thrown(0.35, (s) => ({ jump: s > 0.2 })).th.kind, 'lob');
  assert.equal(thrown(0.8, (s) => ({ jump: s > 0.2 && s < 0.3 })).th.kind, 'smash');
});

test('a throw knows by itself how deep it has to go: a lob behind the rival, a smash right in front of them', () => {
  const lob = thrown(0.35, (s) => ({ ax: 1, jump: s > 0.2 })), low = lob.way.find((p) => p.y < 0.4)!; assert.ok(-low.z > 7, `the lob comes down at ${low.z}`); assert.ok(Math.abs(low.x - 1) < 0.3);
  for (const deep of [3, 5.5, 8]) {
    const { m, arrives } = incoming({ value: 2, z: 6 }); m.a[1].x = -4; m.a[1].z = -deep;
    const log = play(m, arrives + 2, { hold: [[arrives, arrives + 0.8]], at: (t) => ({ ax: 2, az: 0, jump: t > arrives + 0.2 && t < arrives + 0.3 }) }), b = find(log, 'bounce')!;
    assert.ok(-b.z < deep - 0.5 && -b.z > Math.min(1.5, deep - 3), `rival ${deep} m deep, it hits the snow at ${b.z}`);
  }
});

// Catching: be there, and keep the mitts open.

test('the mitts stay open as long as the button is down', () => {
  for (const early of [0.2, 0.5, 0.9]) {
    const { m, arrives } = incoming({ value: 3 }), log = play(m, arrives + 0.1, { hold: [[Math.max(0, arrives - early), 9]] }), c = find(log, 'catch');
    assert.ok(c, `open for ${early} s: not caught`); assert.equal(c.perfect, false); assert.equal(count(log, 'miss'), 0);
  }
});

test('a short press keeps them open for a moment too, and sends the ball straight back', () => {
  const { m, arrives } = incoming({ value: 2 }), log = play(m, arrives + 0.7, { hold: [[arrives - 0.2, arrives - 0.1]] });
  assert.ok(find(log, 'catch')); const th = find(log, 'throw')!; assert.ok(th, 'it was not thrown'); assert.ok(th.at - arrives < 0.4, `${th.at - arrives}`);
});

test('pressing too early costs nothing: the next press counts at once', () => {
  const { m, arrives } = incoming({ value: 3 });
  assert.ok(find(play(m, arrives + 0.2, { hold: [[arrives - 0.6, arrives - 0.5], [arrives - 0.05, 9]] }), 'catch'));
});

test('a press that comes a tenth of a second late still catches', () => {
  const { m, arrives } = incoming({ value: 3 }); assert.ok(find(play(m, arrives + 0.4, { hold: [[arrives + 0.1, 9]] }), 'catch'));
});

test('a ball along the snow can be picked up standing, if it comes right at you; further away it takes a slide', () => {
  const o = { kind: 'skim', y: 0.5, value: 2 } as const;
  assert.ok(find(play(incoming(o).m, 1.6, { hold: [[0, 9]] }), 'catch'), 'right at the feet');
  const side = incoming({ ...o, aim: 1.4, from: 1.4 }).m; assert.equal(find(play(side, 1.8, { hold: [[0, 9]] }), 'point')?.why, 'past', 'an arm away, standing');
  let slid = 0; for (let go = 0.2; go < 0.9; go += 0.05) { const c = incoming({ ...o, aim: 2.6, from: 2.6 }); if (find(play(c.m, 1.8, { hold: [[0, 9]], at: (t) => ({ mx: t > go ? 1 : 0, slide: t > go }) }), 'catch')) slid++; }
  assert.ok(slid >= 4, `${slid} slides reach it`);
});

test('only what touches the body is a hit: open mitts beside a ball do not make you wider', () => {
  const low = incoming({ kind: 'skim', y: 0.5, value: 2, aim: 1.25, from: 1.25 }).m; assert.equal(find(play(low, 1.8, { hold: [[0, 9]] }), 'point')?.why, 'past');
});

test('whoever holds on takes the echo in with the ball', () => {
  const { m, b, arrives } = incoming({ value: 3 }); b.power = 'echo'; m.shadow(b);
  const log = play(m, arrives + POWER.echo + 0.3, { hold: [[arrives - 0.3, 9]] }), e = find(log, 'merge'); assert.ok(e, 'the echo did not melt in'); assert.equal(e.value, 5); assert.equal(count(log, 'point'), 0);
});

test('no ball is so heavy that catching it in the middle of your half costs you the rally', () => {
  assert.ok(pushOf(9) < 1.3); const { m, arrives } = incoming({ value: 9, z: 7 }), log = play(m, arrives + 1, { hold: [[0, 9]] });
  assert.ok(find(log, 'catch')); assert.equal(count(log, 'point'), 0); assert.ok(m.a[0].z < COURT.half - 0.4);
});

test('whoever still holds the button when their serve begins packs a ball, in whatever they were doing', () => {
  const m: Match = incoming({ to: 1 }).m; m.balls = []; m.phase = 'point'; m.server = 0; (m as unknown as { rest: number }).rest = 0.3;
  const log = play(m, 1.6, { hold: [[0.1, 1.2]], at: (t) => ({ jump: t > 0.2 && t < 0.25 }) }); assert.ok(find(log, 'pack'), log.map((e) => e.t).join(' ')); assert.ok(find(log, 'throw'));
});

test('a serve leaves as soon as you let go too', () => {
  const m: Match = incoming({ to: 1 }).m; m.balls = []; m.phase = 'serve'; m.server = 0; const log = play(m, 1.5, { hold: [[0.1, 0.8]], at: () => ({ ax: 1, az: 0, mx: 1 }) }), th = find(log, 'throw')!;
  assert.ok(th.at < 0.98, `${th.at}`); assert.equal(th.kind, 'drive'); assert.equal(th.value, 2);
});
