import test from 'node:test';
import assert from 'node:assert/strict';
import { launch, type Kind, type Power } from '../src/sim/ball.ts';
import { forecast } from '../src/sim/forecast.ts';
import { Match } from '../src/sim/match.ts';
import { AIM, CATCH, DT, POWER, pushOf, radius, speedOf } from '../src/sim/tune.ts';
import { count, find, incoming, play, type Plan } from './help.ts';

/** Presses at the right moment and keeps the button down. */
const takes = (arrives: number, off = 0, long = 9): Plan => ({ hold: [[arrives - DT + off, arrives - DT + off + long]] });
const clicks = (t: number, more: object = {}): Partial<Plan> => ({ at: (q) => ({ ...more, special: Math.abs(q - t) < DT / 2 }) });
/** When a ball gets within reach, on a match that nobody plays. */
function arrival(m: Match, b: { since: number }): number { let at = -1; play(m, 4, {}, {}, (t) => { if (at < 0 && b.since >= 0) at = t; }); return at; }

// ---- earning one

test('every catch fills one part of the charge, a perfect one two, and it never holds more than one ball', () => {
  for (const [off, parts] of [[0, 2], [0.08, 1]] as const) {
    let got = 0;
    for (let k = 1; k <= 4; k++) {
      const { m, arrives } = incoming({ value: 2 }); m.powers = [['time'], []]; m.a[0].charge = got; const log = play(m, arrives + 0.15, takes(arrives, off)), now = Math.min(POWER.need, got + parts);
      assert.equal(find(log, 'catch')!.perfect, off === 0); assert.equal(m.a[0].charge, now); assert.equal(count(log, 'ready'), got < POWER.need && now === POWER.need ? 1 : 0, `catch ${k}`); got = now;
    }
  }
});

test('whoever owns no special snowball has nothing to fill', () => {
  const { m, arrives } = incoming({ value: 2 }); const log = play(m, arrives + 0.1, takes(arrives)); assert.ok(find(log, 'catch')); assert.equal(m.a[0].charge, 0);
});

// ---- using it: there is no wrong moment

test('the right button turns the ball in your mitts special, and that costs the charge', () => {
  const { m, arrives } = incoming({ value: 2 }); m.powers = [['time'], []]; m.a[0].charge = 3;
  const log = play(m, arrives + 0.2, { ...takes(arrives), ...clicks(arrives + 0.1) }), e = find(log, 'power')!;
  assert.equal(e.side, 0); assert.equal(e.power, 'time'); assert.equal(m.held(0)!.power, 'time'); assert.equal(m.a[0].charge, 0); assert.equal(count(log, 'armed'), 0);
});

test('pressed while the ball is somewhere else, it counts for the next one you get', () => {
  const { m, arrives } = incoming({ value: 2 }); m.powers = [['echo'], []]; m.a[0].charge = 3; let before = false;
  const log = play(m, arrives + 0.2, { ...takes(arrives), ...clicks(arrives - 0.4) }, {}, (t) => { if (Math.abs(t - (arrives - 0.2)) < DT) before = m.a[0].armed; });
  assert.equal(count(log, 'armed'), 1); assert.equal(before, true); assert.ok(find(log, 'power')!.at > find(log, 'catch')!.at); assert.equal(m.held(0)!.power, 'echo'); assert.equal(m.a[0].charge, 0); assert.equal(m.a[0].armed, false);
});

test('a serve can be special too, whether you press before or while you pack it', () => {
  for (const t of [0.1, 0.5]) {
    const m = new Match({ first: 0 }); m.powers = [['avalanche'], []]; m.a[0].charge = 3; const log = play(m, 1.1, { hold: [[0.3, 0.8]], ...clicks(t) });
    assert.equal(find(log, 'power')!.power, 'avalanche'); assert.ok(find(log, 'throw')); assert.equal(m.balls[0].power, 'avalanche', `pressed at ${t}`);
  }
});

test('without a full charge or without a special the right button does nothing', () => {
  for (const [charge, own, late] of [[2, 'echo', 0.1], [3, null, 0.1], [2, 'echo', -0.3]] as const) {
    const { m, arrives } = incoming({ value: 2 }); m.powers = [own ? [own] : [], []]; m.a[0].charge = charge;
    const log = play(m, arrives + 0.2, { ...takes(arrives, 9), ...clicks(arrives + late) });
    assert.equal(count(log, 'power') + count(log, 'armed'), 0); assert.equal(m.a[0].armed, false);
  }
});

