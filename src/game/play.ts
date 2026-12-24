import * as THREE from 'three';
import { noInput, isSliding, inAir, type Athlete, type Input } from '../sim/athlete.ts';
import { aimedAt, type Ball } from '../sim/ball.ts';
import { ahead, right, type Side } from '../sim/court.ts';
import { Match, type MatchEvent } from '../sim/match.ts';
import type { Tape } from '../sim/tape.ts';
import { DT, POWER, radius } from '../sim/tune.ts';
import { BallView } from '../draw/ball.ts';
import type { Figure, Pose } from '../draw/figure.ts';
import type { World } from '../draw/world.ts';
import type { Camera } from './camera.ts';
import type { Controls } from './input.ts';

const STEP = DT * 1000;
const TAU = Math.PI * 2;
const ICE = new THREE.Color('#bfe6fa');

/** Presses the buttons for somebody. */
export interface Brain { input(m: Match): Input }
export interface Player { figure: Figure; dye: THREE.Color; brain: Brain | null }

/** Runs one match: takes the buttons, moves the sport in even steps and draws what is between two of them. */
export class Play {
  match: Match; world: World; camera: Camera; controls: Controls | null; players: [Player, Player];
  /** Told about everything that happens: sounds, scores, lessons. */
  onEvent: (e: MatchEvent, m: Match) => void = () => {};
  onStep: (s: Side, x: number, z: number, speed: number) => void = () => {};
  paused = false; guide = { path: true, ring: true };
  /** Nobody plays yet, but everybody breathes. */
  hold = false;
  /** Time stands until you press: only in the very first lesson. */
  still = false;
  /** Time runs this fast; a stop on impact is a moment at 0. */
  pace = 1;
  t = 0;
  /** Remembers the last exchanges, if somebody wants to see them again. */
  tape: Tape | null = null;
  private ways = [1, 1]; private ball3 = new THREE.Vector3(); private stop = 0; private acc = 0; private real = 0; private last = 0;
  private views = new Map<Ball, BallView>(); private spare: BallView[] = [];
  private was: [Pose, Pose]; private now: [Pose, Pose]; private ballWas = new Map<Ball, THREE.Vector3>(); private ballNow = new Map<Ball, THREE.Vector3>();
  private input: Input = noInput(0); private feet = [{ way: 0, side: 1, x: 0, z: 0 }, { way: 0, side: 1, x: 0, z: 0 }];
  private head = [new THREE.Vector3(), new THREE.Vector3()]; private poses: [Pose, Pose]; private v = new THREE.Vector3();

  constructor(world: World, camera: Camera, controls: Controls | null, players: [Player, Player], o: { first?: Side; target?: number; match?: Match } = {}) {
    this.match = o.match ?? new Match(o); this.world = world; this.camera = camera; this.controls = controls; this.players = players;
    const p = () => [0, 1].map((s) => this.pose(this.match.a[s])) as [Pose, Pose];
    this.was = p(); this.now = p(); this.poses = p(); this.enter(); camera.jump(this.match.a[0]);
  }

  /** The two of them onto the court, their boots leaving prints. Once more after somebody else has borrowed them. */
  enter() {
    const { world, players } = this;
    players.forEach((q, s) => {
      world.scene.add(q.figure.group);
      if ('onStep' in q.figure) q.figure.onStep = (x, z, yaw, v) => { world.marks.boot(x, z, yaw, 0.02 + 0.012 * Math.min(1, v / 6)); if (v > 4) world.powder.lump(x, 0.03, z, -this.match.a[s].vx * 0.12, 1.1, -this.match.a[s].vz * 0.12, 3, 0.8, 0.02); if (v > 0.6) this.onStep(s as Side, x, z, v); };
    });
    world.guide.color(players[0].dye, players[1].dye);
  }

  dispose() { for (const q of this.players) this.world.scene.remove(q.figure.group); for (const v of [...this.views.values(), ...this.spare]) this.world.scene.remove(v.group); }

  private pose(a: Athlete): Pose { return { x: a.x, y: a.y, z: a.z, angle: a.swing ? a.swing.angle + a.swing.passes * TAU : 0 }; }

