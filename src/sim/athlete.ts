import { ahead, clamp, type Side } from './court.ts';
import { BODY, COURT, JUMP, PUSH, RUN, SLIDE } from './tune.ts';

export interface Input {
  /** Running, along the axes of the court. */
  mx: number; mz: number;
  /** The place on the snow you point at. */
  ax: number; az: number;
  down: boolean; press: boolean; release: boolean;
  slide: boolean; jump: boolean; special: boolean;
}

export const noInput = (s: Side): Input => ({ mx: 0, mz: 0, ax: 0, az: s === 0 ? -6 : 6, down: false, press: false, release: false, slide: false, jump: false, special: false });

export interface Swing {
  /** Turned since the ball was in front, in radians. A new pass every full turn. */
  angle: number;
  /** +1 round to the athlete's right, -1 to the left. */
  way: 1 | -1;
  passes: number;
  sincePass: number;
  /** Seconds since letting go, below 0 while the button is held. */
  gone: number;
  perfect: boolean;
  slip: boolean;
  serve: boolean;
}

export interface Athlete {
  side: Side;
  x: number; y: number; z: number;
  vx: number; vy: number; vz: number;
  /** Seconds the slide has lasted, below 0 when not sliding. */
  slide: number;
  slideX: number; slideZ: number;
  slideWait: number;
  /** The way of the last run, for a slide without a direction. */
  lastX: number; lastZ: number;
  hands: 'free' | 'reach' | 'locked' | 'pack' | 'hold' | 'down';
  /** Seconds in the present state of the hands. */
  handsT: number;
  /** Metres still to be pushed back, and the time that takes. */
  push: number; pushT: number; pushAll: number;
  swing: Swing | null;
  perfects: number;
}

export function newAthlete(side: Side): Athlete {
  return { side, x: 0, y: 0, z: side === 0 ? 6 : -6, vx: 0, vy: 0, vz: 0, slide: -1, slideX: 0, slideZ: 0, slideWait: 0, lastX: side === 0 ? 1 : -1, lastZ: 0, hands: 'free', handsT: 0, push: 0, pushT: 0, pushAll: 0, swing: null, perfects: 0 };
}

export type MoveEvent = { t: 'slide'; side: Side } | { t: 'jump'; side: Side } | { t: 'land'; side: Side };

const GRAVITY = (8 * JUMP.height) / JUMP.time ** 2;
const EDGE = 0.1; // the slide starts faster than it ends
const START = (2 * SLIDE.way) / (SLIDE.time * (1 + EDGE + 0.4));

export const inAir = (a: Athlete) => a.y > 0 || a.vy > 0;
export const isSliding = (a: Athlete) => a.slide >= 0;

/** Seconds of free movement: run, slide, jump. Nobody leaves their half. */
export function move(a: Athlete, i: Input, dt: number, out?: { push(e: MoveEvent): unknown }): void {
  const f = ahead(a.side);
  a.handsT += dt;
  if (a.slideWait > 0) a.slideWait -= dt;
  let mx = i.mx, mz = i.mz;
  const m = Math.hypot(mx, mz);
  if (m > 1) { mx /= m; mz /= m; }
  const busy = a.hands === 'pack' || a.hands === 'down' || a.push > 0;
  if (busy) mx = mz = 0;
  else if (m > 0.3) { a.lastX = mx / Math.min(m, 1); a.lastZ = mz / Math.min(m, 1); }

  let air = inAir(a);
  if (!busy && i.slide && !air && a.slide < 0 && a.slideWait <= 0) {
    const n = Math.hypot(a.lastX, a.lastZ) || 1;
    a.slide = 0; a.slideX = a.lastX / n; a.slideZ = a.lastZ / n;
    out?.push({ t: 'slide', side: a.side });
  }
  if (!busy && i.jump && !air && (a.slide < 0 || a.slide > SLIDE.time * 0.6)) {
    a.slide = -1; a.vy = GRAVITY * JUMP.time * 0.5;
    if (a.slideWait <= 0) a.slideWait = SLIDE.wait * 0.5;
    air = true;
    out?.push({ t: 'jump', side: a.side });
  }

  if (a.slide >= 0) {
    const u = a.slide / SLIDE.time, hold = a.hands === 'hold' ? SLIDE.holding : 1;
    const v = u < 1 ? START * (1 - (1 - EDGE - 0.4) * u) * hold : 3.2 * hold;
    a.vx = a.slideX * v; a.vz = a.slideZ * v;
    a.slide += dt;
    if (a.slide >= SLIDE.time + SLIDE.up) { a.slide = -1; a.slideWait = SLIDE.wait; }
  } else {
    const slow = a.hands === 'hold' ? RUN.holding : a.hands === 'locked' ? RUN.locked : 1;
    const ahd = mz * f; // forwards or back
    const top = (ahd >= 0 ? Math.hypot(mx * RUN.side, ahd * RUN.front) : Math.hypot(mx * RUN.side, ahd * RUN.back)) * slow;
    const n = Math.hypot(mx, mz) || 1, wx = (mx / n) * top, wz = (mz / n) * top;
    const dx = wx - a.vx, dz = wz - a.vz, d = Math.hypot(dx, dz), g = RUN.gain * (air ? JUMP.steer : 1) * dt;
    if (air && m < 0.1) { /* keeps its way */ }
    else if (d <= g) { a.vx = wx; a.vz = wz; } else { a.vx += (dx / d) * g; a.vz += (dz / d) * g; }
  }
  a.x += a.vx * dt; a.z += a.vz * dt;

  if (a.push > 0) {
    // Hard at first, then the heels bite.
    const u = clamp(a.pushT / a.pushAll, 0, 1), e = (q: number) => 1 - (1 - q) ** 2;
    const total = a.push / (1 - e(u)), next = clamp((a.pushT + dt) / a.pushAll, 0, 1), d = total * (e(next) - e(u));
    a.z -= f * d; a.push = next >= 1 ? 0 : a.push - d; a.pushT += dt;
  }

  if (air) {
    a.y += a.vy * dt - 0.5 * GRAVITY * dt * dt; a.vy -= GRAVITY * dt;
    if (a.y <= 0) { a.y = 0; a.vy = 0; out?.push({ t: 'land', side: a.side }); }
  }
  const wx = COURT.wide - BODY.r - 0.05;
  if (Math.abs(a.x) > wx) { a.x = Math.sign(a.x) * wx; a.vx = 0; }
  const z = clamp(-a.z * f, COURT.line, COURT.half - BACK);
  if (z !== -a.z * f) { a.z = -z * f; a.vz = 0; }
}

/** The bank begins this far behind your middle. */
export const BACK = 0.35;

/** How much further you can be pushed before you are in the bank. */
export const room = (a: Athlete) => COURT.half - BACK - Math.abs(a.z);

export const buriedBy = (a: Athlete) => a.push > PUSH.bury && room(a) < 1e-6;
