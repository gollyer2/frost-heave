import { ahead, clamp, type Side } from './court.ts';
import { AIM, COURT, POINTS, POWER, THROW, pushOf, radius } from './tune.ts';

export type Kind = 'drive' | 'curve' | 'skim' | 'lob' | 'smash';

/** Special snowballs. Each breaks one habit of whoever has to catch it. */
export type Power = 'avalanche' | 'time' | 'echo' | 'crystal';
export const POWERS: Power[] = ['avalanche', 'time', 'echo', 'crystal'];

export interface Ball {
  /** wait: an echo that has not left yet. */
  state: 'pack' | 'held' | 'wait' | 'fly' | 'stuck' | 'gone';
  /** Who holds it, or who threw it. */
  by: Side;
  value: number;
  /** Whose dye was wound in, one per point of value. */
  bands: Side[];
  x: number; y: number; z: number;
  vx: number; vy: number; vz: number;
  kind: Kind;
  /** Sideways and downward pull while it flies. */
  bendX: number; bendZ: number; fall: number;
  bounces: number; walls: number;
  age: number;
  /** Seconds since it came within the receiver's reach, below 0 before that. */
  since: number;
  power: Power | null;
  /** The same throw a second time. */
  echo: boolean;
  /** Seconds it still has to wait where it is. Until then its thrower can point somewhere else. */
  wait: number;
  /** How many times faster than normal its time runs. */
  rush: number;
  /** Which way along z it flies, and whether a bank has sent it back. */
  dir: number; banks: number;
  /** Where along z it was thrown. */
  start: number;
  /** How it was thrown: to which place, how fast, how much it bends. Whatever goes on later goes on like this. */
  ax: number; az: number; speed: number; run: number;
  /** How many points it has gained on its way. */
  grown: number;
}

type Knock = { x: number; y: number; z: number; speed: number };
export type BallEvent = ({ t: 'wall' } & Knock) | ({ t: 'bounce' } & Knock) | ({ t: 'glass' } & Knock) | ({ t: 'grow'; value: number } & Knock);

export function newBall(by: Side, value: number): Ball {
  return { state: 'gone', by, value, bands: [], x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0, kind: 'drive', bendX: 0, bendZ: 0, fall: 0, bounces: 0, walls: 0, age: 0, since: -1, power: null, echo: false, wait: 0, rush: 1, dir: ahead(by), banks: 0, start: 0, ax: 0, az: 0, speed: 0, run: 0, grown: 0 };
}

const HEIGHT = 1.05; // where a drive arrives
const HANG = 1.7; // a Time Snowball that comes from above hangs no higher than this
const KEEP = 3; // no ball ever rolls slower than this, so every rally ends

/** Where a throw goes for a place somebody points at. Without a depth every kind finds its own; foe is where the other one stands. */
export function goal(kind: Kind, by: Side, ax: number, az: number, foe: number): [number, number] {
  return [ax, az || ahead(by) * (kind === 'lob' ? AIM.lob : kind === 'smash' ? clamp(Math.abs(foe) - AIM.smash, 1.6, 8) : AIM.deep)];
}

/**
 * Sends a ball off from where it is to a point on the snow. What it does on the way depends on the kind:
 * run says how much and to which side a curve bends, as if the thrower ran that fast along x.
 */
