import { BACK, inAir, isSliding, slideWay, type Athlete } from './athlete.ts';
import type { Ball } from './ball.ts';
import { ahead } from './court.ts';
import type { Spot } from './forecast.ts';
import { BODY, CATCH, COURT, DT, RUN, radius } from './tune.ts';

/** Where to stand for a ball that is on its way, and when it is there. */
export interface Meet {
  /** The place, as near to you as it gets. */
  x: number; z: number;
  /** How high the ball is there. */
  y: number;
  /** Seconds until the ball is there, below 0 once it is. */
  eta: number;
  /** How far beside that place your mitts still get to its skin, without a slide. */
  reach: number;
}

/** `way` is the whole way of the ball, `i` where on it the ball is now. Null when it cannot be caught standing any more. */
export function meet(a: Athlete, b: Ball, way: Spot[], i: number): Meet | null {
  const f = ahead(a.side), r = radius(b.value), arm = (y: number) => (y > CATCH.high ? -1 : y - r >= CATCH.low ? CATCH.reach : CATCH.stoop);
  if (b.since >= 0 && b.wait <= 0) return { x: b.x, y: b.y, z: a.z, eta: -b.since, reach: Math.max(arm(b.y), CATCH.stoop) };
  // A crystal goes there and back: the first of its ways that still leads past you is the one that matters.
  let best: Meet | null = null, least = 1e9, at = i, start = i; const gone = () => at === start && least > 0.25;
  for (let k = i; k < way.length; k++) {
    if (k > i && way[k].vz * way[k - 1].vz < 0) { if (best && !gone()) return best; best = null; least = 1e9; start = k; }
    // From the front it is in reach before the chest, from behind an arm's length behind the back.
    const w = way[k], z = w.z + f * (w.vz * f > 0 ? CATCH.behind : -(BODY.r + r + 0.02)), deep = -z * f, reach = arm(w.y);
    if (reach < 0 || deep < COURT.line - 0.03 || deep > COURT.half - BACK + 0.03) continue;
    const d = Math.abs(z - a.z); if (d < least - 1e-6) { least = d; at = k; best = { x: w.x, y: w.y, z, eta: (k - i) * DT, reach }; }
  }
  return best && gone() ? null : best;
}

/** What it takes you to see the dashed circle. */
const WAKE = 0.12;

/** A moment more, and it is too late to run there. Whoever slides, with open mitts, still gets it. */
export function dash(a: Athlete, b: Ball, at: Meet): boolean {
  if ((a.hands !== 'free' && a.hands !== 'reach') || inAir(a) || isSliding(a) || a.slideWait > 0 || at.y > CATCH.slideHigh - 0.05) return false;
  // From a standing start the first moment is lost to running; a ball that is just past may still be caught.
  const r = radius(b.value), d = Math.abs(at.x - a.x), t = Math.max(0, at.eta) + CATCH.late * 0.6;
  return d > RUN.side * Math.max(0, t - 0.06 - WAKE) + at.reach + r && d < slideWay(t) + CATCH.slideReach + r - 0.1;
}
