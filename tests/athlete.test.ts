import test from 'node:test';
import assert from 'node:assert/strict';
import { move, newAthlete, noInput, type Input } from '../src/sim/athlete.ts';
import { COURT, DT, JUMP, RUN, SLIDE, pushOf, pushTime } from '../src/sim/tune.ts';

const go = (a = newAthlete(0), i: Partial<Input> = {}, s = 1, each?: (t: number) => void) => {
  for (let k = 0; k < Math.round(s / DT); k++) { move(a, { ...noInput(a.side), ...i, slide: !!i.slide && k === 0, jump: !!i.jump && k === 0 }, DT); each?.((k + 1) * DT); }
  return a;
};
const speed = (a: { vx: number; vz: number }) => Math.hypot(a.vx, a.vz);

test('full speed forwards after 0.12 seconds, and standing again as soon', () => {
  const a = go(newAthlete(0), { mz: -1 }, 0.125);
  assert.ok(Math.abs(speed(a) - RUN.front) < 0.01, `${speed(a)}`);
  go(a, {}, 0.125);
  assert.ok(speed(a) < 0.01);
});

test('sideways and backwards are a little slower, for both sides alike', () => {
  for (const s of [0, 1] as const) {
    const f = s === 0 ? -1 : 1;
    assert.ok(Math.abs(speed(go(newAthlete(s), { mz: f }, 0.3)) - RUN.front) < 0.01);
    assert.ok(Math.abs(speed(go(newAthlete(s), { mx: 1 }, 0.3)) - RUN.side) < 0.01);
    assert.ok(Math.abs(speed(go(newAthlete(s), { mz: -f }, 0.3)) - RUN.back) < 0.01);
  }
});

test('running diagonally is not faster', () => {
  assert.ok(speed(go(newAthlete(0), { mx: 1, mz: -1 }, 0.3)) <= RUN.front + 0.01);
});

test('nobody leaves their half', () => {
  for (const s of [0, 1] as const) for (const mx of [-1, 0, 1]) for (const mz of [-1, 0, 1]) for (const slide of [false, true]) {
    const a = go(newAthlete(s), { mx, mz, slide }, 3);
    const z = s === 0 ? a.z : -a.z;
    assert.ok(z >= COURT.line - 1e-9 && z <= COURT.half, `z ${z}`);
    assert.ok(Math.abs(a.x) < COURT.wide, `x ${a.x}`);
  }
});

test('a slide covers four metres in 0.45 seconds', () => {
  const a = newAthlete(0); a.x = -4;
  let end = 0;
  go(a, { mx: 1, slide: true }, 0.6, (t) => { if (a.slide < 0 && !end) end = t; if (!end) return; });
  const b = newAthlete(0); b.x = -4;
  go(b, { mx: 1, slide: true }, SLIDE.time);
  assert.ok(Math.abs(b.x + 4 - SLIDE.way) < 0.15, `${b.x + 4} m`);
  assert.ok(Math.abs(end - SLIDE.time - SLIDE.up) < 0.03, `lasts ${end}`);
});

test('the next slide has to wait 0.7 seconds', () => {
  const a = newAthlete(0); a.x = -4;
  go(a, { mx: 1, slide: true }, SLIDE.time + SLIDE.up + 0.3);
  go(a, { mx: -1, slide: true }, 0.05);
  assert.ok(a.slide < 0, 'too soon');
  go(a, {}, SLIDE.wait);
  go(a, { mx: -1, slide: true }, 0.05);
  assert.ok(a.slide >= 0, 'should slide again');
});

test('a slide without a direction goes the way you last ran', () => {
  const a = go(newAthlete(0), { mx: -1 }, 0.2);
  const x = a.x;
  go(a, { slide: true }, 0.4);
  assert.ok(a.x < x - 2.5, `${a.x - x}`);
});

test('a jump lasts 0.8 seconds and is 1.25 metres high', () => {
  const a = newAthlete(0); let top = 0, down = 0;
  go(a, { jump: true }, 1.2, (t) => { top = Math.max(top, a.y); if (a.y === 0 && !down) down = t; });
  assert.ok(Math.abs(top - JUMP.height) < 0.03, `${top} m`);
  assert.ok(Math.abs(down - JUMP.time) < 0.03, `${down} s`);
});

test('in the air you keep your way and can only steer a little', () => {
  const a = go(newAthlete(0), { mx: 1 }, 0.3); a.x = -3;
  go(a, { mx: 1, jump: true }, DT);
  go(a, { mx: -1 }, 0.1);
  assert.ok(a.vx > 2.5, `${a.vx}`);
});

test('a push ends exactly where it should, however long it takes', () => {
  for (let v = 1; v <= 9; v++) {
    const a = newAthlete(0); a.z = 5; a.push = pushOf(v); a.pushT = 0; a.pushAll = pushTime(v); go(a, {}, pushTime(v) + 0.1);
    assert.ok(Math.abs(a.z - 5 - pushOf(v)) < 1e-6, `value ${v}: at ${a.z}`); assert.equal(a.push, 0);
  }
});
