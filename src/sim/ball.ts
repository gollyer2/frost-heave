import { ahead, clamp, type Side } from './court.ts';
import { AIM, COURT, POWER, THROW, radius } from './tune.ts';

export type Kind = 'drive' | 'curve' | 'skim' | 'lob' | 'smash';

/** Special snowballs. Each breaks one habit of whoever has to catch it. */
export type Power = 'time' | 'echo' | 'crystal';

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
  /** The shadow of a throw: counts half, and only on a hit. */
  echo: boolean;
  /** Seconds it still has to wait where it is. */
  wait: number;
  /** How many times faster than normal its time runs. */
  rush: number;
  /** Which way along z it flies, and how often a bank has sent it back. */
  dir: number; banks: number;
  /** Where along z it was thrown. */
  start: number;
}

type Knock = { x: number; y: number; z: number; speed: number };
export type BallEvent = ({ t: 'wall' } & Knock) | ({ t: 'bounce' } & Knock) | ({ t: 'glass' } & Knock);

export function newBall(by: Side, value: number): Ball {
  return { state: 'gone', by, value, bands: [], x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0, kind: 'drive', bendX: 0, bendZ: 0, fall: 0, bounces: 0, walls: 0, age: 0, since: -1, power: null, echo: false, wait: 0, rush: 1, dir: ahead(by), banks: 0, start: 0 };
}

const HEIGHT = 1.05; // where a drive arrives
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
  b.state = 'fly'; b.kind = kind; b.bendX = b.bendZ = b.fall = 0; b.bounces = b.walls = b.banks = b.wait = 0; b.age = 0; b.since = -1; b.rush = 1; b.dir = f; b.start = b.z;
  let dx = ax - b.x, dz = az - b.z;
  if (dz * f < 1) dz = f; // nobody throws at their own bank
  const L = Math.hypot(dx, dz), ux = dx / L, uz = dz / L;

  if (kind === 'lob') {
    const x = clamp(ax, -COURT.wide + r + 0.1, COURT.wide - r - 0.1), z = f * clamp(az * f, 2.5, COURT.half - r - 0.25);
    const T = clamp(1.3 / Math.sqrt(v / THROW.speed), 0.85, 1.35), rise = 2.3;
    const g = ((Math.sqrt(2 * rise) + Math.sqrt(2 * (rise + b.y - r))) / T) ** 2;
    b.vx = (x - b.x) / T; b.vz = (z - b.z) / T; b.vy = Math.sqrt(2 * rise * g); b.fall = g;
    return;
  }
  if (kind === 'smash') {
    const x = clamp(ax, -COURT.wide + r, COURT.wide - r), z = f * clamp(az * f, 1.6, COURT.half - 0.8);
    dx = x - b.x; dz = z - b.z;
    const dy = r - b.y, D = Math.hypot(dx, dy, dz), s = Math.min(v * 1.15, 40);
    b.vx = (dx / D) * s; b.vy = (dy / D) * s; b.vz = (dz / D) * s;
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

/** Whose half it flies to. After it came back from a bank that is whoever's half it is in. */
export const aimedAt = (b: Ball): Side => (b.banks ? (b.z > 0 ? 0 : 1) : b.by === 0 ? 1 : 0);

/** How far along its way a Time Snowball stops: just over the line, or a step in front of whoever threw it from there. */
export const stopOf = (b: Ball) => Math.max(0, b.start * b.dir + 0.7);
/** A Time Snowball that has just come from z0 to its place: there it hangs for a beat. */
export function halts(b: Ball, z0: number): boolean {
  if (b.power !== 'time' || b.rush !== 1) return false;
  const stop = stopOf(b);
  if (z0 * b.dir >= stop || b.z * b.dir < stop) return false;
  b.wait = POWER.beat; return true;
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
  if (b.z * f < COURT.half) return false;
  if (!clear || b.banks >= POWER.banks - 1) return true;
  b.banks++; b.dir = -f; b.z = f * (2 * COURT.half - b.z * f); b.vz *= -0.94; b.bendX = b.bendZ = 0; b.since = -1;
  if (b.fall < 9) { b.fall = 9; b.vy = Math.max(b.vy, 1.5); }
  out?.push({ t: 'glass', x: b.x, y: b.y, z: f * COURT.half, speed: Math.hypot(b.vx, b.vz) });
  return false;
}
