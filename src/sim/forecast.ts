import { fly, halts, type Ball } from './ball.ts';
import { DT, POWER } from './tune.ts';

export interface Spot { t: number; x: number; y: number; z: number; vz: number }

/** The way a ball will take if nobody touches it, from now to the bank, with every stop and bounce of a special. */
export function forecast(b: Ball, most = b.power === 'crystal' ? 5 : 3.2): Spot[] {
  const c = { ...b, bands: [] as Ball['bands'] }, out: Spot[] = [{ t: 0, x: b.x, y: b.y, z: b.z, vz: b.vz }];
  for (let t = DT; t < most; t += DT) {
    let end = false;
    if (c.wait > 0) { c.wait -= DT; if (c.wait <= 1e-9) { c.wait = 0; if (c.state === 'wait') c.state = 'fly'; else c.rush = POWER.rush; } }
    else for (let k = 0; k < c.rush && !end && c.wait <= 0; k++) { const z = c.z; end = fly(c, DT); halts(c, z); }
    out.push({ t, x: c.x, y: c.y, z: c.z, vz: c.vz * c.rush });
    if (end) break;
  }
  return out;
}