  /** Puts somebody somewhere, for a planned picture. */
  put(s: Side, x: number, z: number) { const a = this.match.a[s]; a.x = x; a.z = z; a.y = a.vx = a.vz = a.vy = 0; a.slide = -1; a.push = 0; a.fell = null; a.hands = 'free'; a.handsT = 0; Object.assign(this.was[s], this.pose(a)); Object.assign(this.now[s], this.pose(a)); }

  /** Stands still for a moment. */
  freeze(s: number) { this.stop = Math.max(this.stop, s); }

  /** One picture. now is the time of the page in milliseconds. */
  frame(now: number) {
    const dt = Math.min(now - (this.last || now), 100); this.last = now;
    if (!this.paused && !this.hold) this.advance(dt, now);
    this.draw(this.paused ? 0 : dt / 1000);
  }

  /** Moves the sport on by this many milliseconds. */
  advance(ms: number, now: number) {
    if (this.still) { if (!this.controls?.pressed) return; this.still = false; this.acc = STEP; }
    if (this.stop > 0) { const s = Math.min(this.stop, ms / 1000); this.stop -= s; ms -= s * 1000; }
    this.acc += ms * this.pace; this.real = now;
    while (this.acc >= STEP) {
      this.acc -= STEP; const until = this.real - this.acc / this.pace;
      this.step(until);
      if (this.stop > 0) break;
    }
  }

  private step(until: number) {
    const m = this.match, [p0, p1] = this.players;
    const i0 = p0.brain ? p0.brain.input(m) : this.controls!.step(until, this.input), i1 = p1.brain!.input(m);
    [this.was, this.now] = [this.now, this.was]; [this.ballWas, this.ballNow] = [this.ballNow, this.ballWas];
    for (const s of [0, 1] as const) this.ways[s] = m.a[s].swing?.way ?? this.ways[s];
    m.step(i0, i1); this.tape?.take(m, i0, i1); this.t += DT;
    for (const s of [0, 1] as const) Object.assign(this.now[s], this.pose(m.a[s]));
    this.ballNow.clear(); for (const b of m.balls) this.ballNow.set(b, new THREE.Vector3(b.x, b.y, b.z));
    for (const e of m.events) this.tell(e);
    for (const s of [0, 1] as const) { this.ground(m.a[s]); this.full(m.a[s]); }
    for (const b of m.balls) this.trail(b);
  }

  /** Goes on by so many steps at once, for a cut. */
  leap(steps: number) { for (let k = 0; k < steps; k++) this.step(0); this.acc = 0; }

  /** Something happened: shows it and passes it on. */
  tell(e: MatchEvent) { this.show(e); this.onEvent(e, this.match); }

  /** What bodies do to the snow. */
  private ground(a: Athlete) {
    const q = this.feet[a.side], { marks, powder } = this.world, dx = a.x - q.x, dz = a.z - q.z, d = Math.hypot(dx, dz), v = Math.hypot(a.vx, a.vz);
    if (a.hands === 'down' || d > 1) { q.x = a.x; q.z = a.z; return; }
    if (inAir(a)) { q.x = a.x; q.z = a.z; q.way = 0.5; return; }
    if (isSliding(a) || a.push > 0) {
      if (d < 0.03) return;
      const nx = -dz / d, nz = dx / d, off = isSliding(a) ? [0] : [-0.17, 0.17];
      for (const o of off) marks.groove(q.x + nx * o, q.z + nz * o, a.x + nx * o, a.z + nz * o, isSliding(a) ? 0.17 : 0.075, isSliding(a) ? 0.055 : 0.075);
      if (isSliding(a)) { powder.lump(a.x, 0.06, a.z, a.vx * 0.55, 1.3, a.vz * 0.55, 1, 1.5, 0.028); if (Math.random() < 0.3) powder.puff(a.x - a.vx * 0.02, 0.1, a.z, a.vx * 0.3, 0.5, a.vz * 0.3, 0.3, 0.5, 0.5); }
      else for (const o of off) powder.lump(a.x + nx * o, 0.05, a.z + nz * o + ahead(a.side) * -0.12, 0, 1.6, -ahead(a.side) * 2.2, 1, 1.1, 0.03);
      q.x = a.x; q.z = a.z; return;
    }
    q.way += d; q.x = a.x; q.z = a.z; if (this.players[a.side].figure.onStep) return;
    if (q.way > (v > 5 ? 0.86 : 0.6) && v > 0.8) {
      q.way = 0; q.side = -q.side; const n = Math.hypot(a.vx, a.vz) || 1, face = Math.atan2(ahead(a.side), 0) + (a.vx / n) * 0.5 * ahead(a.side) * -1;
      marks.boot(a.x + (-a.vz / n) * 0.11 * q.side, a.z + (a.vx / n) * 0.11 * q.side, face, 0.022 + 0.012 * Math.min(1, v / 6));
      if (v > 4) powder.lump(a.x, 0.03, a.z, -a.vx * 0.12, 1.1, -a.vz * 0.12, 3, 0.8, 0.02);
    }
  }

