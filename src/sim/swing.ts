import { inAir, isSliding, type Athlete, type Swing } from './athlete.ts';
import { ahead, right } from './court.ts';
import type { Ball, Kind } from './ball.ts';
import { BODY, CATCH, COURT, SWING, THROW, radius, turnTime } from './tune.ts';

const TURN = Math.PI * 2;

/** Where the ball is, seen by the athlete: how far in front, how far to the right. */
export function seen(a: Athlete, b: { x: number; z: number }) {
  return { front: (b.z - a.z) * ahead(a.side), side: (b.x - a.x) * right(a.side) };
}

/** Can the mitts get to it now, if they are free? */
export function inReach(a: Athlete, b: Ball): boolean {
  const { front, side } = seen(a, b), r = radius(b.value);
  if (front > BODY.r + r + 0.02 || front < -CATCH.behind || Math.abs(side) > r + (isSliding(a) ? CATCH.slideReach : CATCH.reach)) return false;
  return highEnough(a, b);
}

/** A standing catch needs air under the ball, a slide gets everything low, a jump everything high. */
export function highEnough(a: Athlete, b: Ball): boolean {
  if (isSliding(a)) return b.y <= CATCH.slideHigh;
  if (inAir(a)) return b.y - radius(b.value) >= a.y + 0.05 && b.y <= a.y + CATCH.high + 0.1;
  return b.y - radius(b.value) >= CATCH.low && b.y <= CATCH.high;
}

/** Does the ball strike the body on its way from where it was a step ago? */
export function strikes(a: Athlete, b: Ball, dt: number): boolean {
  const r = radius(b.value) * 0.9, tall = isSliding(a) ? BODY.low : BODY.tall;
  if (b.y - r > a.y + tall || b.y + r < a.y) return false;
  // Arms that reached for it make you wider, not deeper.
  const wide = a.hands === 'reach' || a.hands === 'locked' ? (r + BODY.r) / (r + BODY.arms) : 1;
  const x1 = (b.x - a.x) * wide, z1 = b.z - a.z, dx = (b.vx - a.vx) * wide * dt, dz = (b.vz - a.vz) * dt;
  const q = dx * dx + dz * dz, u = q > 1e-9 ? Math.min(Math.max((x1 * dx + z1 * dz) / q, 0), 1) : 0; // back along the way
  return Math.hypot(x1 - dx * u, z1 - dz * u) <= r + BODY.r;
}

/** How long a press may come after the ball arrived. */
export const lateFor = (a: Athlete) => (isSliding(a) ? CATCH.slip : CATCH.late);

/** The swing after a catch, from the place where the ball was caught. */
export function newSwing(a: Athlete, b: Ball, perfect: boolean, slip: boolean): Swing {
  const { front, side } = seen(a, b);
  const way = Math.abs(side) > 0.04 ? (Math.sign(side) as 1 | -1) : a.vx * right(a.side) < -0.5 ? -1 : 1;
  return { angle: perfect ? Math.atan2(Math.abs(side), front) : 0, way, passes: 0, sincePass: 9, gone: -1, perfect, slip, serve: false };
}

/** Seconds one full turn takes right now. */
export const turnOf = (s: Swing, value: number) => turnTime(value) * (s.slip && s.passes === 0 ? SWING.slip : 1);

/** Turns the ball. Tells when it comes past the front. */
export function turn(s: Swing, value: number, dt: number): boolean {
  s.angle += (TURN / turnOf(s, value)) * dt; s.sincePass += dt;
  if (s.gone >= 0) s.gone += dt;
  if (s.angle < TURN) return false;
  s.angle -= TURN; s.passes++; s.sincePass = 0;
  return true;
}

/** How far from the body the ball swings, and how high. */
export const orbit = (value: number) => 0.4 + radius(value) * 0.87;
/** How far from the middle you can stand and still swing it between the walls. */
export const elbow = (value: number) => COURT.wide - orbit(value) - radius(value) - 0.02;
export function orbitHeight(a: Athlete, value: number): number {
  const r = radius(value);
  if (isSliding(a)) return Math.max(0.42, r + 0.08);
  return a.y + (inAir(a) ? 1.15 : 1);
}

/** The ball does what your body is doing. */
export function kindOf(a: Athlete): Kind {
  if (inAir(a)) return a.vy > 0 ? 'lob' : 'smash';
  if (isSliding(a)) return 'skim';
  return Math.abs(a.vx) > THROW.curveFrom ? 'curve' : 'drive';
}