export function launch(b: Ball, kind: Kind, ax: number, az: number, speed: number, run = 0): void {
  const f = ahead(b.by), r = radius(b.value), v = Math.min(speed, 40);
  b.state = 'fly'; b.kind = kind; b.bendX = b.bendZ = b.fall = 0; b.bounces = b.walls = b.banks = b.wait = 0; b.age = 0; b.since = -1; b.rush = 1; b.dir = f; b.start = b.z; b.ax = ax; b.az = az; b.speed = speed; b.run = run; b.grown = 0;
  let dx = ax - b.x, dz = az - b.z;
  if (dz * f < 1) dz = f; // nobody throws at their own bank
  const L = Math.hypot(dx, dz), ux = dx / L, uz = dz / L;

  if (kind === 'lob') {
    const x = clamp(ax, -COURT.wide + r + 0.1, COURT.wide - r - 0.1), z = f * clamp(az * f, 2.5, COURT.half - r - 0.25);
    const T = clamp(1.3 / Math.sqrt(v / THROW.speed), 0.85, 1.35), rise = 2.3;
    const g = ((Math.sqrt(2 * rise) + Math.sqrt(2 * (rise + b.y - r))) / T) ** 2;
    b.vx = (x - b.x) / T; b.vz = (z - b.z) / T; b.vy = Math.sqrt(2 * rise * g); b.fall = g;
    if (b.power === 'time') lower(b, 6);
    return;
  }
  if (kind === 'smash') {
    const x = clamp(ax, -COURT.wide + r, COURT.wide - r), z = f * clamp(az * f, 1.6, COURT.half - 0.8);
    dx = x - b.x; dz = z - b.z;
    const dy = r - b.y, D = Math.hypot(dx, dy, dz), s = Math.min(v * 1.15, 40);
    b.vx = (dx / D) * s; b.vy = (dy / D) * s; b.vz = (dz / D) * s;
    if (b.power === 'time' && b.y + b.vy * until(b) > HANG) lower(b, 0);
    return;
  }
  if (kind === 'skim') {
    b.vx = ux * v * 0.95; b.vz = uz * v * 0.95; b.vy = 0;
    return;
  }
  // Drive and curve: nearly flat, and chest high where they are aimed.
  const g = 2, t = Math.max(L, 7) / v;
  b.fall = g; b.vy = (HEIGHT - b.y) / t + (g * t) / 2;
  b.vx = ux * v; b.vz = uz * v;
  if (kind === 'curve') {
    const far = Math.max(L, 7), T = far / (v * 0.95), nx = uz * f, nz = -ux * f; // n points along +x
    const out = Math.sign(run) || 1, midX = b.x + ux * far * 0.5;
    const room = COURT.wide - r - 0.15 - midX * out;
    const bulge = clamp(Math.min(0.75 + 0.26 * Math.abs(run), room), 0, 1.9) * out, side = (4 * bulge) / T;
    b.vx = ux * v * 0.95 + nx * side; b.vz = uz * v * 0.95 + nz * side;
    b.bendX = (-2 * side * nx) / T; b.bendZ = (-2 * side * nz) / T;
  }
}

/** Seconds until a Time Snowball gets to its place. */
const until = (b: Ball) => Math.max(0.05, (stopOf(b) - b.z * b.dir) / Math.abs(b.vz));
/** It has to hang where mitts get to it: a lob floats out nearly flat, a slam from the line comes down sooner. */
function lower(b: Ball, fall: number): void { const t = until(b); b.fall = fall; b.vy = (HANG - b.y) / t + (fall * t) / 2; }

/** Who has to deal with it. */
export const aimedAt = (b: Ball): Side => (b.by === 0 ? 1 : 0);

/** What it will be worth when it gets there. */
export const arrives = (b: Ball): number => (b.power === 'avalanche' ? Math.min(POINTS.most, b.value + POWER.grow - b.grown) : b.value);

/** How far it shoves whoever catches it when it gets there. */
export const shoveOf = (b: Ball): number => pushOf(arrives(b)) * (b.power === 'avalanche' ? POWER.shove : 1);

/** How far along its way a Time Snowball stops: just over the line, or a step in front of whoever threw it from there. */
export const stopOf = (b: Ball) => Math.max(0, b.start * b.dir + 0.7);
/** A Time Snowball that has just come from z0 to its place: there it hangs for a beat. */
export function halts(b: Ball, z0: number): boolean {
  if (b.power !== 'time' || b.rush !== 1) return false;
  const stop = stopOf(b);
  if (z0 * b.dir >= stop || b.z * b.dir < stop) return false;
  b.wait = POWER.beat; return true;
}

