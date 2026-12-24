import { inAir, isSliding, type Athlete, type Input, type Swing } from './athlete.ts';
import { ahead, right } from './court.ts';
import type { Ball, Kind } from './ball.ts';
import { BODY, CATCH, COURT, SWING, THROW, radius, speedOf, turnTime } from './tune.ts';

const TURN = Math.PI * 2;

/** Where the ball is, seen by the athlete: how far in front, how far to the right. */
export function seen(a: Athlete, b: { x: number; z: number }) {
  return { front: (b.z - a.z) * ahead(a.side), side: (b.x - a.x) * right(a.side) };
}

/** Can the mitts get to it now, if they are free? */
export function inReach(a: Athlete, b: Ball): boolean {
  const { front, side } = seen(a, b), r = radius(b.value);
  if (b.wait > 0) return Math.hypot(front, side) <= r + armTo(a, b.y, r); // it hangs there: mitts reach as far to the front as to the side
  return front <= BODY.r + r + 0.02 && front >= -CATCH.behind && Math.abs(side) <= r + armTo(a, b.y, r);
}

/** How far to the side the mitts get to a ball at this height, below 0 if not at all: a slide gets everything low, a jump everything high. */
export function armTo(a: Athlete, y: number, r: number): number {
  if (isSliding(a)) return y <= CATCH.slideHigh ? CATCH.slideReach : -9;
  if (inAir(a)) return y - r >= a.y + 0.05 && y <= a.y + CATCH.high + 0.1 ? CATCH.reach : -9;
  return armAt(y, r);
}
/** The same for whoever just stands there. */
export const armAt = (y: number, r: number): number => (y > CATCH.high ? -9 : y - r >= CATCH.low ? CATCH.reach : CATCH.stoop);

/** Does the ball strike the body on its way from where it was a step ago? */
export function strikes(a: Athlete, b: Ball, dt: number): boolean {
  const r = radius(b.value) * 0.9, tall = isSliding(a) ? BODY.low : BODY.tall;
  if (b.y - r > a.y + tall || b.y + r < a.y) return false;
  const x1 = b.x - a.x, z1 = b.z - a.z, dx = (b.vx - a.vx) * dt, dz = (b.vz - a.vz) * dt;
  const q = dx * dx + dz * dz, u = q > 1e-9 ? Math.min(Math.max((x1 * dx + z1 * dz) / q, 0), 1) : 0; // back along the way
  return Math.hypot(x1 - dx * u, z1 - dz * u) <= r + BODY.r;
}

/** The swing after a catch, from the place where the ball was caught. */
export function newSwing(a: Athlete, b: Ball, perfect: boolean, slip: boolean): Swing {
  const { front, side } = seen(a, b);
  const way = Math.abs(side) > 0.04 ? (Math.sign(side) as 1 | -1) : a.vx * right(a.side) < -0.5 ? -1 : 1;
  return { angle: perfect ? Math.atan2(Math.abs(side), front) : 0, way, passes: 0, sincePass: 9, sent: null, perfect, slip, serve: false };
}

/** Seconds one full turn takes right now. */
export const turnOf = (s: Swing, value: number) => turnTime(value) * (s.slip && s.passes === 0 ? SWING.slip : 1);

/** Turns the ball. Tells when it comes past the front. */
export function turn(s: Swing, value: number, dt: number): boolean {
  s.angle += (TURN / turnOf(s, value)) * dt; s.sincePass += dt;
  if (s.angle < TURN) return false;
  s.angle -= TURN; s.passes++; s.sincePass = 0;
  return true;
}

/** The button is up: what the body does and where it points right now is the throw. */
export function letGo(a: Athlete, s: Swing, value: number, i: Input): void {
  const back = s.angle <= Math.PI, left = back ? s.angle : TURN - s.angle, soon = ((TURN - s.angle) / TURN) * turnOf(s, value);
  s.sent = { kind: kindOf(a), ax: i.ax, az: i.az, lean: a.lean, turns: s.passes + s.angle / TURN, clean: !s.serve && ((s.passes > 0 && s.sincePass <= SWING.clean + 1e-9) || soon <= SWING.clean + 1e-9), from: s.angle, back, T: SWING.snap + (SWING.snapMore * left) / Math.PI, t: 0 };
}

/** How fast a ball leaves after this many times round the body. */
export const speedFor = (s: Swing, value: number, turns: number, clean: boolean) => Math.min(speedOf(value) * (s.perfect ? THROW.perfect : 1) * (clean ? THROW.clean : 1) * (1 + THROW.turn * Math.min(turns, THROW.most)), THROW.top);

/** After letting go the ball snaps to the front, the short way. True when it is there. */
export function snap(s: Swing, dt: number): boolean {
  const q = s.sent!; q.t += dt; const u = Math.min(1, q.t / q.T);
  s.angle = q.from + ((q.back ? 0 : TURN) - q.from) * u * u * (3 - 2 * u); return u >= 1;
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

/** The ball does what your body is doing: leaning, sliding, going up or coming down. Running changes nothing. */
export function kindOf(a: Athlete): Kind {
  if (inAir(a)) return a.vy > 0 ? 'lob' : 'smash';
  return isSliding(a) ? 'skim' : a.lean ? 'curve' : 'drive';
}
