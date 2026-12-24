import { noInput, type Input } from '../sim/athlete.ts';
import type { Ball, Kind } from '../sim/ball.ts';
import { ahead, clamp, other } from '../sim/court.ts';
import type { Match } from '../sim/match.ts';
import { COURT } from '../sim/tune.ts';
import { Coach } from './coach.ts';
import type { Throw } from './rival.ts';

/** Oda, the morning after: goes to her place and lets the ball come. */
export class Still {
  side: 0 | 1 = 1;
  input(m: Match): Input {
    const a = m.a[this.side], i = noInput(this.side), dx = -a.x, dz = ahead(this.side) * -6.6 - a.z; if (a.hands !== 'free') return i;
    if (Math.abs(dx) > 0.12) i.mx = clamp(dx * 1.6, -1, 1); if (Math.abs(dz) > 0.12) i.mz = clamp(dz * 1.6, -1, 1);
    return i;
  }
}

/** What she may throw once the rally is this long. */
const FROM: [number, Kind][] = [[0, 'drive'], [4, 'curve'], [9, 'skim'], [14, 'lob'], [20, 'smash']];

/** Oda, who wants to know how big the two of you can make it: gets everything, and asks a little more of you every time. */
export class Partner extends Coach {
  /** Catches in a row. */
  n = 0;
  constructor(seed = 1) { super(1, seed); this.drill = { gives: { kind: 'drive', value: 1 } }; }
  protected override choose(m: Match, b: Ball): Throw {
    const all = FROM.filter((q) => q[0] <= this.n).map((q) => q[1]), kind = this.rng.next() < 0.3 ? 'drive' : all[Math.floor(this.rng.next() * all.length)], g = this.drill.gives!;
    g.kind = kind; g.spread = Math.min(3.4, 0.4 + this.n * 0.12); const t = super.choose(m, b), you = m.a[other(this.side)];
    // Never further than you can get.
    t.ax = clamp(t.ax, Math.max(-COURT.wide + 0.6, you.x - 3.2), Math.min(COURT.wide - 0.6, you.x + 3.2)); return t;
  }
}