  /** Three dots full: dyed crumbs rise from the mitts until the special is used. The rival shows it as well. */
  private full(a: Athlete) {
    if (a.charge < POWER.need || a.hands === 'down' || Math.random() > 0.085) return; const b = this.match.held(a.side), f = ahead(a.side), x = b?.x ?? a.x + (Math.random() - 0.5) * 0.75, z = b?.z ?? a.z + f * 0.32, r = b ? radius(b.value) : 0.06;
    this.world.powder.lump(x + (Math.random() - 0.5) * r, (b?.y ?? a.y + 1.05) + r, z, a.vx * 0.8, 1.7, a.vz * 0.8, 1, 0.5, 0.024 + r * 0.03, this.players[a.side].dye, 1);
  }

  private trail(b: Ball) {
    if (b.state !== 'fly' || b.wait > 0) return;
    const p = this.ballWas.get(b), r = radius(b.value), { marks, powder } = this.world;
    // An Avalanche Snowball tears up the snow it flies over: a cloud along the ground, never in front of the ball.
    if (b.power === 'avalanche') { powder.lump(b.x + (Math.random() - 0.5) * r * 2, Math.max(0.05, b.y - r * 1.2), b.z, b.vx * 0.3, 0.1, b.vz * 0.3, 2, 1.1, 0.02 + r * 0.05); if (Math.random() < 0.3) powder.puff(b.x + (Math.random() - 0.5) * 0.4, 0.16, b.z, b.vx * 0.06, 0.45, b.vz * 0.06, 0.3 + r * 0.7, 0.5, 0.4); if (p && this.match.phase === 'rally') marks.groove(p.x, p.z, b.x, b.z, r * 0.8, 0.02 + r * 0.05); }
    if (p && b.y - r < 0.09 && this.match.phase === 'rally') marks.groove(p.x, p.z, b.x, b.z, r * 0.62, 0.03 + r * 0.05);
    if (b.y - r < 0.2 && b.kind === 'skim') powder.lump(b.x, 0.05, b.z, b.vx * 0.25, 1.4, b.vz * 0.25, 1, 1.4, 0.022);
    if (b.power !== 'crystal' && Math.random() < (b.rush > 1 ? 0.8 : 0.35)) powder.lump(b.x, b.y, b.z, b.vx * 0.55, 0.2, b.vz * 0.55, 1, 0.9, 0.012 + r * 0.02);
  }

