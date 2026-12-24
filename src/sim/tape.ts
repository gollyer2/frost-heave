import type { Input } from './athlete.ts';
import type { Side } from './court.ts';
import type { Match } from './match.ts';

/** One exchange: the match as it stood when somebody got the ball, every press of both since then, and when it was thrown and when it ended, in steps. */
export interface Reel { /** Which exchange of the match it is. */ n: number; by: Side; from: Match; presses: [Input, Input][]; thrown: number; struck: number }

/** Remembers the last two exchanges, so that the end of a match can be seen once more. */
export class Tape {
  private reels: Reel[] = [];
  /** How many exchanges there have been. */
  n = 0;

  /** After every step of the match, with what was pressed in it. */
  take(m: Match, i0: Input, i1: Input): void {
    const both: [Input, Input] = [{ ...i0 }, { ...i1 }]; for (const r of this.reels) r.presses.push(both);
    for (const e of m.events) {
      if (e.t === 'catch' || e.t === 'pack') this.reels = [...this.reels.slice(-1), { n: ++this.n, by: e.side, from: m.copy(), presses: [], thrown: -1, struck: -1 }];
      else if (e.t === 'throw') { for (const r of this.reels) if (r.by === e.side && r.thrown < 0) r.thrown = r.presses.length; }
      else if (e.t === 'point') for (const r of this.reels) if (r.struck < 0) r.struck = r.presses.length;
    }
  }

  /** The exchange that ended with the last point, from the moment its thrower had the ball. */
  last(): Reel | null { return this.reels.findLast((r) => r.thrown > 0 && r.struck > r.thrown) ?? null; }
}
