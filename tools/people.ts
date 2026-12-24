// Test players that stand for people. They run where the circle is and hold the button early, as people do; what they differ in is where they throw.
//   node tools/people.ts [MATCHES] [RIVAL]     How often they win, from "always next to the barriers" to "a bit of everything".
import { Rival, type Throw } from '../src/ai/rival.ts';
import { STYLES, type RivalName, type Style } from '../src/ai/styles.ts';
import type { Ball, Power } from '../src/sim/ball.ts';
import { Match } from '../src/sim/match.ts';
import { Rng } from '../src/sim/rng.ts';

/** Somebody who has understood the game: sees the circle after 0.28 s, seldom drops anything, slides now and then. */
export const GOOD: Style = { see: 0.28, hand: 0.05, early: 0.2, fumble: 0.03, legs: 1, dive: 0.25, turns: [0.85, 0.15, 0], body: { drive: 1, curve: 0, skim: 0, lob: 0, smash: 0 }, depth: 5.5, slip: 0, letGo: 0.1, attack: 1, pack: [0.4, 0.3, 0.3], wit: 0 };

/** The same person with slower eyes, who seldom slides. */
export const SLOW: Style = { ...GOOD, see: 0.36, fumble: 0.06, legs: 0.95, dive: 0.1 };

/** Next to a barrier, on the side where the other one is not. */
function beside(q: Throw, x: number, r: Rng): Throw {
  q.ax = (x > 0.4 ? -1 : x < -0.4 ? 1 : r.chance(0.5) ? 1 : -1) * r.between(3.7, 4.3); q.go = r.between(0.02, 0.35); return q;
}
/** Every third of the court, every kind of throw, but with an eye on where the other one stands. */
function mixed(q: Throw, x: number, r: Rng): Throw {
  const kind = r.pick({ drive: 0.5, curve: 0.27, skim: 0.09, lob: 0.09, smash: 0.05 }), side = Math.abs(x) > 0.5 && r.chance(0.65) ? -Math.sign(x) : r.chance(0.5) ? 1 : -1, wide = r.chance(0.7);
  q.kind = kind; q.ax = wide ? side * r.between(3, 4.3) : r.between(-1.4, 1.4); q.go = r.between(0.02, 0.35);
  if (kind === 'lob') q.az = -r.between(7, 9); else if (kind === 'smash') q.az = -r.between(3, 5); return q;
}

/** Always next to the barriers. The first person who could aim played like this, and won 15:2, 15:0, 15:2. */
export class Barrier extends Rival {
  protected override choose(m: Match, b: Ball): Throw { return beside(super.choose(m, b), m.a[1 - this.side].x, this.rng); }
}
/** A bit of everything. */
export class Mixer extends Rival {
  protected override choose(m: Match, b: Ball): Throw { return mixed(super.choose(m, b), m.a[1 - this.side].x, this.rng); }
}
/** Likes the barriers, and now and then remembers that there is more: this share of the throws goes next to them. */
export class Partly extends Rival {
  share = 0.5;
  protected override choose(m: Match, b: Ball): Throw { const q = super.choose(m, b), x = m.a[1 - this.side].x, r = this.rng; return r.chance(this.share) ? beside(q, x, r) : mixed(q, x, r); }
}

/** The special snowball you have by the time you meet them. */
const CARRY: Record<RivalName, Power[]> = { bruno: [], sanna: [], pim: ['time'], magnus: ['echo'], oda: ['crystal'] };
/** Wins, points and catches a rally of a person against a rival. */
export function odds(who: RivalName, person: (seed: number) => Rival, matches: number) {
  let wins = 0, mine = 0, theirs = 0, catches = 0, rallies = 0;
  for (let k = 0; k < matches; k++) {
    const m = new Match({ first: (k % 2) as 0 | 1, target: who === 'oda' ? 11 : 15 }), a = person(1 + k * 2), style: Style = STYLES[who], z = new Rival(1, style, 778 + k * 2); m.powers = [CARRY[who], style.powers ?? []];
    while (m.phase !== 'over' && m.t < 900) { m.step(a.input(m), z.input(m)); for (const e of m.events) { if (e.t === 'catch') catches++; if (e.t === 'point') rallies++; } }
    wins += +(m.score[0] > m.score[1]); mine += m.score[0]; theirs += m.score[1];
  }
  return { wins: wins / matches, mine: mine / matches, theirs: theirs / matches, catches: catches / rallies };
}

if (process.argv[1]?.replaceAll('\\', '/').endsWith('tools/people.ts')) {
  const [, , n = '200', only] = process.argv, partly = (share: number) => (seed: number) => { const p = new Partly(0, GOOD, seed); p.share = share; return p; };
  for (const who of only ? [only as RivalName] : (Object.keys(STYLES) as RivalName[])) console.log(who.padEnd(7), [1, 0.9, 0.7, 0.5, 0].map((s) => { const o = odds(who, partly(s), +n); return `${s * 100} % barriers: ${Math.round(o.wins * 100)} % (${o.mine.toFixed(1)}:${o.theirs.toFixed(1)}, ${o.catches.toFixed(1)} catches)`; }).join(' | '));
}
