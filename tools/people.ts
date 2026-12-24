// Test players that stand for people. They run where the circle is and hold the button early, as people do; what they differ in is where they throw.
import { Rival, type Throw } from '../src/ai/rival.ts';
import type { Style } from '../src/ai/styles.ts';
import type { Ball } from '../src/sim/ball.ts';
import type { Match } from '../src/sim/match.ts';

/** Somebody who has understood the game: sees the circle after 0.28 s, seldom drops anything, slides now and then. */
export const GOOD: Style = { see: 0.28, hand: 0.05, early: 0.2, fumble: 0.03, legs: 1, dive: 0.25, turns: [0.85, 0.15, 0], body: { drive: 1, curve: 0, skim: 0, lob: 0, smash: 0 }, depth: 5.5, slip: 0, letGo: 0.1, attack: 1, pack: [0.4, 0.3, 0.3], wit: 0 };

/** The same person with slower eyes, who seldom slides. */
export const SLOW: Style = { ...GOOD, see: 0.36, fumble: 0.06, legs: 0.95, dive: 0.1 };

/** Always next to the barriers, to the side where the other one is not. The first person who could aim played like this, and won 15:2, 15:0, 15:2. */
export class Barrier extends Rival {
  protected override choose(m: Match, b: Ball): Throw {
    const q = super.choose(m, b), x = m.a[1 - this.side].x, r = this.rng;
    q.ax = (x > 0.4 ? -1 : x < -0.4 ? 1 : r.chance(0.5) ? 1 : -1) * r.between(3.7, 4.3); q.go = r.between(0.02, 0.35); return q;
  }
}

/** A bit of everything: every third of the court, every kind of throw, but looks where the other one stands. */
export class Mixer extends Rival {
  protected override choose(m: Match, b: Ball): Throw {
    const r = this.rng, q = super.choose(m, b), x = m.a[1 - this.side].x, kind = r.pick({ drive: 0.5, curve: 0.27, skim: 0.09, lob: 0.09, smash: 0.05 });
    const side = Math.abs(x) > 0.5 && r.chance(0.65) ? -Math.sign(x) : r.chance(0.5) ? 1 : -1, wide = r.chance(0.7);
    q.kind = kind; q.ax = wide ? side * r.between(3, 4.3) : r.between(-1.4, 1.4); q.go = r.between(0.02, 0.35);
    if (kind === 'lob') q.az = -r.between(7, 9); else if (kind === 'smash') q.az = -r.between(3, 5); return q;
  }
}