test('whoever owns several picks one with a number key, and it stays picked', () => {
  const m = new Match({ first: 0 }), seen: string[] = []; m.powers = [['avalanche', 'time', 'echo'], []];
  for (const pick of [0, 3, 0, 2, 7]) { m.a[0].charge = 3; m.drop(); const log = play(m, 0.6, { hold: [[0.1, 9]], at: (t) => ({ pick: t < DT ? pick : 0, special: Math.abs(t - 0.05) < DT / 2 }) }); seen.push(find(log, 'power')!.power); }
  assert.deepEqual(seen, ['avalanche', 'echo', 'echo', 'time', 'time']);
});

test('a special snowball is good for one throw: whoever catches it holds an ordinary ball', () => {
  for (const off of [0, 0.08]) {
    const again = incoming({ value: 3 }); again.b.power = 'time'; const at = arrival(again.m, again.b);
    const q = incoming({ value: 3 }); q.b.power = 'time'; const log = play(q.m, at + 0.1, takes(at, off));
    assert.equal(find(log, 'catch')!.perfect, off === 0); assert.equal(q.m.held(0)!.power, null);
  }
});

// ---- avalanche

test('an Avalanche Snowball grows on its way: three points more when it arrives, never above nine', () => {
  for (const [value, end] of [[1, 4], [4, 7], [8, 9], [9, 9]]) {
    const { m, b } = incoming({ value }); b.power = 'avalanche'; const log = play(m, 3), p = find(log, 'point')!;
    assert.equal(p.why, 'hit'); assert.equal(p.points, end); assert.equal(count(log, 'grow'), end - value); assert.equal(b.bands.length, end);
  }
});

test('it shoves whoever catches it much further, unless the catch is perfect', () => {
  const shoved = (value: number, power: Power | null, off: number) => {
    const set = () => { const q = incoming({ value, z: 4 }); q.b.power = power; return q; }, one = set(), at = arrival(one.m, one.b), { m } = set(); play(m, at + 0.7, takes(at, off)); assert.ok(m.held(0), 'not caught'); return [m.a[0].z - 4, m.held(0)!.value];
  };
  const [plain, v0] = shoved(6, null, 0.08), [heavy, v1] = shoved(3, 'avalanche', 0.08), [none, v2] = shoved(3, 'avalanche', 0);
  // The mitts stop the ball but not the snow it has gathered on its way: that falls off.
  assert.equal(v0, 7); assert.equal(v1, 4); assert.equal(v2, 4); assert.ok(Math.abs(plain - pushOf(6)) < 0.02, `${plain}`); assert.ok(Math.abs(heavy - POWER.shove * pushOf(6)) < 0.02, `${heavy}`); assert.ok(Math.abs(none) < 0.02, `${none}`);
});

test('it rolls faster and faster, and still comes past where it was aimed', () => {
  for (const kind of ['drive', 'curve', 'skim', 'lob'] as Kind[]) {
    const deep = kind === 'lob' ? 7.5 : AIM.deep, there = [null, 'avalanche'].map((power) => { const { b } = incoming({ value: 3, kind, aim: 3, from: -1, run: 4, z: 5.5 }); b.power = power as Power | null; return forecast(b).find((q) => q.z > deep)!; });
    assert.ok(there[1].t < there[0].t * 0.94, `${kind}: ${there[1].t} against ${there[0].t}`); assert.ok(Math.abs(there[1].x - there[0].x) < 0.25, `${kind}: ${there[1].x} against ${there[0].x}`);
  }
});

test('to look ahead does not make it grow', () => {
  const { b } = incoming({ value: 3 }); b.power = 'avalanche'; const way = forecast(b); assert.ok(way.length > 50); assert.equal(b.value, 3); assert.equal(b.bands.length, 3); assert.equal(b.grown, 0);
});

// ---- time

/** Where a ball crosses a line this far from the middle, and when. */
function crossing(b: { x: number; z: number; state: string }, deep: number) { const at = { x: NaN, t: NaN }; return { at, look: (t: number) => { if (Number.isNaN(at.t) && b.state === 'fly' && b.z >= deep) { at.t = t; at.x = b.x; } } }; }

