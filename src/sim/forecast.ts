import type { Ball } from './ball.ts';
import { fly } from './ball.ts';
import { DT } from './tune.ts';

export interface Spot { t: number; x: number; y: number; z: number; vz: number }

/** The way a flying ball will take if nobody touches it, from now to the bank. */
export function forecast(b: Ball, most = 2.4): Spot[] {
  const c = { ...b, bands: [] as Ball['bands'] }, out: Spot[] = [{ t: 0, x: b.x, y: b.y, z: b.z, vz: b.vz }];
  for (let t = DT; t < most; t += DT) {
    const end = fly(c, DT);
    out.push({ t, x: c.x, y: c.y, z: c.z, vz: c.vz });
    if (end) break;
  }
  return out;
}
