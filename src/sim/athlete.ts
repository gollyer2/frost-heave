import type { Kind } from './ball.ts';
import { ahead, clamp, type Side } from './court.ts';
import { BODY, COURT, FALL, JUMP, PUSH, REST, RUN, SLIDE } from './tune.ts';

export interface Input {
  /** Running, along the axes of the court. */
  mx: number; mz: number;
  /** The place on the snow you point at. Without a depth (az 0) every throw finds its own. */
  ax: number; az: number;
  /** Leaning to one side along x: the ball that leaves now bends that way. */
  lean: number;
  down: boolean; press: boolean; release: boolean;
  slide: boolean; jump: boolean; special: boolean;
  /** Which of your special snowballs comes next: 1 for the first, 0 for no change. */
  pick: number;
}

export const noInput = (s: Side): Input => ({ mx: 0, mz: 0, ax: 0, az: s === 0 ? -6 : 6, lean: 0, down: false, press: false, release: false, slide: false, jump: false, special: false, pick: 0 });

/** A throw as it was in the moment you let go. Whatever you do after that changes nothing. */
export interface Sent {
  kind: Kind; ax: number; az: number; lean: number;
  /** How often it went round you, and whether you let go just as it came past the front. */
  turns: number; clean: boolean;
  /** The last bit to the front, the short way: from which angle, which way, how long, how long already. */
  from: number; back: boolean; T: number; t: number;
}

export interface Swing {
  /** Turned since the ball was in front, in radians. A new pass every full turn. */
  angle: number;
  /** +1 round to the athlete's right, -1 to the left. */
  way: 1 | -1;
  passes: number;
  sincePass: number;
  /** Null as long as the button is held. */
  sent: Sent | null;
  perfect: boolean;
  slip: boolean;
  serve: boolean;
}

/** On the way into the bank and out again. */
export interface Fall {
  /** Seconds in the air, from where to where. */
  T: number; x0: number; y0: number; z0: number; x1: number; z1: number;
  /** How high the way goes up in between. */
  rise: number;
  stage: 'fly' | 'lie' | 'climb';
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
  hands: 'free' | 'reach' | 'pack' | 'hold' | 'down';
  /** Seconds in the present state of the hands. */
  handsT: number;
  /** Metres still to be pushed back, and the time that takes. */
  push: number; pushT: number; pushAll: number;
  swing: Swing | null;
  fell: Fall | null;
  /** Parts of a special snowball saved up by catching. */
  charge: number;
  /** The button for it is pressed: the next ball in the mitts turns special. */
  armed: boolean;
  /** Leaning to one side along x, with a ball in the mitts. */
  lean: number;
}

export function newAthlete(side: Side): Athlete {
  return { side, x: 0, y: 0, z: side === 0 ? 6 : -6, vx: 0, vy: 0, vz: 0, slide: -1, slideX: 0, slideZ: 0, slideWait: 0, lastX: side === 0 ? 1 : -1, lastZ: 0, hands: 'free', handsT: 0, push: 0, pushT: 0, pushAll: 0, swing: null, fell: null, charge: 0, armed: false, lean: 0 };
}

export type MoveEvent = { t: 'slide' | 'jump' | 'land' | 'climb'; side: Side } | { t: 'fall'; side: Side; x: number; y: number; z: number; speed: number };

const GRAVITY = (8 * JUMP.height) / JUMP.time ** 2;
const EDGE = 0.1; // the slide starts faster than it ends
const START = (2 * SLIDE.way) / (SLIDE.time * (1 + EDGE + 0.4));

export const inAir = (a: Athlete) => a.y > 0 || a.vy > 0;
/** How far a slide has taken you after so many seconds. */
export const slideWay = (t: number) => { const u = Math.min(t, SLIDE.time); return START * u * (1 - ((1 - EDGE - 0.4) * u) / (2 * SLIDE.time)) + 3.2 * clamp(t - SLIDE.time, 0, SLIDE.up); };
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
    const slow = a.hands === 'hold' ? RUN.holding : 1;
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
    const next = clamp((a.pushT + dt) / a.pushAll, 0, 1), last = next > 1 - 1e-6, d = last ? a.push : (a.push * (e(next) - e(u))) / (1 - e(u));
    a.z -= f * d; a.push = last ? 0 : a.push - d; a.pushT += dt;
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

/** Knocks an athlete towards the bank behind them. drift is how far the ball takes them sideways. */
export function knock(a: Athlete, drift: number): void {
  const s = -ahead(a.side), wx = COURT.wide - 0.42, z1 = s * (COURT.half + FALL.deep), way = Math.abs(z1 - a.z);
  const T = clamp(way / FALL.speed, FALL.least, FALL.most);
  a.fell = { T, x0: a.x, y0: a.y, z0: a.z, x1: clamp(a.x + drift, -wx, wx), z1, rise: FALL.rise * clamp(way / 4, 0.1, 1), stage: 'fly' };
  a.hands = 'down'; a.handsT = 0; a.lean = 0; a.slide = -1; a.swing = null; a.push = 0; a.vx = a.vz = a.vy = 0;
}

/** Seconds of being knocked over. True once back on the feet. */
export function tumble(a: Athlete, dt: number, out?: { push(e: MoveEvent): unknown }): boolean {
  const q = a.fell!, s = -ahead(a.side), rise = REST.hit - FALL.climb;
  a.handsT += dt;
  const t = a.handsT;
  if (q.stage === 'fly') {
    const u = clamp(t / q.T, 0, 1), x = a.x, z = a.z;
    a.x = q.x0 + (q.x1 - q.x0) * u; a.z = q.z0 + (q.z1 - q.z0) * u; a.y = q.y0 * (1 - u) + 4 * q.rise * u * (1 - u) + 0.12 * u;
    a.vx = (a.x - x) / dt; a.vz = (a.z - z) / dt;
    if (u >= 1) { q.stage = 'lie'; out?.push({ t: 'fall', side: a.side, x: a.x, y: a.y, z: a.z, speed: Math.hypot(a.vx, a.vz) }); a.vx = a.vz = 0; }
  } else if (q.stage === 'lie') {
    if (t >= rise) { q.stage = 'climb'; out?.push({ t: 'climb', side: a.side }); }
  } else {
    const u = clamp((t - rise) / FALL.climb, 0, 1), e = u * u * (3 - 2 * u);
    a.z = q.z1 + (s * (COURT.half - FALL.out) - q.z1) * e; a.y = 0.12 * (1 - e);
  }
  if (t < REST.hit) return false;
  a.y = 0; a.z = s * (COURT.half - FALL.out); a.fell = null; a.hands = 'free'; a.handsT = 0;
  return true;
}