test('a Time Snowball stops at the line, ticks twice, and flies on much faster to where its thrower points by then', () => {
  for (const kind of ['drive', 'curve', 'lob', 'skim'] as Kind[]) for (const ax of [2, -3]) {
    const { m, b } = incoming({ value: 3, kind, aim: 2, from: 0, run: 4 }); b.power = 'time'; m.a[0].x = ax > 0 ? -4 : 4; const c = crossing(b, AIM.deep);
    // While it is on its way to the line the thrower still points at the first place.
    const log = play(m, 2.4, {}, { at: (_, q) => ({ ax: q.balls[0]?.wait > 0.1 ? 0.4 : ax }) }, c.look), halt = find(log, 'halt')!, tick = find(log, 'tick')!, go = find(log, 'go')!;
    assert.ok(Math.abs(halt.z) < 0.15, `${kind} stops at ${halt.z}`);
    assert.ok(Math.abs(tick.at - halt.at - POWER.beat / 2) < 2 * DT); assert.ok(Math.abs(go.at - halt.at - POWER.beat) < 2 * DT);
    assert.ok(Math.abs(c.at.x - ax) < 0.35, `${kind} passes at ${c.at.x}, not ${ax}`);
    const way = Math.hypot(ax - go.x, AIM.deep - go.z), v = way / (c.at.t - go.at); assert.ok(Math.abs(v / speedOf(3) - POWER.rush) < 0.12, `${kind} flies at ${v}, not ${POWER.rush * speedOf(3)}`);
  }
});