  /** What an event looks like. */
  private show(e: MatchEvent) {
    const m = this.match, { marks, powder, banks } = this.world, cam = this.camera;
    if (e.t === 'catch') {
      const a = m.a[e.side], f = ahead(e.side), r = radius(e.value), mine = e.side === 0;
      powder.lump(e.x, e.y, e.z, 0, 0.8, f * 1.2, e.perfect ? 16 : 9 + e.value * 2, 2.2, 0.03 + r * 0.05, this.players[e.side === 0 ? 1 : 0].dye, 0.25);
      if (e.perfect) this.freeze(0.055 + e.value * 0.004); else { this.freeze(0.02 + e.value * 0.003); marks.pit(a.x, a.z, 0.35, 0.03); }
      if (mine) cam.knock(e.perfect ? 0.12 : 0.18 + e.value * 0.045, 0, 0, e.perfect ? 0.05 : 0.10 + e.value * 0.02);
    } else if (e.t === 'throw') {
      const b = m.balls.find((q) => q.by === e.side && q.state === 'fly'); if (b) powder.lump(b.x, b.y, b.z, b.vx * 0.35, 0.6, b.vz * 0.35, 7 + e.value, 1.6, 0.03);
      this.players[e.side].figure.heave?.(e.kind, this.ways[e.side]);
      if (e.side === 0) cam.knock(0.08 + e.value * 0.02, 0, 0, -0.05 - e.value * 0.012);
    } else if (e.t === 'bounce') {
      powder.lump(e.x, 0.05, e.z, 0, 2.2, 0, 12, 2.4, 0.045); powder.puff(e.x, 0.18, e.z, 0, 0.6, 0, 0.55, 0.55, 0.6); marks.pit(e.x, e.z, 0.42, 0.06);
    } else if (e.t === 'wall') {
      powder.lump(e.x, e.y, e.z, -Math.sign(e.x) * 1.6, 0.8, 0, 12, 1.8, 0.035);
    } else if (e.t === 'jump') { const a = m.a[e.side]; powder.lump(a.x, 0.04, a.z, 0, 1.2, 0, 8, 1.4, 0.03); marks.pit(a.x, a.z, 0.3, 0.035); }
    else if (e.t === 'land') { const a = m.a[e.side]; powder.lump(a.x, 0.04, a.z, 0, 1.1, 0, 14, 1.9, 0.035); powder.puff(a.x, 0.12, a.z, 0, 0.4, 0, 0.45, 0.5, 0.45); marks.pit(a.x, a.z, 0.4, 0.045); }
    else if (e.t === 'power') {
      // The ball turns special: its crust flies off.
      const r = radius(e.value); powder.lump(e.x, e.y, e.z, 0, 0.9, 0, 18 + e.value * 3, 2.6, 0.03 + r * 0.06, e.power === 'crystal' ? undefined : this.players[e.side].dye, 0.5); powder.puff(e.x, e.y, e.z, 0, 0.3, 0, r * 2.2, 0.4, 0.5); this.freeze(0.045); if (e.side === 0) cam.knock(0.12, 0, 0, 0.04);
    } else if (e.t === 'halt') {
      // Even the crumbs of its trail stop in the air.
      const b = m.balls.find((q) => q.wait > 0 && q.power === 'time'), r = radius(e.value); if (b) for (let k = 1; k < 15; k++) { const u = k * 0.011; powder.still(b.x - b.vx * u, b.y - b.vy * u, b.z - b.vz * u, POWER.beat, 2, r * 1.5, 0.018 + r * 0.045 * (1 - k / 18), this.players[e.side].dye, 0.45); }
    } else if (e.t === 'go') { powder.puff(e.x, e.y, e.z, 0, 0.2, 0, 0.5, 0.35, 0.45); cam.knock(0.1); }
    else if (e.t === 'grow') { const r = radius(e.value); powder.lump(e.x, e.y, e.z, 0, 0.7, 0, 10 + e.value, 2.4, 0.03 + r * 0.05); powder.puff(e.x, 0.2, e.z, 0, 0.6, 0, 0.5 + r, 0.45, 0.5); }
    else if (e.t === 'echo') powder.lump(e.x, e.y, e.z, 0, 0.8, ahead(e.side) * 3, 8, 1.5, 0.03, this.players[e.side].dye, 0.6);
    else if (e.t === 'fade') { powder.lump(e.x, e.y, e.z, 0, 0.8, -Math.sign(e.z) * 1.6, 14, 1.8, 0.04, this.players[e.side].dye, 0.6); powder.puff(e.x, e.y, e.z * 0.98, 0, 0.3, 0, 0.6, 0.45, 0.5); }
    else if (e.t === 'merge') {
      const b = m.held(e.side); powder.lump(e.x, e.y, e.z, 0, 1.2, 0, 14, 2, 0.035, this.players[b ? (e.side === 0 ? 1 : 0) : e.side].dye, 0.5); this.freeze(e.perfect ? 0.05 : 0.025); if (e.side === 0) cam.knock(0.14, 0, 0, 0.05);
    } else if (e.t === 'glass') { powder.lump(e.x, e.y, e.z * 0.99, 0, 1, -Math.sign(e.z) * 3, 14, 2, 0.04); this.world.later(() => banks[e.z > 0 ? 0 : 1].dent(this.world.r, e.x, e.y, 0.13)); cam.knock(0.12); }
    else if (e.t === 'shatter') { const r = radius(e.value); powder.lump(e.x, e.y, e.z, -e.vx * 0.2, 2, -e.vz * 0.18, 30 + e.value * 5, 3, 0.04 + r * 0.08, ICE); powder.puff(e.x, e.y, e.z, 0, 0.4, -e.vz * 0.05, 0.4 + r, 0.5, 0.5); cam.knock(0.2); }
    else if (e.t === 'point') this.burst(e);
    else if (e.t === 'fall') {
      const s = e.side, z = e.z; this.world.later(() => banks[s].shape(this.world.r, this.players[s].figure.group));
      powder.lump(e.x, 1.2, z * 0.985, 0, 1.6, -Math.sign(z) * 2.6, 46, 2.8, 0.085); for (let k = 0; k < 5; k++) powder.puff(e.x + (Math.random() - 0.5) * 1.6, 0.5 + Math.random() * 1.2, z * 0.98, (Math.random() - 0.5) * 2, 0.6, -Math.sign(z) * 2.2, 0.7, 0.75, 0.6);
      marks.heap(e.x, Math.sign(z) * 9.55, 0.75, 0.13); cam.knock(e.side === 0 ? 0.5 : 0.28);
    }
  }

