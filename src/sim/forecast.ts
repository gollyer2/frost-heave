import { fly, halts, onward, type Ball } from './ball.ts';
import { DT, radius } from './tune.ts';

/** r: how big the ball is there. */
export interface Spot { t: number; x: number; y: number; z: number; vz: number; r: number }

/**
 * The way a ball will take if nobody touches it, from now to the bank. A ball that still waits goes on to where its thrower
 * points now. What ice does after the bank nobody knows before it is there: that depends on where you stand.
 */
export function forecast(b: Ball, most = 3.2): Spot[] {
  const c = { ...b, bands: [] as Ball['bands'] }, out: Spot[] = [{ t: 0, x: b.x, y: b.y, z: b.z, vz: b.vz, r: radius(b.value) }];
  for (let t = DT; t < most; t += DT) {
    let end = false;
    if (c.wait > 0) { c.wait -= DT; if (c.wait <= 1e-9) onward(c); }
    else { const z = c.z; end = fly(c, DT) || c.banks > b.banks; halts(c, z); }
    out.push({ t, x: c.x, y: c.y, z: c.z, vz: c.vz, r: radius(c.value) });
    if (end) break;
  }
  return out;
}