/** The wait is over: an echo sets off, a Time Snowball flies on, both to where the thrower points by now. */
export function onward(b: Ball): void {
  const time = b.power === 'time'; launch(b, time && b.kind !== 'skim' ? 'drive' : b.kind, b.ax, time ? ahead(b.by) * AIM.deep : b.az, b.speed * (time ? POWER.rush : 1), b.run); if (time) b.rush = POWER.rush;
}

/** Moves a flying ball. True once it is in the bank. */
export function fly(b: Ball, dt: number, out?: { push(e: BallEvent): unknown }): boolean {
  const r = radius(b.value), f = b.dir, clear = b.power === 'crystal';
  b.age += dt;
  b.x += b.vx * dt + 0.5 * b.bendX * dt * dt; b.z += b.vz * dt + 0.5 * b.bendZ * dt * dt;
  b.vx += b.bendX * dt; b.vz += b.bendZ * dt;
  if (b.kind === 'skim') {
    b.y += clamp(r + 0.05 - b.y, -4.5 * dt, 4.5 * dt);
  } else {
    b.y += b.vy * dt - 0.5 * b.fall * dt * dt; b.vy -= b.fall * dt;
    if (b.y < r) {
      out?.push({ t: 'bounce', x: b.x, y: r, z: b.z, speed: Math.hypot(b.vx, b.vy, b.vz) });
      b.y = r; b.bounces++; b.bendX = b.bendZ = 0;
      if (clear) { b.vy = Math.max(Math.abs(b.vy) * 0.75, 3.4); b.fall = 9; b.vx *= 0.97; b.vz *= 0.97; } // hard and smooth: it hops on
      else if (b.kind === 'smash' && b.bounces === 1) { b.vy = 5.4; b.fall = 12; b.vx *= 0.75; b.vz *= 0.75; }
      else { b.vy = Math.abs(b.vy) * 0.4; b.fall = 14; b.vx *= 0.8; b.vz *= 0.8; if (b.vy < 1) { b.vy = 0; b.fall = 0; } }
      if (b.vz * f < KEEP) b.vz = f * KEEP;
    }
  }
  const w = COURT.wide - r;
  if (Math.abs(b.x) > w) {
    const s = Math.sign(b.x);
    b.x = s * (2 * w - Math.abs(b.x)); b.vx *= -0.96; b.bendX = b.bendZ = 0; b.walls++;
    if (b.vz * f < KEEP) b.vz = f * KEEP;
    out?.push({ t: 'wall', x: s * COURT.wide, y: b.y, z: b.z, speed: Math.hypot(b.vx, b.vz) });
  }
  // Rolling snow gathers snow, and rolls faster for it. Faster in every direction and with every pull: so its way stays the same.
  if (b.power === 'avalanche' && b.grown < POWER.grow && b.value < POINTS.most && (b.z - b.start) * f >= POWER.from + POWER.step * b.grown) { b.grown++; b.value++; b.bands.push(b.by); const k = POWER.roll; b.vx *= k; b.vy *= k; b.vz *= k; b.bendX *= k * k; b.bendZ *= k * k; b.fall *= k * k; out?.push({ t: 'grow', value: b.value, x: b.x, y: b.y, z: b.z, speed: Math.hypot(b.vx, b.vz) }); }
  if (b.banks) return b.z * f >= 0; // ice that has come back breaks over the line
  if (b.z * f < COURT.half) return false;
  if (!clear) return true;
  b.banks = 1; b.dir = -f; b.z = f * (2 * COURT.half - b.z * f); b.vz *= -0.94; b.bendX = b.bendZ = 0; b.since = -1;
  out?.push({ t: 'glass', x: b.x, y: b.y, z: f * COURT.half, speed: Math.hypot(b.vx, b.vz) });
  return false;
}
