import * as THREE from 'three';
import { newAthlete, type Athlete } from '../sim/athlete.ts';
import { COURT, FALL } from '../sim/tune.ts';
import type { AthleteView, Cast } from './athlete.ts';
import { dyeOf } from './dyes.ts';
import type { Pose } from './figure.ts';
import type { World } from './world.ts';

/** One winter each: when you hit the bank, how big you were, how you lay in it. */
const ALL = [
  { at: 1.0, size: 0.42, roll: 0.25, star: 1 }, { at: 1.62, size: 0.48, roll: -0.6, star: 0.3 }, { at: 2.2, size: 0.55, roll: 0.2, star: 0 }, { at: 2.72, size: 0.62, roll: 2.75, star: 0.45 },
  { at: 3.2, size: 0.69, roll: -0.35, star: 1 }, { at: 3.62, size: 0.77, roll: 0.75, star: 0.3 }, { at: 4.0, size: 0.86, roll: -0.15, star: 0 }, { at: 4.85, size: 0.95, roll: 0.08, star: 1 },
];
const FLY = 0.25, Z = COURT.half;
/** They come from beside the camera, never through the middle of the picture. */
const SIDE = 3.4, BACK = 2.1;
const ease = (u: number) => { const x = Math.min(1, Math.max(0, u)); return x * x * (3 - 2 * x); };

interface Kid { view: AthleteView; a: Athlete; p: Pose; turn: THREE.Group; i: number; s: number }

/** Every winter since you could walk: how the holes came into the bank behind the house, one after the other. */
export class Winters {
  t = 0;
  /** Told when you hit the bank: how hard, 0 to 1, and where. */
  onHit: (k: number, x: number) => void = () => {};
  private world: World; private cast: Cast; private kids: Kid[] = []; private oda: AthleteView | null = null; private next = 0; private x: number[] = []; private cx = 0; private vx = 0;

  constructor(world: World, cast: Cast) {
    this.world = world; this.cast = cast;
    // Read from the court this bank runs from +x to -x.
    const wide = ALL.map((q) => 0.2 + q.size * (0.95 + 0.3 * q.star)), all = wide.reduce((s, w) => s + w, 0); let x = all / 2; for (const w of wide) { this.x.push(x - w / 2); x -= w; }
  }

  /** Is the whole row there? */
  get done() { return this.t > 8.4; }
  /** How far the words are: 0 none, 1 the first, 2 the second. */
  get words() { return this.t < 0.9 ? 0 : this.t < 5.3 ? 1 : 2; }

  /** How you lie in the bank in winter n; v from 0 to 1 is the flight into it. */
  private put(k: Kid, n: number, v: number) {
    const q = ALL[n], mid = 0.9 * q.size, y = 0.24 + q.size * 0.32 + (Math.abs(q.roll) > 2 ? 0.12 : 0) + mid;
    k.turn.position.set(this.x[n] - (1 - v) * SIDE, y + Math.sin(v * Math.PI) * 0.3 + (1 - v) * 0.25, Z + 0.1 + q.size * 0.16 - (1 - v) * BACK); k.turn.rotation.z = q.roll * ease(v * 1.2); k.p.x = k.p.z = 0; k.p.y = -mid; k.view.star = q.star * v; k.turn.updateMatrixWorld(true); return y;
  }
  private fresh(k: Kid, n: number) { k.i = n; k.s = 0; k.a = newAthlete(0); k.a.hands = 'down'; k.a.fell = { T: FLY, x0: 0, y0: 0, z0: 0, x1: 0, z1: 0, rise: 0, stage: 'fly' }; k.view.fresh(); k.view.grow(ALL[n].size); }
  private make() { while (this.kids.length < 4) { const view = this.cast.make('you', dyeOf('you'), 1), turn = new THREE.Group(); turn.add(view.group); this.kids.push({ view, turn, a: newAthlete(0), p: { x: 0, y: 0, z: 0, angle: 0 }, i: -1, s: 0 }); } }

