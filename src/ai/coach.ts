import type { Input } from '../sim/athlete.ts';
import { noInput } from '../sim/athlete.ts';
import { type Ball, type Kind, type Power } from '../sim/ball.ts';
import { ahead, clamp, other, type Side } from '../sim/court.ts';
import { forecast } from '../sim/forecast.ts';
import type { Match } from '../sim/match.ts';
import { BODY, CATCH, COURT, POWER, radius } from '../sim/tune.ts';
import { Rival, type Throw } from './rival.ts';
import { STYLES } from './styles.ts';

/** One throw that a lesson asks for. beside: metres to your side, 0 straight at you. */
export interface Gift { kind: Kind; value: number; power?: Power; turn?: number; beside?: number; /** The second half of a special goes this far to one side of you. */ then?: number; /** That far to your other side if there is no room on this one. */ away?: boolean; /** Somewhere within this many metres of you. */ spread?: number }
export interface Drill {
  /** What the coach throws, or nothing at all. */
  gives: Gift | null;
  /** What the coach does with your throws: get every one, only what comes close, or none. */
  takes?: boolean | 'near';
}

/** Oda, or a rival who shows you something before the match: sure hands, and throws what the lesson asks for. */
export class Coach extends Rival {
  drill: Drill = { gives: null };
  /** Stands still and waits, for example while you read. */
  rest = false;
  private from = -1;

  constructor(side: Side, seed = 1) { super(side, { ...STYLES.oda, see: 0.1, hand: 0.008, fumble: 0, legs: 1, dive: 1, turns: [1, 0, 0], letGo: 0.004, slip: 0, wit: 0, powers: undefined, craft: 1 }, seed); }

  override input(m: Match): Input {
    const s = this.side, a = m.a[s], { gives, takes = true } = this.drill;
    if (m.phase !== 'serve') this.from = -1; else if (this.from < 0) this.from = m.t;
    if (m.phase === 'serve' && gives && !this.rest && m.t - this.from > 0.75 && m.a.every((q) => q.hands === 'free') && Math.abs(a.x) < 2.5) m.give(s, gives.value, gives.power);
    const i = super.input(m);
    // The lesson is about a special ball, so every ball becomes one.
    if (gives?.power) { const b = m.held(s); m.powers[s] = [gives.power]; if (b && !b.power && a.hands === 'hold') { a.charge = POWER.need; i.special = true; } }
    // Without a throw to show the coach does not serve either.
    if (m.phase === 'serve' && a.hands === 'free') { const quiet = { ...noInput(s), mx: i.mx, mz: i.mz }; this.free(); return quiet; }
    if (a.hands === 'free' || a.hands === 'reach') {
      const b = m.balls.find((q) => q.by !== s && (q.state === 'fly' || q.state === 'stuck'));
      if (b && (!takes || (takes === 'near' && !this.near(m, b)))) { this.free(); return noInput(s); }
    }
    return i;
  }

  private near(m: Match, b: Ball) {
    const a = m.a[this.side], f = ahead(this.side), at = forecast(b).find((q) => (q.z - a.z) * f <= BODY.r + radius(b.value));
    return !!at && Math.abs(at.x - a.x) < radius(b.value) + CATCH.reach - 0.1;
  }

  protected override onto(first: number, from: number): number { const then = this.drill.gives?.then; return then ? clamp(from + then * (from > 0.3 ? -1 : 1), -COURT.wide + 0.6, COURT.wide - 0.6) : first; }

  protected override choose(m: Match, b: Ball): Throw {
    const g = this.drill.gives, you = m.a[other(this.side)], me = m.a[this.side], f = ahead(this.side), kind = g?.kind ?? 'drive', deep = -you.z * -f;
    const ax = clamp(you.x + (g?.beside ?? 0) * (g?.away && you.x > 2 ? -1 : 1) + (this.rng.next() * 2 - 1) * (g?.spread ?? 0), -COURT.wide + 0.5, COURT.wide - 0.5), az = f * (kind === 'lob' ? clamp(deep + 0.9, 4, 9) : kind === 'smash' ? clamp(deep - 1.7, 1.8, 8) : clamp(deep, 3, 9));
    void b; return { kind, turn: g?.turn ?? 1, ax, az, go: 0, run: me.x > 0 ? -1 : 1 };
  }
}
