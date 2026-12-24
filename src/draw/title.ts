import * as THREE from 'three';
import { newAthlete, type Athlete } from '../sim/athlete.ts';
import { COURT } from '../sim/tune.ts';
import type { AthleteView, Cast } from './athlete.ts';
import { dyeOf } from './dyes.ts';
import type { Pose } from './figure.ts';
import type { World } from './world.ts';
import { strokes } from './yarn.ts';

const SIZE = 0.86, THICK = 0.17, UP = 2.0, LOW = 0.9, SMALL = 0.62;
const wide = (s: string) => (strokes(s).width * SIZE) / 700, GAP = (215 * SIZE) / 700;

/** The name of the game, knocked into a snowbank letter by letter. The T is somebody. */
export class Title {
  t = 0;
  /** Told when something hits the bank: how hard, 0 to 1. */
  onHit: (k: number, x: number) => void = () => {};
  onStep: (x: number, z: number, v: number) => void = () => {};
  private plan: { at: number; ch: string; x: number; y: number }[] = []; private next = 0; private you: AthleteView; private a: Athlete = newAthlete(0); private p: Pose = { x: 0, y: 0, z: 0, angle: 0 };
  private world: World; private tx = 0; private stage: 'wait' | 'fly' | 'lie' | 'drop' | 'walk' | 'stand' = 'wait'; private s = 0; private eyes = new THREE.Vector3(0, 1.4, 0);
  private from = new THREE.Vector3();

  constructor(world: World, cast: Cast) {
    this.world = world; this.you = cast.make('you', dyeOf('you'), SMALL);
    // Read from the court, so on this bank to the right is towards -x.
    const put = (word: string, y: number, extra: number, at: number) => { const all = [...word].reduce((q, c) => q + wide(c) + GAP, extra - GAP); let x = -all / 2; for (const ch of word) { this.plan.push({ at: at + this.plan.length * 0.1, ch, x: -(x + wide(ch) / 2), y }); x += wide(ch) + GAP; } return -x; };
    const end = put('FROS', UP, 1.02 + GAP, 0.55); this.tx = end - 0.47; put('HEAVE', LOW, 0, 0.62);
  }

  /** quick: everything is there already. */
  start(quick = false) {
    this.world.clear(); this.t = quick ? 9 : 0; this.next = 0; this.stage = 'wait'; this.s = 0; this.a = newAthlete(0); this.you.fresh(); this.you.tee = 0; this.you.group.visible = false; this.world.scene.add(this.you.group); this.world.guide.group.visible = false;
    this.you.onStep = (x, z, yaw, v) => { this.world.marks.boot(x, z, yaw, 0.02); if (v > 0.6) this.onStep(x, z, v); };
  }
  stop() { this.world.scene.remove(this.you.group); this.world.guide.group.visible = true; }
  /** Is everything there? */
  get done() { return this.stage === 'walk' || this.stage === 'stand'; }
  /** Straight to the end. */
  skip() { if (this.t < 2) this.t = Math.max(this.t, 1.62); }
  watch(x: number, y: number) { this.eyes.set(-x * 4.2, 1.45 + y * 2.4, 5); }

  private thump(x: number, y: number, k: number) {
    const { powder, marks } = this.world, z = COURT.half; powder.lump(x, y, z - 0.05, 0, 0.7, -1.9, Math.round(9 + k * 26), 1.7, 0.035 + k * 0.03); for (let i = 0; i < 1 + k * 3; i++) powder.puff(x + (Math.random() - 0.5) * 0.7, y - 0.1, z - 0.15, (Math.random() - 0.5) * 1.4, 0.2, -1.5, 0.42 + k * 0.2, 0.7, 0.42); marks.heap(x, 9.5, 0.3 + k * 0.35, 0.05 + k * 0.05); this.onHit(k, x);
  }

  frame(dt: number) {
    this.t += dt; this.s += dt; const { banks } = this.world, r = this.world.r, a = this.a, p = this.p, y0 = UP - SIZE / 2 - 0.04, Z = COURT.half;
    while (this.next < this.plan.length && this.plan[this.next].at <= this.t) { const q = this.plan[this.next++]; this.world.later(() => banks[0].write(r, q.ch, q.x, q.y, SIZE, THICK)); this.thump(q.x, q.y, 0.15); }
    const to = (s: typeof this.stage) => { this.stage = s; this.s = 0; };
    if (this.stage === 'wait' && this.t > 1.7) { to('fly'); this.from.set(this.tx + 1.4, 0.9, 3.4); this.you.group.visible = true; }
    if (this.stage === 'fly') {
      const T = 0.3, u = Math.min(1, this.s / T); a.hands = 'down'; a.handsT = this.s; a.fell = { T, x0: 0, y0: 0, z0: 0, x1: 0, z1: 0, rise: 0, stage: 'fly' };
      p.x = this.from.x + (this.tx - this.from.x) * u; p.z = this.from.z + (Z + 0.16 - this.from.z) * u; p.y = this.from.y + (y0 - this.from.y) * u + Math.sin(u * Math.PI) * 0.25; this.you.tee = u * u;
      if (u >= 1) { to('lie'); a.fell.stage = 'lie'; this.you.tee = 1; this.world.later(() => { for (const b of [banks[0]]) b.shape(r, this.you.group); }); this.thump(this.tx, UP, 1); }
    } else if (this.stage === 'lie') { a.handsT = this.s; this.you.tee = 1; if (this.s > 1.25) { to('drop'); a.hands = 'free'; a.fell = null; a.handsT = 0; a.vy = 0.6; a.y = y0; } }
    else if (this.stage === 'drop') {
      this.you.tee = Math.max(0, 1 - this.s * 7); a.vy -= 11 * dt; a.y = Math.max(0, a.y + a.vy * dt); p.y = a.y; p.z = Z + 0.16 - 1.05 * Math.min(1, this.s / 0.45);
      if (a.y <= 0) { a.vy = 0; to('walk'); this.world.powder.lump(p.x, 0.05, p.z, 0, 1.1, 0, 12, 1.4, 0.03); this.world.marks.pit(p.x, p.z, 0.3, 0.05); this.onHit(0.05, p.x); }
    } else if (this.stage === 'walk') {
      const goal = -2.95, d = goal - p.x, v = this.s < 0.5 ? 0 : Math.sign(d) * Math.min(2.6, Math.abs(d) * 4); a.vx = v; p.x += v * dt; if (Math.abs(d) < 0.06 && this.s > 0.5) { a.vx = 0; to('stand'); }
    } else if (this.stage === 'stand') { if (this.s > 0.4 && this.s - dt <= 0.4) this.you.play('stand', true); }
    a.x = p.x; a.z = p.z; this.you.look = this.eyes; this.you.update(a, p, null, 0, dt);
  }
}