  /** All the holes that are not there yet, at once. */
  row() {
    this.make(); const from = this.next; this.next = ALL.length;
    if (from < ALL.length) this.world.later(() => { for (let n = from; n < ALL.length; n++) { const k = this.kids[n % this.kids.length]; this.fresh(k, n); k.turn.visible = true; k.a.fell!.stage = 'lie'; k.a.handsT = 0.02; this.put(k, n, 1); k.view.update(k.a, k.p, null, 0, 1 / 60); this.world.banks[0].shape(this.world.r, k.turn); } });
  }
  /** The hole Oda left in her own bank, from the morning after the final on. */
  hers(x: number) {
    this.world.later(() => {
      const v = (this.oda ??= this.cast.make('oda', dyeOf('oda'), 1)), a = newAthlete(1), z = -Z - FALL.deep; a.x = x; a.z = z; a.hands = 'down'; a.handsT = 0.02; a.fell = { T: FLY, x0: x, y0: 0, z0: z, x1: x, z1: z, rise: 0, stage: 'lie' };
      v.fresh(); v.star = 0.95; v.update(a, { x, y: 0.12, z, angle: 0 }, null, 0, 1 / 60); v.group.updateMatrixWorld(true); this.world.banks[1].shape(this.world.r, v.group);
    });
  }
  /** Fresh snow: nobody has been here yet. */
  reset() { this.next = 0; }

  start() {
    this.world.clear(); this.t = 0; this.make(); this.next = 0; this.cx = this.x[0]; this.vx = 0; this.world.guide.group.visible = false;
    for (const k of this.kids) { k.i = -1; k.turn.visible = false; this.world.scene.add(k.turn); }
  }
  stop() { for (const k of this.kids) this.world.scene.remove(k.turn); this.world.guide.group.visible = true; }

  /** Where the camera is: beside you, as high as you were. */
  shot(): [number, number, number, number, number, number, number] {
    const u = this.at(this.t - 0.1), s = 0.42 + 0.53 * (u / (ALL.length - 1)), out = ease((this.t - 5.2) / 2.1), near = 1.75 + s * 1.95, mix = (a: number, b: number) => a + (b - a) * out;
    return [mix(this.cx - 0.55 * s, 0.4), mix(0.42 + s * 0.85, 1.75), mix(Z - near, Z - 9.2), mix(this.cx + 0.12, 0), mix(0.3 + s * 0.72, 1.12), Z, mix(42, 41)];
  }

  /** Which winter it is, with everything in between. */
  private at(t: number) { let i = 0; while (i < ALL.length - 1 && ALL[i + 1].at <= t) i++; const a = ALL[i], b = ALL[i + 1]; return !b ? i : i + ease((t - a.at - 0.12) / (b.at - a.at)); }

  frame(dt: number) {
    this.t += dt; const { powder, marks, banks } = this.world, pink = dyeOf('oda');
    const u = this.at(this.t), i = Math.floor(u), to = this.x[i] + ((this.x[i + 1] ?? this.x[i]) - this.x[i]) * (u - i); this.vx += ((to - this.cx) * 90 - this.vx * 17) * dt; this.cx += this.vx * dt;
    while (this.next < ALL.length && this.t >= ALL[this.next].at - FLY) {
      const n = this.next++, k = this.kids[n % this.kids.length]; this.fresh(k, n); k.turn.visible = true;
    }
    for (const k of this.kids) if (k.i >= 0) {
      const q = ALL[k.i], a = k.a; k.s += dt; a.handsT = k.s; const v = Math.min(1, k.s / FLY), was = a.fell?.stage, y = this.put(k, k.i, v);
      if (v >= 1 && was === 'fly') {
        a.fell!.stage = 'lie'; const f = 0.3 + 0.7 * (k.i / (ALL.length - 1)), at = new THREE.Vector3(this.x[k.i], y, Z); this.world.later(() => banks[0].shape(this.world.r, k.turn));
        powder.lump(at.x, at.y, Z - 0.1, 0, 0.8, -2.1, Math.round(8 + f * 24), 1.9, 0.025 + f * 0.035); powder.lump(at.x, at.y, Z - 0.35, 0, 0.9, -1.7, Math.round(6 + f * 16), 1.8, 0.02 + f * 0.03, pink); for (let j = 0; j < 1 + f * 3; j++) powder.puff(at.x + (Math.random() - 0.5) * q.size, at.y - 0.1, Z - 0.2, (Math.random() - 0.5) * 1.4, 0.2, -1.5, 0.3 + f * 0.36, 0.7, 0.4);
        marks.heap(at.x, Z - 0.45, 0.25 + f * 0.35, 0.04 + f * 0.05); this.onHit(f, at.x);
      }
      // Whoever is out of the picture has gone back in to warm up.
      if (k.i < this.next - 3 || (this.t > 5.2 && k.i < ALL.length - 1)) k.turn.visible = false;
      if (k.turn.visible) k.view.update(a, k.p, null, 0, dt);
    }
  }
}