  private burst(e: Extract<MatchEvent, { t: 'point' }>) {
    const m = this.match, { marks, powder, banks } = this.world, by = this.players[e.side], r = radius(e.value), { vx, vz } = e;
    const lost = m.a[e.side === 0 ? 1 : 0], n = 26 + e.value * 9;
    powder.lump(e.x, e.y, e.z, vx * 0.22, 1.9, vz * (e.why === 'past' ? -0.12 : 0.2), n, 3.1, 0.05 + r * 0.12, by.dye, 0.5);
    for (let k = 0; k < 3 + e.value * 0.5; k++) powder.puff(e.x + (Math.random() - 0.5) * r * 2, Math.max(0.2, e.y - 0.35) + (Math.random() - 0.5) * r, e.z, vx * 0.12 + (Math.random() - 0.5) * 2, 0.4, vz * 0.1 + (Math.random() - 0.5) * 2, 0.35 + r * 0.9, 0.5, 0.55);
    if (e.why === 'hit') { marks.splash(e.x + vx * 0.03, e.z + vz * 0.035, vx, vz, 0.7 + r * 2.6, by.dye); this.freeze(0.05 + e.value * 0.008); this.camera.knock(0.25 + e.value * 0.05); }
    else if (e.why === 'past') { this.world.later(() => banks[lost.side].dent(this.world.r, e.x, e.y, r)); marks.splash(e.x, Math.sign(e.z) * 9.3, -vx, -vz, 0.5 + r * 1.2, by.dye); this.camera.knock(0.1 + e.value * 0.02); }
    else marks.splash(e.x, e.z, 0, -ahead(lost.side), 0.5 + r * 1.8, by.dye);
  }

  private view(b: Ball): BallView {
    let v = this.views.get(b);
    if (!v) { v = this.spare.pop() ?? new BallView(this.world.sun); if (!v.group.parent) this.world.scene.add(v.group); v.fresh(); v.group.visible = true; this.views.set(b, v); }
    return v;
  }

