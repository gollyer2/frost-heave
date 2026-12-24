import { BACK, inAir, isSliding, slideWay, type Athlete } from './athlete.ts';
import { stopOf, type Ball } from './ball.ts';
import { ahead } from './court.ts';
import { forecast, type Spot } from './forecast.ts';
import { armAt } from './swing.ts';
import { BODY, CATCH, COURT, DT, RUN, radius } from './tune.ts';

/** Where to stand for a ball that is on its way, and when it is there. */
export interface Meet {
  /** The place, as near to you as it gets. */
  x: number; z: number;
  /** How high the ball is there. */
  y: number;
  /** Seconds until the ball is there, below 0 once it is. */
  eta: number;
  /** How far beside that place your mitts still get to its skin, without a slide, and how big the ball is there. */
  reach: number; r: number;
}

/** `way` is the whole way of the ball, `i` where on it the ball is now. Null when it cannot be caught standing any more, and for ice that comes from behind. */
export function meet(a: Athlete, b: Ball, way: Spot[], i: number): Meet | null {
  if (b.banks) return null;
  const f = ahead(a.side), now = radius(b.value);
  if (b.since >= 0 && b.wait <= 0) return { x: b.x, y: b.y, z: a.z, eta: -b.since, reach: Math.max(armAt(b.y, now), CATCH.stoop), r: now };
  let best: Meet | null = null, least = 1e9, at = i;
  for (let k = i; k < way.length; k++) {
    // It is in reach a little before it gets to the chest.
    const w = way[k], z = w.z - f * (BODY.r + w.r + 0.02), deep = -z * f, reach = armAt(w.y, w.r);
    if (reach < 0 || deep < COURT.line - 0.03 || deep > COURT.half - BACK + 0.03) continue;
    const d = Math.abs(z - a.z); if (d < least - 1e-6) { least = d; at = k; best = { x: w.x, y: w.y, z, eta: (k - i) * DT, reach, r: w.r }; }
  }
  return at === i && least > 0.25 ? null : best;
}

/** Where a Time Snowball hangs, or will hang; how near to its middle you have to stand to take it out of the air; and where on its way that is. */
export interface Hang { x: number; y: number; z: number; r: number; reach: number; at: number }
/** Null for every other ball, and for one that hangs above everybody. */
export function hangs(b: Ball, way = forecast(b), i = 0): Hang | null {
  if (b.power !== 'time' || b.rush !== 1 || b.state !== 'fly') return null;
  const at = b.wait > 0 ? i : way.findIndex((p, k) => k >= i && p.z * b.dir >= stopOf(b) - 1e-6), w = way[at], arm = w ? armAt(w.y, w.r) : -1;
  return arm < 0 ? null : { x: w.x, y: w.y, z: w.z, r: w.r, reach: arm + w.r, at };
}

/** What it takes you to see the dashed circle. */
const WAKE = 0.12;

/** A moment more, and it is too late to run there. Whoever slides, with open mitts, still gets it. */
export function dash(a: Athlete, b: Ball, at: Meet): boolean {
  if ((a.hands !== 'free' && a.hands !== 'reach') || inAir(a) || isSliding(a) || a.slideWait > 0 || at.y > CATCH.slideHigh - 0.05) return false;
  // From a standing start the first moment is lost to running; a ball that is just past may still be caught.
  const r = at.r, d = Math.abs(at.x - a.x), t = Math.max(0, at.eta) + CATCH.late * 0.6;
  return d > RUN.side * Math.max(0, t - 0.06 - WAKE) + at.reach + r && d < slideWay(t) + CATCH.slideReach + r - 0.1;
}
