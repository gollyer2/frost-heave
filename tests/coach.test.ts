import { test } from 'node:test';
import assert from 'node:assert/strict';
import { Coach } from '../src/ai/coach.ts';
import { Match, type MatchEvent } from '../src/sim/match.ts';
import { noInput } from '../src/sim/athlete.ts';
import type { Kind, Power } from '../src/sim/ball.ts';
import { DT } from '../src/sim/tune.ts';

type At<T extends MatchEvent['t']> = Extract<MatchEvent, { t: T }> & { at: number };

/** The coach on side 1, nobody at the buttons on side 0. */
function drill(set: (c: Coach, m: Match) => void, seconds: number, each: (m: Match) => void = () => {}) {
  const m = new Match({ first: 1, target: 999 }), c = new Coach(1, 7), log: (MatchEvent & { at: number })[] = []; set(c, m);
  for (let k = 0; k < seconds / DT; k++) { m.step(noInput(0), c.input(m)); for (const e of m.events) log.push({ ...e, at: m.t }); each(m); }
  return { m, log, find: <T extends MatchEvent['t']>(t: T) => log.find((e) => e.t === t) as At<T> | undefined };
}

test('a ball can be put into somebody\'s mitts, as heavy and as special as you like', () => {
  const m = new Match({ first: 1 }); m.give(1, 6, 'echo');
  const b = m.held(1)!; assert.equal(b.value, 6); assert.equal(b.power, 'echo'); assert.equal(b.bands.length, 6); assert.equal(m.phase, 'rally'); assert.equal(m.a[1].hands, 'hold'); assert.ok(m.a[1].swing);
});

for (const kind of ['drive', 'curve', 'skim', 'lob', 'smash'] as Kind[]) test(`the coach throws a ${kind} when the lesson asks for one, and it comes to you`, () => {
  const { m, find } = drill((c) => { c.drill = { gives: { kind, value: 3 } }; }, 6, (q) => { q.a[0].x = -2.5; });
  const t = find('throw')!; assert.ok(t, 'nothing was thrown'); assert.equal(t.kind, kind); assert.equal(t.value, 3);
  const end = find('point')!; assert.ok(end, 'it never arrived'); assert.ok(Math.abs(end.x - -2.5) < 1.2, `it came ${(end.x + 2.5).toFixed(2)} m beside you`); assert.ok(m);
});

test('a ball for a slide goes to your right, where no text is in the way, unless there is no room', () => {
  for (const x of [-3, 0, 3.5]) { const { find } = drill((c) => { c.drill = { gives: { kind: 'drive', value: 3, beside: 3.9, away: true } }; }, 6, (q) => { q.a[0].x = x; }); const end = find('point')!; assert.ok(Math.abs(end.x - x) > 3.4 && Math.abs(end.x) < 4.5, `you at ${x}, the ball at ${end.x.toFixed(2)}`); }
});

test('special snowballs too', () => {
  for (const power of ['time', 'echo', 'crystal'] as Power[]) {
    const { m, find } = drill((c) => { c.drill = { gives: { kind: 'drive', value: 2, power } }; }, 4);
    assert.ok(find('throw'), power); assert.ok(find(power === 'time' ? 'halt' : power === 'echo' ? 'echo' : 'glass') ?? find('point'), power); assert.ok(m);
  }
});

test('the coach catches what comes, or lets it go by when that is the lesson', () => {
  for (const takes of [true, false]) {
    let thrown = 0;
    const { log } = drill((c, m) => { c.drill = { takes, gives: null }; m.a[1].z = -5; }, 12, (m) => {
      if (m.phase === 'rally' && !m.balls.length) return;
      if (m.a[0].hands === 'free' && !m.balls.length && m.a[1].hands === 'free' && thrown < 3) { thrown++; m.give(0, 2); }
    });
    const caught = log.filter((e) => e.t === 'catch' && e.side === 1).length; assert.ok(takes ? caught >= 1 : caught === 0, `${caught} caught, takes ${takes}`);
  }
});

test('while the lesson waits, the coach waits', () => {
  const { log } = drill((c) => { c.drill = { gives: null }; }, 4); assert.equal(log.filter((e) => e.t === 'throw' || e.t === 'pack').length, 0);
});

test('a lesson can put the ball away without anybody losing', () => {
  const m = new Match({ first: 1 }); m.give(0, 4); m.drop();
  assert.ok(m.events.some((e) => e.t === 'fade')); m.step(noInput(0), noInput(1));
  assert.equal(m.balls.length, 0); assert.equal(m.phase, 'serve'); assert.deepEqual(m.score, [0, 0]); assert.equal(m.a[0].hands, 'free'); assert.equal(m.a[0].swing, null);
});

test('the coach makes every ball special again when that is the lesson', () => {
  const m = new Match({ first: 1, target: 999 }), c = new Coach(1, 3); c.drill = { gives: { kind: 'drive', value: 2, power: 'time' } }; let halts = 0, thrown = 0;
  for (let k = 0; k < 14 / DT && halts < 2; k++) {
    m.step(noInput(0), c.input(m)); for (const e of m.events) if (e.t === 'halt' && e.side === 1) halts++;
    // Somebody sends it back plain.
    const b = m.balls[0]; if (b && b.state === 'fly' && b.by === 1 && b.z > 4 && !thrown) { thrown++; m.give(0, 3); }
  }
  assert.equal(halts, 2);
});
