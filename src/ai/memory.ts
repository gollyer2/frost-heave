import { clamp } from '../sim/court.ts';

/** A third of the court: next to one barrier, the middle, next to the other. */
export type Third = -1 | 0 | 1;
export const third = (x: number): Third => (x < -1.5 ? -1 : x > 1.5 ? 1 : 0);

/** Guesses about where the next ball goes: always the same third, the same as last time, the other side, where I am not, or straight at me. */
type Bet = 'left' | 'middle' | 'right' | 'again' | 'across' | 'open' | 'me';
/** Half a step to the side of me still counts as at me. */
const BESIDE = 1.3;
export interface Guess { to: Third; sure: number; bet: Bet }
/** What such a guess is worth by pure chance, and how much one throw changes that. */
const START: Record<Bet, number> = { left: 0.33, middle: 0.33, right: 0.33, again: 0.33, across: 0.35, open: 0.4, me: 0.3 }, QUICK = 0.3, SLOW = 0.15;

/**
 * What somebody remembers of the other one's throws, and what that makes them expect. It only knows where balls went
 * that have already been thrown, as anybody on the other side of the line does. Whatever was right lately is believed.
 */
export class Memory {
  private faith = { ...START };
  private last: Third = 0;
  /** How much of late has gone next to a barrier, on whichever side. Two in three is nothing special. */
  private rim = 0.6;

  private says(bet: Bet, mine: number): Third | null {
    if (bet === 'left') return -1; if (bet === 'right') return 1; if (bet === 'middle') return 0;
    if (bet === 'me') return third(mine); if (bet === 'again') return this.last; if (bet === 'across') return this.last ? (-this.last as Third) : null;
    return Math.abs(mine) < 0.35 ? null : mine > 0 ? -1 : 1;
  }

  /** A ball went to x while I stood at `mine`. */
  saw(x: number, mine: number): void {
    const to = third(x);
    for (const bet of Object.keys(this.faith) as Bet[]) { const s = this.says(bet, mine); if (s !== null) this.faith[bet] += QUICK * ((this.fits({ to: s, bet }, x, mine) ? 1 : 0) - this.faith[bet]); }
    this.rim += SLOW * ((to ? 1 : 0) - this.rim); this.last = to;
  }

  /** Was that guess right about a ball that goes to x while I stand at `mine`? */
  fits(g: { to: Third; bet: Bet }, x: number, mine: number): boolean { return g.bet === 'me' ? Math.abs(x - mine) < BESIDE : g.to === third(x); }

  /** How sure it is that the next one goes next to a barrier, whichever: 0 no idea, 1 certain. */
  get edge(): number { return clamp((this.rim - 0.72) / 0.2, 0, 1); }

  /** How sure it is that they throw into whatever gap I leave. */
  get open(): number { return clamp((this.faith.open - 0.55) / 0.35, 0, 1); }

  /** Where the next one goes if I stand at `mine`, and how sure that is: 0 no idea, 1 certain. */
  next(mine: number): Guess {
    let best: Bet = 'middle', most = -1;
    for (const bet of Object.keys(this.faith) as Bet[]) if (this.says(bet, mine) !== null && this.faith[bet] > most + 1e-9) { most = this.faith[bet]; best = bet; }
    return { to: this.says(best, mine)!, sure: clamp((most - 0.55) / 0.35, 0, 1), bet: best };
  }
}
