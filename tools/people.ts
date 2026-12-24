// Test players that stand for people. They run where the circle is and hold the button early, as people do; what they differ in is where they throw.
//   node tools/people.ts [MATCHES] [LEVELS] [RIVAL]     How often they win on every level: with a bit of everything, always with three turns, always with three turns next to the barriers.
import { Rival, type Throw } from '../src/ai/rival.ts';
import { atLevel, LEVELS, STYLES, type Level, type RivalName, type Style } from '../src/ai/styles.ts';
import type { Ball, Kind, Power } from '../src/sim/ball.ts';
import { Match } from '../src/sim/match.ts';
import { Rng } from '../src/sim/rng.ts';

/** Somebody who has understood the game: sees the circle after 0.28 s, seldom drops anything, slides now and then. */
export const GOOD: Style = { see: 0.28, hand: 0.05, early: 0.2, fumble: 0.03, legs: 1, dive: 0.25, turns: [0.85, 0.15, 0], body: { drive: 1, curve: 0, skim: 0, lob: 0, smash: 0 }, depth: 5.5, slip: 0, letGo: 0.1, attack: 1, pack: [0.4, 0.3, 0.3], wit: 0, craft: 0.8 };

/** The same person with slower eyes, who seldom slides. */
export const SLOW: Style = { ...GOOD, see: 0.36, fumble: 0.06, legs: 0.95, dive: 0.1, craft: 0.5 };

/** Somebody who has played a lot: sees the circle after 0.22 s, drops one ball in a hundred, slides whenever it helps. */
export const SHARP: Style = { ...GOOD, see: 0.22, hand: 0.045, early: 0.14, fumble: 0.012, dive: 0.5, letGo: 0.05, craft: 1 };

/** As good as anybody can be: quicker eyes than nearly all people have, and nothing ever slips away. */
export const BEST: Style = { ...SHARP, see: 0.18, hand: 0.03, early: 0.05, fumble: 0, dive: 0.9, letGo: 0.03 };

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
  protected override shown = true;
  protected override choose(m: Match, b: Ball): Throw { return beside(super.choose(m, b), m.a[1 - this.side].x, this.rng); }
}
/** A bit of everything. */
export class Mixer extends Rival {
  protected override shown = true;
  protected override choose(m: Match, b: Ball): Throw { const q = super.choose(m, b), x = m.a[1 - this.side].x; return this.special ? beside(q, x, this.rng) : mixed(q, x, this.rng); }
}
/** Likes the barriers, and now and then remembers that there is more: this share of the throws goes next to them. */
export class Partly extends Rival {
  protected override shown = true;
  share = 0.5;
  protected override choose(m: Match, b: Ball): Throw { const q = super.choose(m, b), x = m.a[1 - this.side].x, r = this.rng; return r.chance(this.share) ? beside(q, x, r) : mixed(q, x, r); }
}

/** Three turns round the body, every time: the fastest ball there is. */
export class Spin extends Mixer { protected override choose(m: Match, b: Ball): Throw { const q = super.choose(m, b); q.turn = 3; return q; } }
/** The same, and always next to the barriers. */
export class SpinBarrier extends Barrier { protected override choose(m: Match, b: Ball): Throw { const q = super.choose(m, b); q.turn = 3; return q; } }

/** One single trick, every time: this kind of throw, at this target, after so many turns. */
export class Trick extends Mixer {
  kind: Kind = 'drive'; at: 'gap' | 'body' | 'right' | 'swap' = 'gap'; turns = 1; private last = 1;
  protected override choose(m: Match, b: Ball): Throw {
    const q = super.choose(m, b), x = m.a[1 - this.side].x, r = this.rng, far = r.between(3.7, 4.3); this.last = -this.last; q.kind = this.kind; q.turn = this.turns; q.go = r.between(0.02, 0.35);
    q.ax = this.at === 'body' ? x : this.at === 'right' ? far : this.at === 'swap' ? this.last * far : (x > 0.4 ? -1 : x < -0.4 ? 1 : r.chance(0.5) ? 1 : -1) * far; if (this.kind === 'lob') q.az = -r.between(7, 9); if (this.kind === 'smash') q.az = -r.between(3, 5); return q;
  }
}
export const trick = (style: Style, kind: Kind, at: Trick['at'], turns: number) => (seed: number) => { const t = new Trick(0, style, seed); t.kind = kind; t.at = at; t.turns = turns; return t; };

/** The special snowballs you have by the time you meet them: Oda's, and those you have won. */
export const CARRY: Record<RivalName, Power[]> = { bruno: ['avalanche'], sanna: ['avalanche'], pim: ['avalanche', 'time'], magnus: ['avalanche', 'time', 'echo'], oda: ['avalanche', 'time', 'echo', 'crystal'] };
/** Wins, points and catches a rally of a person against a rival on such a day. */
export function odds(who: RivalName, person: (seed: number) => Rival, matches: number, level: Level = 1) {
  let wins = 0, mine = 0, theirs = 0, catches = 0, rallies = 0; const style = atLevel(STYLES[who], level);
  for (let k = 0; k < matches; k++) {
    const m = new Match({ first: (k % 2) as 0 | 1, target: who === 'oda' ? 11 : 15 }), a = person(1 + k * 2), z = new Rival(1, style, 778 + k * 2); m.powers = [CARRY[who], style.powers ?? []];
    while (m.phase !== 'over' && m.t < 900) { m.step(a.input(m), z.input(m)); for (const e of m.events) { if (e.t === 'catch') catches++; if (e.t === 'point') rallies++; } }
    wins += +(m.score[0] > m.score[1]); mine += m.score[0]; theirs += m.score[1];
  }
  return { wins: wins / matches, mine: mine / matches, theirs: theirs / matches, catches: catches / rallies };
}

if (process.argv[1]?.replaceAll('\\', '/').endsWith('tools/people.ts')) {
  const [, , n = '100', levels = '0,1,2,3,4', only] = process.argv, KINDS = [Mixer, Spin, SpinBarrier];
  for (const l of levels.split(',').map(Number) as Level[]) for (const who of only ? [only as RivalName] : (Object.keys(STYLES) as RivalName[])) console.log(LEVELS[l].padEnd(16), who.padEnd(7), Object.entries({ slow: SLOW, good: GOOD, sharp: SHARP, best: BEST }).map(([name, p]) => `${name} ${KINDS.map((K) => Math.round(odds(who, (seed) => new K(0, p, seed), +n, l).wins * 100)).join('/')} %`).join(' | '));
}
