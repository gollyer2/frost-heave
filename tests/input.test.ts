// Mouse and keys on their way into the match: what counts is what was true when you did it, not when the next picture was made.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import * as THREE from 'three';
import { noInput } from '../src/sim/athlete.ts';

/** A page that has nothing but events. */
function desk() {
  const hear = new Map<string, ((e: object) => void)[]>(), on = (t: string, f: (e: object) => void) => hear.set(t, [...(hear.get(t) ?? []), f]);
  const el = { addEventListener: on, getBoundingClientRect: () => ({ left: 0, width: 1600 }), requestPointerLock: () => { doc.pointerLockElement = el; send('pointerlockchange', 0); } }, doc = { addEventListener: on, pointerLockElement: null as object | null };
  Object.assign(globalThis, { addEventListener: on, document: doc, innerHeight: 900 });
  const send = (t: string, timeStamp: number, e: object = {}) => { for (const f of hear.get(t) ?? []) f({ timeStamp, repeat: false, preventDefault() {}, ...e }); };
  return { el: el as unknown as HTMLElement, send, key: (t: number, code: string, down: boolean) => send(down ? 'keydown' : 'keyup', t, { code }), slide: (t: number, px: number) => send('mousemove', t, { movementX: px }) };
}
async function sit() {
  const d = desk(), { Controls } = await import('../src/game/input.ts'), c = new Controls(d.el, new THREE.PerspectiveCamera()); c.live = true;
  d.send('mousedown', 0, { button: 0 }); await new Promise((f) => setTimeout(f)); assert.equal(c.locked, true); c.step(0, noInput(0)); return { ...d, c, to: noInput(0) };
}

test('a throw goes where the marker was when you let go, however fast the hand flies on', async () => {
  const { c, send, slide, to } = await sit();
  slide(10, 120); const there = c.aim; assert.ok(there > 1);
  send('mouseup', 14, { button: 0 }); slide(15, -400); assert.ok(c.aim < -1); // All of that before the next picture.
  c.step(16, to); assert.equal(to.release, true); assert.equal(to.ax, there);
  c.step(24, to); assert.equal(to.release, false); assert.equal(to.ax, c.aim);
});

test('a throw bends when Q goes up together with the button', async () => {
  const { c, send, key, to } = await sit();
  key(5, 'KeyQ', true); c.step(8, to); assert.equal(to.lean, -1);
  send('mouseup', 12, { button: 0 }); key(13, 'KeyQ', false);
  c.step(16, to); assert.equal(to.release, true); assert.equal(to.lean, -1);
});

test('fingers do not let go in the same moment: leaning lasts a tenth of a second longer than the key', async () => {
  const { c, send, key, to } = await sit();
  key(5, 'KeyE', true); c.step(8, to); key(100, 'KeyE', false); c.step(150, to); assert.equal(to.lean, 1);
  send('mouseup', 180, { button: 0 }); c.step(184, to); assert.equal(to.release, true); assert.equal(to.lean, 1);
  c.step(260, to); assert.equal(to.lean, 0);
});

test('the other side counts at once', async () => {
  const { c, key, to } = await sit();
  key(5, 'KeyE', true); c.step(8, to); key(20, 'KeyE', false); key(24, 'KeyQ', true); c.step(30, to); assert.equal(to.lean, -1);
  key(40, 'KeyE', true); c.step(48, to); assert.equal(to.lean, 1); // Both down: the one pressed last.
});

test('number keys choose which special snowball comes next, as many as you have', async () => {
  const { c, key, to } = await sit(); c.picks = 3;
  key(5, 'Digit2', true); c.step(8, to); assert.equal(to.pick, 2); assert.equal(c.picked, 1); c.step(16, to); assert.equal(to.pick, 0);
  key(20, 'Digit4', true); c.step(24, to); assert.equal(to.pick, 0, 'there are only three'); assert.equal(c.picked, 1);
  key(30, 'Numpad1', true); c.step(32, to); assert.equal(to.pick, 1);
});

test('the wheel goes through them, one for every notch, and round again', async () => {
  const { c, send, to } = await sit(); c.picks = 3; const notch = (t: number, e: object) => { send('wheel', t, { deltaMode: 0, ...e }); c.step(t + 4, to); return to.pick; };
  assert.equal(notch(10, { deltaY: 100 }), 2); assert.equal(notch(300, { deltaY: 120 }), 3); assert.equal(notch(600, { deltaY: 100 }), 1); assert.equal(notch(900, { deltaY: -100 }), 3);
  assert.equal(notch(1200, { deltaY: 3, deltaMode: 1 }), 1, 'Firefox counts in lines');
  // A wheel without notches: many small steps make one.
  assert.equal(notch(1500, { deltaY: 20 }), 0); assert.equal(notch(1510, { deltaY: 20 }), 0); assert.equal(notch(1520, { deltaY: 20 }), 2);
  c.picks = 1; assert.equal(notch(2000, { deltaY: 100 }), 0, 'nothing to choose from');
});