  draw(dt: number) {
    const m = this.match, k = Math.min(1, this.acc / STEP), w = this.world;
    for (const s of [0, 1] as const) { const p = this.poses[s], a = this.was[s], b = this.now[s], d = Math.abs(a.x - b.x) + Math.abs(a.z - b.z) > 1 ? 1 : k; p.x = a.x + (b.x - a.x) * d; p.y = a.y + (b.y - a.y) * d; p.z = a.z + (b.z - a.z) * d; p.angle = Math.abs(b.angle - a.angle) > 1 ? b.angle : a.angle + (b.angle - a.angle) * d; }
    for (const [b, v] of this.views) if (!m.balls.includes(b)) { v.group.visible = false; this.spare.push(v); this.views.delete(b); }
    const at: [THREE.Vector3 | null, THREE.Vector3 | null] = [null, null], size = [0, 0];
    for (const b of m.balls) {
      const v = this.view(b), q = this.ballNow.get(b), o = this.ballWas.get(b); if (!q) continue;
      v.set(b.value, b.bands, [this.players[0].dye, this.players[1].dye]); v.as(b.echo ? 'ghost' : b.power === 'time' && b.rush > 1 ? 'snow' : b.power ?? 'snow', this.players[b.by].dye, b.power === 'time' && b.wait > 0 ? b.wait / POWER.beat : 1);
      this.v.copy(o ?? q).lerp(q, k);
      if (b.state === 'wait' || b.wait > 0) v.spin.set(0, 0.5, 0);
      else if (b.state === 'fly') { const r = radius(b.value); if (b.kind === 'skim' || b.bounces) v.spin.set(b.vz / r, 0, -b.vx / r); else v.spin.set(b.vz * 0.35, b.kind === 'curve' ? b.bendX * 0.9 * ahead(b.by) : 2, -b.vx * 0.35); }
      else if (b.state === 'held' && m.a[b.by].swing) v.spin.set(0, -(TAU / 0.6) * m.a[b.by].swing!.way * (right(b.by) * ahead(b.by) > 0 ? 1 : -1) * -1, 0); else v.spin.set(b.state === 'pack' ? 3 : 0, b.state === 'pack' ? 2 : 0, 0);
      v.update(this.v.x, this.v.y, this.v.z, dt); v.streak.update(v.mesh.position, v.mesh.scale.x, b.state === 'fly' && b.wait <= 0, b.power === 'crystal' ? ICE : this.players[b.by].dye, this.camera.cam.position, dt, b.rush > 1 ? 0.13 : 0.2); v.extras(this.camera.cam, dt, b.state === 'fly' ? 0.05 : 0.11);
      if (b.state === 'held' || b.state === 'pack') { at[b.by] = v.mesh.position; size[b.by] = v.mesh.scale.x; }
    }
    const seen = m.balls.find((b) => b.state === 'fly' && aimedAt(b) === 0) ?? m.balls.find((b) => b.state === 'fly') ?? m.balls[0], eyes = seen && this.views.get(seen) ? this.ball3.copy(this.views.get(seen)!.mesh.position) : null;
    for (const s of [0, 1] as const) this.players[s].figure.look = eyes ?? this.head[s === 0 ? 1 : 0].copy(this.players[s === 0 ? 1 : 0].figure.group.position).setY(1.4);
    for (const s of [0, 1] as const) {
      // Whoever the ball flies to gets ready for it.
      const a = m.a[s], b = m.phase === 'rally' ? m.balls.find((q) => (q.state === 'fly' || q.state === 'stuck') && aimedAt(q) === s) : undefined, eta = b ? w.guide.meets(a, b, m.t + (k - 1) * DT)?.eta ?? null : null, v = b && this.views.get(b);
      this.players[s].figure.coming = b && v && eta !== null && eta < 0.6 ? { p: v.mesh.position, r: v.mesh.scale.x, eta: Math.max(0, eta) } : null;
    }
    for (const s of [0, 1] as const) this.players[s].figure.update(m.a[s], this.poses[s], at[s], size[s], dt);
    const me = m.a[0], held = m.held(0), top = m.balls.reduce((q, b) => Math.max(q, b.value), 0), fallen = me.fell && me.fell.stage !== 'fly' ? me : null;
    const cam = this.camera; if (cam.mode === 'play' || cam.mode === 'bank') cam.mode = fallen && fallen.fell!.stage === 'lie' ? 'bank' : 'play';
    cam.update(this.poses[0], top, dt, fallen);
    const c = this.controls, flying = m.phase === 'rally' ? m.balls : []; c?.look();
    w.guide.update(me, m.a[1], held, flying, m.t + (k - 1) * DT, c?.aim ?? 0, dt, this.t, { path: !!c && !this.hold && this.guide.path && m.phase !== 'over', ring: this.guide.ring, aim: !!c && !this.hold && me.hands !== 'down' && m.phase !== 'over' });
    w.update(dt, this.camera.cam.position);
  }
}
