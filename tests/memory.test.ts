// What a rival makes of your last throws: only from where they went, never from your buttons.
import assert from 'node:assert/strict';
import test from 'node:test';
import { Memory, third } from '../src/ai/memory.ts';
import { Rng } from '../src/sim/rng.ts';

const fed = (...all: [number, number?][]) => { const m = new Memory(); for (const [x, mine = 0] of all) m.saw(x, mine); return m; };

test('nobody knows anything about the first throw', () => { assert.ok(new Memory().next(0).sure < 0.05); });

test('always the same side: after three throws they wait there', () => {
  for (const s of [-1, 1]) { const g = fed([4 * s], [3.6 * s], [4.2 * s]).next(0); assert.equal(g.to, s); assert.ok(g.sure > 0.55, `${g.sure}`); assert.equal(g.bet, s < 0 ? 'left' : 'right'); }
});

test('left, right, left, right is a habit too', () => {
  const g = fed([4], [-4], [4], [-4], [4], [-4]).next(0); assert.equal(g.to, 1); assert.equal(g.bet, 'across'); assert.ok(g.sure > 0.6, `${g.sure}`);
});

test('always where they are not is a habit too', () => {
  const m = fed([4, -1], [4, -0.8], [-4, 1], [4, -1.2], [-4, 0.9], [-4, 0.7], [4, -1]);
  assert.deepEqual([m.next(-1).to, m.next(1).to], [1, -1]); assert.equal(m.next(1).bet, 'open'); assert.ok(m.next(1).sure > 0.6);
});

test('always straight at them is a habit too, wherever they happen to stand', () => {
  const m = fed([0.2, 0.1], [2.4, 1.9], [-1.2, -1.9], [1.7, 1.2], [-2.6, -2.2]), g = m.next(1.4);
  assert.equal(g.bet, 'me'); assert.equal(g.to, 0); assert.ok(g.sure > 0.6, `${g.sure}`); assert.ok(m.fits(g, 1.9, 1.4), 'half a step beside them is still at them'); assert.ok(!m.fits(g, -1.2, 1.4), 'but not the other side of the middle');
  const n = fed([4], [3.8], [4.1]), h = n.next(0); assert.ok(n.fits(h, 3.5, 0)); assert.ok(!n.fits(h, 0, 0));
});

test('whoever always throws into the gap: that is known even before there is a gap', () => {
  assert.ok(new Memory().open < 0.05); assert.ok(fed([4, -1], [-4, 1], [4, -0.8], [-4, 1.2], [4, -1]).open > 0.6); assert.ok(fed([4, 1], [-4, -1], [4, 0.8], [0, 1.2], [4, 1]).open < 0.05);
});

test('next to the ice every time, whichever side: they know at least that', () => {
  const r = new Rng(5), m = new Memory(); for (let k = 0; k < 12; k++) m.saw(r.chance(0.5) ? 4 : -4, 0); assert.ok(m.edge > 0.8, `${m.edge}`);
  const n = new Memory(); for (let k = 0; k < 13; k++) n.saw([0, 4, -4][k % 3], 0); assert.ok(n.edge < 0.2, `${n.edge}`);
});

test('whoever mixes is a riddle', () => {
  const r = new Rng(9), m = new Memory(); let sure = 0; for (let k = 0; k < 400; k++) { sure += m.next(0.5).sure; m.saw([-4, 0, 4][Math.floor(r.next() * 3)], r.chance(0.5) ? 0.6 : -0.6); } assert.ok(sure / 400 < 0.25, `${sure / 400}`);
});

test('old habits fade: four throws to the other side, and they have changed their mind', () => {
  assert.equal(fed([4], [4], [4], [4], [4], [-4], [-4], [-4], [-4]).next(0).to, -1);
});

test('three thirds of the court', () => { assert.deepEqual([-4, -1.6, -1, 0, 1.4, 1.6, 4].map(third), [-1, -1, 0, 0, 0, 1, 1]); });