test('while it hangs everybody can see where it will go', () => {
  const { m, b } = incoming({ value: 3, aim: 2 }); b.power = 'time'; m.a[0].x = 4; let seen = NaN;
  play(m, 1.6, {}, { at: () => ({ ax: -3 }) }, () => { if (b.wait > 0 && b.wait < 0.5 && Number.isNaN(seen)) seen = forecast(b).find((q) => q.z > AIM.deep)!.x; }); assert.ok(Math.abs(seen + 3) < 0.1, `${seen}`);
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

test('a Time Snowball hangs where mitts get to it, whatever throw it was', () => {
  for (const [kind, y] of [['drive', 1.05], ['curve', 1.05], ['skim', 0.4], ['lob', 2.1], ['smash', 2.4]] as const) for (const value of [1, 5, 9]) for (const from of [-8, -5, -0.6]) {
    const { m, b } = incoming({ value }); b.y = y; b.z = from; b.power = 'time'; launch(b, kind, 1, kind === 'lob' ? AIM.lob : kind === 'smash' ? 4 : AIM.deep, speedOf(value), 2);
    const halt = find(play(m, 2), 'halt')!, said = `${kind} of ${value} from ${from}: hangs at ${halt.y.toFixed(2)}`; assert.ok(halt.y < CATCH.high, said); if (kind !== 'skim' && kind !== 'smash') assert.ok(halt.y - radius(value) >= CATCH.low, said);
  }
});

test('a hanging ball is yours from anywhere within an arm of it, and from no further away', () => {
  // Somebody steps to that place while it hangs, and opens the mitts there.
  const take = (dx: number, dz: number) => {
    const one = incoming({ value: 4 }); one.b.power = 'time'; one.m.a[0].x = -4; const halted = find(play(one.m, 1.2), 'halt')!.at, { m, b } = incoming({ value: 4 }); b.power = 'time'; m.a[0].x = -4;
    const c = find(play(m, halted + POWER.beat, { hold: [[halted + 0.2, 9]] }, {}, (t) => { if (t > halted && b.wait > 0 && b.by === 1) { m.a[0].x = b.x + dx; m.a[0].z = b.z + dz; } }), 'catch'); return !!c && c.at < halted + 0.4;
  };
  for (const [dx, dz] of [[0, 0], [1.4, 0], [-1.4, 0.2], [0, 1.4], [1, 1], [-0.9, -0.2]]) assert.ok(take(dx, dz), `${dx} beside, ${dz} behind it`);
  for (const [dx, dz] of [[1.8, 0], [0, 1.9], [1.3, 1.3]]) assert.ok(!take(dx, dz), `${dx} beside, ${dz} behind it`);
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

test('an Echo Snowball comes a second time, a moment later, to where its thrower points by then', () => {
  for (const kind of ['drive', 'curve', 'lob', 'skim', 'smash'] as Kind[]) {
    const { m, arrives } = echoed({ value: 4, kind, aim: 0, from: 0, run: 5 }), e = m.balls[1], c = crossing(e, kind === 'smash' || kind === 'lob' ? 5.6 : AIM.deep); assert.equal(e.echo, true); assert.equal(e.state, 'wait');
    const log = play(m, arrives + POWER.echo + 0.6, { hold: [[0, 9]] }, { at: () => ({ ax: 3.4 }) }, c.look), off = find(log, 'echo')!;
    assert.ok(Math.abs(off.at - POWER.echo) < 2 * DT, `${kind} sets off at ${off.at}`); assert.equal(e.kind, kind); assert.ok(Math.abs(c.at.x - 3.4) < 0.35, `${kind} passes at ${c.at.x}`);
  }
});

test('throwing the special from the mitts makes the echo', () => {
  const { m, arrives } = incoming({ value: 2 }); m.powers = [['echo'], []]; m.a[0].charge = 3; m.a[1].x = 0;
  const log = play(m, arrives + 1 + POWER.echo, { hold: [[arrives - DT, arrives + 0.25]], ...clicks(arrives + 0.1) }, { hold: [[0, 99]] }); // They catch the first one, or the rally would be over.
  const th = find(log, 'throw')!, e = find(log, 'echo')!; assert.ok(Math.abs(e.at - th.at - POWER.echo) < 2 * DT, `${e.at - th.at}`);
});

test('an echo counts like any ball: in full when it hits, half when it gets past', () => {
  for (const value of [1, 4, 7]) {
    const { m, arrives } = echoed({ value }); m.balls.shift(); const log = play(m, arrives + POWER.echo + 0.4); // The first one is out of the way: only the echo counts here.
    const p = find(log, 'point')!; assert.equal(p.side, 1); assert.equal(p.why, 'hit'); assert.equal(p.echo, true); assert.equal(p.points, value); assert.equal(m.a[0].hands, 'down');
  }
  const { m, arrives } = echoed({ value: 5 }), log = play(m, arrives + POWER.echo + 0.8, { hold: [[arrives - DT, 9]] }, { at: () => ({ ax: 3.8 }) }), p = find(log, 'point')!;
  assert.equal(p.side, 1); assert.equal(p.why, 'past'); assert.equal(p.echo, true); assert.equal(p.points, 3); assert.deepEqual(m.score, [0, 3]); assert.equal(m.held(0), undefined);
});

test('stand in its way with the first ball in your mitts, and the echo melts into it', () => {
  const { m, arrives } = echoed({ value: 4 }), second = arrives + POWER.echo;
  const log = play(m, second + 0.1, { hold: [[arrives - DT, 9]] }), e = find(log, 'merge')!;
  assert.ok(e, 'no merge'); assert.ok(Math.abs(e.at - second) < 0.06, `${e.at - second}`); assert.equal(e.side, 0); assert.equal(e.value, 6); assert.equal(m.held(0)!.value, 6); assert.equal(m.held(0)!.bands.length, 6); assert.equal(count(log, 'throw'), 0);
});

test('with empty mitts a caught echo is only powder', () => {
  const { m, arrives } = echoed({ value: 1 }), b = m.balls[0]; b.state = 'gone'; const second = arrives + POWER.echo;
  const log = play(m, second + 0.1, { hold: [[second - 0.02, second + 0.03]] }), e = find(log, 'merge')!;
  assert.ok(e); assert.equal(e.value, 0); assert.equal(m.held(0), undefined); assert.equal(count(log, 'point'), 0); assert.notEqual(m.a[0].hands, 'hold');
});

test('when an echo ends the rally, nobody is left holding a ball that is gone', () => {
  const { m, arrives } = echoed({ value: 4 }), main = m.balls[0], other = m.a[1];
  // The first ball is back with the one who threw it when the echo strikes.
  m.balls.shift(); const back = arrives + POWER.echo - 0.4;
  const log = play(m, arrives + POWER.echo + 0.4, {}, { hold: [[back, arrives + POWER.echo + 0.3]] }, (t) => { if (Math.abs(t - back) > DT / 2) return; m.balls.push(main); main.state = 'held'; main.by = 1; other.hands = 'hold'; other.swing = { angle: 0, way: 1, passes: 0, sincePass: 9, sent: null, perfect: false, slip: false, serve: false }; });
  assert.equal(find(log, 'point')!.why, 'hit'); assert.equal(m.held(1), undefined); assert.equal(other.hands, 'free'); assert.equal(other.swing, null);
});

// ---- crystal

test('a Crystal Snowball that gets past comes back off the bank and strikes from behind', () => {
  for (const x of [-3, 0, 4]) for (const deep of [2, 5.5, 8.5]) {
    const { m, b } = incoming({ value: 5, aim: x > 0 ? -2 : 3, from: 0, z: deep }); b.power = 'crystal'; m.a[0].x = x; const log = play(m, 3), p = find(log, 'point')!;
    assert.equal(count(log, 'glass'), 1); assert.equal(p.why, 'hit', `standing at ${x}, ${deep}`); assert.equal(p.side, 1); assert.equal(p.points, 5); assert.ok(p.vz < 0);
  }
});

test('whoever runs on is missed: then it breaks over the line and counts half, like any ball that got past', () => {
  const { m, b } = incoming({ value: 5, aim: 3, from: 2, speed: POWER.ice }); b.power = 'crystal'; m.a[0].x = -3; let gone = false;
  const log = play(m, 3, { at: (_, q) => { gone ||= !!q.balls[0]?.banks; return { mx: gone ? 1 : 0 }; } }), p = find(log, 'point')!;
  assert.equal(p.why, 'past'); assert.equal(p.side, 1); assert.equal(p.points, 3); assert.equal(count(log, 'shatter'), 1); assert.ok(Math.abs(p.z) < 0.4, `breaks at ${p.z}`); assert.equal(m.server, 0);
});

test('past you is past you: from behind nobody catches it, open mitts or not', () => {
  for (const at of [0, 0.2, 0.4, 0.6, 0.8]) { const { m, b } = incoming({ value: 5, aim: 3, from: 2 }); b.power = 'crystal'; m.a[0].x = -3; const log = play(m, 3, { hold: [[at, at + 3]] }); assert.equal(count(log, 'catch'), 0); assert.equal(find(log, 'point')!.points, 5); }
});

test('ice is quick: a Crystal Snowball leaves at top speed at once, however light it is', () => {
  for (const special of [false, true]) for (const value of [1, 4, 8]) {
    const { m, arrives } = incoming({ value }); m.powers = [['crystal'], []]; m.a[0].charge = 3;
    const log = play(m, arrives + 2, { hold: [[arrives - DT + 0.08, arrives + 0.25]], ...(special ? clicks(arrives + 0.15) : {}) }), th = find(log, 'throw')!; assert.ok(special ? th.speed === POWER.ice : th.speed < POWER.ice * 0.8, `${th.speed}`);
  }
});

test('it never comes back at the one who threw it', () => {
  const { m, b } = incoming({ value: 5, aim: 3, from: 3, speed: POWER.ice }); b.power = 'crystal'; m.a[1].x = 3; m.a[0].x = -3; const log = play(m, 4, { at: (_, q) => ({ mx: q.balls[0]?.banks ? 1 : 0 }) }, { at: () => ({ mx: 0 }) });
  for (const e of log) if (e.t === 'point') assert.equal(e.side, 1);
});

// ---- a ball that is gone in the same moment

test('a catch and a turned ball say where they were, even when the ball is gone within the same step', () => {
  // The moment the ball leaves is found first; then the right button goes down in exactly that step.
  const flown = (special: number) => { const { m, arrives } = incoming({ value: 2 }); m.powers = [['time'], []]; m.a[0].charge = 3; const p: Plan = { hold: [[arrives - DT, arrives + 0.4]], at: (q) => ({ special: Math.abs(q - special) < DT / 2 }) }; return play(m, arrives + 0.8, p); };
  const left = find(flown(-1), 'throw')!, both = flown(left.at - DT), e = find(both, 'power')!, t = find(both, 'throw')!;
  assert.ok(Math.abs(e.at - t.at) < 1e-9, 'turned in the very step it left');
  for (const k of ['x', 'y', 'z'] as const) assert.ok(Number.isFinite(e[k]), `turned: ${k}`);
  // With the back to the bank, whoever presses a moment too late is buried in the same step.
  let gone = 0;
  for (let z = 9; z < 9.8; z += 0.02) {
    const { m, b, arrives } = incoming({ value: 9, z }); if (arrives < 0) continue; b.power = 'avalanche';
    play(m, arrives + 0.6, { hold: [[arrives + 0.06, arrives + 2]] }, {}, () => { for (const q of m.events) if (q.t === 'catch') { for (const k of ['x', 'y', 'z'] as const) assert.ok(Number.isFinite(q[k]), `caught at ${z.toFixed(2)}: ${k}`); if (!m.held(0)) gone++; } });
  }
  assert.ok(gone > 0, 'one of them was gone at once');
});
