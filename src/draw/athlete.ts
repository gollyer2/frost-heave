import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { clone } from 'three/examples/jsm/utils/SkeletonUtils.js';
import { inAir, isSliding, type Athlete } from '../sim/athlete.ts';
import { ahead, right } from '../sim/court.ts';
import type { Kind } from '../sim/ball.ts';
import type { Figure, Pose as Place } from './figure.ts';
import { above, blend, Carry, limb, Moves, placeOf, Pose, sample, setWorldTurn, Tail, turnBone, type Clip } from './rig.ts';

const TAU = Math.PI * 2, LOOPS = new Set(['ready', 'stand', 'run_f', 'run_b', 'run_l', 'run_r', 'fall', 'pack', 'pushed', 'buried', 'swing_l', 'swing_r', 'swing_low_l', 'swing_low_r', 'swing_air_l', 'swing_air_r', 'laugh']);
/** Clips that go round only from here on: the first part leads in. */
const FROM: Record<string, number> = { give: 0.6 };
/** How fast each run was made for. */
const RUNS = { f: 7, b: 5.5, l: 6.5, r: 6.5 } as const;
const wrap = (a: number) => a - TAU * Math.round(a / TAU), ease = (u: number) => { const x = Math.min(1, Math.max(0, u)); return x * x * (3 - 2 * x); };

export type Who = 'you' | 'bruno' | 'sanna' | 'pim' | 'magnus' | 'oda';
/** How everybody is dressed and built. */
const DRESS: Record<Who, { head: string; extra?: string; bare?: boolean; stout?: number; slight?: number; size?: number }> = {
  you: { head: 'Head_You' }, bruno: { head: 'Head_Bruno', stout: 1, size: 1.03 }, sanna: { head: 'Head_Sanna', slight: 0.35 }, pim: { head: 'Head_Pim', slight: 0.9, size: 0.94 }, magnus: { head: 'Head_Magnus', stout: 0.55, size: 1.05 }, oda: { head: 'Head_Oda', extra: 'Extra_Oda', bare: true, stout: 0.35, size: 0.95 },
};

/** The people of the game and everything they can do, loaded once. */
/** How far somebody leans who bends a ball. */
const LEAN = 0.24;

export class Cast {
  model!: THREE.Object3D; anims!: THREE.AnimationClip[]; moves: Moves | null = null; private made = new Map<string, AthleteView>();
  async load(step?: (part: number) => void) {
    const l = new GLTFLoader(), part = [0, 0], one = (i: number) => (e: ProgressEvent) => { if (e.lengthComputable) { part[i] = e.loaded / e.total; step?.((part[0] * 5 + part[1]) / 6); } };
    const [a, m] = await Promise.all([l.loadAsync('models/athlete.glb', one(0)), l.loadAsync('models/moves.glb', one(1))]); this.model = a.scene; this.anims = m.animations;
    a.scene.traverse((o) => { const m = (o as THREE.Mesh).material as THREE.MeshStandardMaterial | undefined; for (const t of [m?.map, m?.normalMap, m?.roughnessMap]) if (t) t.anisotropy = 8; });
    return this;
  }
  make(who: Who, dye: THREE.Color, size = 1): AthleteView { return new AthleteView(this, who, dye, size); }
  /** The one and only of that name. */
  get(who: Who, dye: THREE.Color): AthleteView { let v = this.made.get(who); if (!v) this.made.set(who, (v = this.make(who, dye))); v.fresh(); return v; }
}

interface Foot { hip: THREE.Bone; knee: THREE.Bone; ankle: THREE.Bone; toe: THREE.Bone; on: boolean; x: number; z: number; ox: number; oz: number; step: number; fx: number; fz: number; lift: number; side: number }
interface Arm { up: THREE.Bone; low: THREE.Bone; hand: THREE.Bone; palm: THREE.Vector3; side: number; k: number }

/** A living athlete: takes what the sport says and turns it into a body. */
export class AthleteView implements Figure {
  group = new THREE.Group(); who: Who;
  /** Where the eyes go. */
  look: THREE.Vector3 | null = null;
  /** The ball that will be here in a moment. The mitts open towards it. */
  coming: { p: THREE.Vector3; r: number; eta: number } | null = null; private open = 0;
  /** Told whenever a boot is set down. */
  onStep: ((x: number, z: number, yaw: number, speed: number) => void) | null = null;
  /** A move for its own sake: joy, defeat, a wave. Ends as soon as there is something to do. */
  private free: { clip: string; t: number; loop: boolean } | null = null;
  private root: THREE.Object3D; private bones: THREE.Bone[] = []; private b: Record<string, THREE.Bone> = {}; private moves: Moves; private size: number;
  private low: Pose; private up: Pose; private tmp: Pose; private shown: Pose; private carryLow: Carry; private carryUp: Carry; private upper: number[]; private lower: number[];
  private keyLow = ''; private keyUp = ''; private upW = 0; private run = 0; private runW = 0; private idle = Math.random() * 2; private yaw = 0; private yawOff = 0; private yawT = 1; private airT = 0; private landT = 9; private thrown: { clip: string; t: number; kind: Kind } | null = null; private packT = 0; private pushT = 0;
  private feet: Foot[]; private arms: Arm[]; private tails: Tail[] = []; private was = new THREE.Vector3(); private vel = new THREE.Vector3(); private lean = new THREE.Vector3(); private tip = 0; private headYaw = 0; private headPitch = 0; private holding = false; private first = true; private wind = new THREE.Vector3(); private time = Math.random() * 9;
  private v = new THREE.Vector3(); private w = new THREE.Vector3(); private d = new THREE.Vector3(); private q = new THREE.Quaternion(); private q2 = new THREE.Quaternion(); private q3 = new THREE.Quaternion(); private grip = [0, 0];

  /** Arms straight out and legs together, 0 to 1: the letter T. */
  tee = 0; star = 0;

  constructor(cast: Cast, who: Who, dye: THREE.Color, size = 1) {
    this.who = who; const o = DRESS[who], keep = new Set(['Body', 'Mitts', o.bare ? '' : 'Scarf', o.head, o.extra ?? '']); this.size = (o.size ?? 1) * size;
    this.root = clone(cast.model); this.group.add(this.root); const drop: THREE.Object3D[] = [], names = ['Body', 'Mitts', 'Scarf', ...Object.values(DRESS).flatMap((q) => [q.head, q.extra ?? ''])];
    this.root.traverse((n) => {
      if ((n as THREE.Bone).isBone) { this.bones.push(n as THREE.Bone); this.b[n.name] = n as THREE.Bone; }
      const m = n as THREE.SkinnedMesh; if (!m.isMesh) return;
      let top: THREE.Object3D = m; while (top.parent && !names.includes(top.name)) top = top.parent;
      if (!keep.has(top.name)) { drop.push(m); return; }
      m.castShadow = true; m.receiveShadow = true; m.frustumCulled = false; const q = (m.material as THREE.MeshStandardMaterial).clone(); m.material = q;
      if (top.name === o.extra) q.side = THREE.DoubleSide; // The shawl is cloth: under a raised arm you see its inner side.
      if (q.name === 'dye') q.color.copy(dye).lerp(new THREE.Color('#ffffff'), 0.04); if (q.name === 'glass') q.envMapIntensity = 1.3;
      const k = m.morphTargetDictionary; if (k && m.morphTargetInfluences) for (const s of ['stout', 'slight'] as const) if (k[s] !== undefined) m.morphTargetInfluences[k[s]] = o[s] ?? 0;
    });
    for (const d of drop) d.removeFromParent();
    const n = this.bones.length; this.moves = cast.moves ??= new Moves(cast.anims, this.bones); this.low = new Pose(n); this.up = new Pose(n); this.tmp = new Pose(n); this.shown = new Pose(n);
    const isUp = (s: string) => /^(Spine|Chest|Neck|Head|Shoulder|UpperArm|LowerArm|Hand|Fingers|Thumb)/.test(s), isLow = (s: string) => /^(Hips|Thigh|Shin|Foot|Toe)/.test(s);
    this.upper = this.bones.flatMap((b, i) => (isUp(b.name) ? [i] : [])); this.lower = this.bones.flatMap((b, i) => (isLow(b.name) ? [i] : []));
    this.carryLow = new Carry(n, [...this.lower, ...this.upper], true); this.carryUp = new Carry(n, this.upper, false);
    this.feet = (['L', 'R'] as const).map((s, i) => ({ hip: this.b['Thigh' + s], knee: this.b['Shin' + s], ankle: this.b['Foot' + s], toe: this.b['Toe' + s], on: false, x: 0, z: 0, ox: 0, oz: 0, step: -1, fx: 0, fz: 0, lift: 0, side: i ? -1 : 1 }));
    this.arms = (['L', 'R'] as const).map((s, i) => ({ up: this.b['UpperArm' + s], low: this.b['LowerArm' + s], hand: this.b['Hand' + s], palm: new THREE.Vector3(0, 0.1, -0.05), side: i ? -1 : 1, k: 0 }));
    const has = (l: string[]) => l.map((k) => this.b[k]).filter(Boolean);
    if (!o.bare) this.tails.push(new Tail(has(['Scarf1', 'Scarf2', 'Scarf3', 'Scarf4']), { stiff: 34, drag: 3.4, keep: this.b.Chest, r: 0.2 })); if (who === 'sanna' || who === 'oda') this.tails.push(new Tail(has(['Braid1', 'Braid2', 'Braid3']), { stiff: 30, drag: 6, keep: this.b.Chest, r: 0.19, air: 0.15, fall: 22 }));
    this.root.scale.setScalar(this.size);
  }

  private clip(n: string): Clip { return this.moves.clips.get(n) ?? this.moves.clips.get('ready')!; }
  has(n: string) { return this.moves.clips.has(n); }

  /** The ball has just left the mitts. */
  heave(kind: Kind, way: number) { const s = way > 0 ? '_r' : '_l'; this.thrown = { clip: kind === 'lob' ? 'throw_lob' : kind === 'smash' ? 'throw_smash' : kind === 'skim' ? 'throw_skim' + s : 'throw_drive' + s, t: 0, kind }; }
  play(clip: string, loop = false) { if (this.has(clip)) this.free = { clip, t: 0, loop }; }
  rest() { this.free = null; }
  /** The same person at another age. */
  grow(size: number) { this.size = size; this.root.scale.setScalar(size); }
  /** Forgets everything that went on before. */
  fresh() { this.first = true; this.free = null; this.thrown = null; this.look = null; this.coming = null; this.open = 0; this.onStep = null; this.keyLow = this.keyUp = ''; this.upW = this.runW = 0; this.landT = 9; for (const f of this.feet) { f.on = false; f.step = -1; f.ox = f.oz = f.lift = 0; } }

  /** Everything the body does right now: one move for all of it, perhaps another for what is above the hips. */
  private pick(a: Athlete, p: Place, dt: number, v: number): { low: string; t: number; up: string; ut: number; fade: number; turn: number } {
    const f = ahead(a.side), r = right(a.side), air = inAir(a), sliding = isSliding(a), base = f < 0 ? Math.PI : 0;
    this.airT = air ? this.airT + dt : 0; if (air) this.landT = 0; else this.landT += dt; if (this.thrown) { this.thrown.t += dt; if (this.thrown.t > 0.5 || a.hands !== 'free') this.thrown = null; }
    const out = { low: 'move', t: 0, up: '', ut: 0, fade: 0.11, turn: base };
    if (a.hands === 'down') {
      const q = a.fell!; if (q.stage === 'fly') { out.low = 'hit'; out.t = Math.min(1, a.handsT / q.T) * this.clip('hit').len; out.fade = 0.05; } else if (q.stage === 'lie') { out.low = 'buried'; out.t = a.handsT; out.fade = 0.12; } else { out.low = 'climb'; this.packT += dt; out.t = this.packT; out.fade = 0.16; }
      if (q.stage !== 'climb') this.packT = 0; this.free = null; return out;
    }
    if (a.hands === 'pack') { this.free = null; const t = a.handsT, n = this.clip('pack_in').len; out.low = t < n ? 'pack_in' : 'pack'; out.t = t < n ? t : t - n; return out; }
    if (a.hands === 'hold' && a.push > 0) { this.free = null; this.pushT = a.pushT; out.low = 'pushed'; out.t = a.pushT; out.fade = 0.07; return out; }
    if (a.hands === 'hold' && a.swing) {
      this.free = null; const w = a.swing.way, s = w > 0 ? '_r' : '_l'; out.low = (air ? 'swing_air' : sliding ? 'swing_low' : 'swing') + s; out.t = (((p.angle / TAU) % 1) + 1) % 1; out.turn = base - p.angle * w; out.fade = 0.12; return out;
    }
    if (this.free && (v > 0.6 || air || sliding || a.hands !== 'free')) this.free = null;
    const slip = () => { const s = a.slideX * r > 0 ? '_r' : '_l'; return 'reach_slip' + s; };
    if (sliding) {
      const side = a.slideX * r, front = a.slideZ * f, ph = Math.atan2(side, front), k = Math.abs(ph) < Math.PI / 4 ? 0 : Math.abs(ph) > (3 * Math.PI) / 4 ? Math.sign(ph) * Math.PI : (Math.sign(ph) * Math.PI) / 2;
      out.low = 'slide_' + (k === 0 ? 'f' : Math.abs(k) > 2 ? 'b' : k > 0 ? 'r' : 'l'); out.t = a.slide; out.turn = base - wrap(ph - k); out.fade = 0.08;
    } else if (air) { const n = this.clip('jump').len; out.low = this.airT < n ? 'jump' : 'fall'; out.t = this.airT < n ? this.airT : this.airT - n; out.fade = 0.08; }
    else if (this.landT < 0.26 && v < 2.5) { out.low = 'land'; out.t = this.landT; out.fade = 0.05; }
    if (this.thrown) {
      const q = this.thrown, whole = q.kind === 'lob' || q.kind === 'smash' ? air : q.kind === 'skim' ? sliding : v < 1.6 || q.t < 0.1; if (whole) { out.low = q.clip; out.t = q.t; out.turn = base; out.fade = 0.05; } else if (q.t < 0.4) { out.up = q.clip; out.ut = q.t; }
    } else if (a.hands === 'reach') { out.up = sliding ? (this.look && (this.look.z - a.z) * f < 0.1 ? slip() : 'reach_low') : air ? 'reach_air' : 'reach'; out.ut = a.handsT * 1.6; }
    else if (this.free) { out.low = this.free.clip; out.t = this.free.t; this.free.t += dt; const from = FROM[this.free.clip], len = this.clip(this.free.clip).len; if (this.free.loop && from !== undefined && this.free.t > len) this.free.t -= len - from; if (!this.free.loop && this.free.t > this.clip(this.free.clip).len) this.free = null; out.fade = 0.2; }
    return out;
  }

  /** Standing and running in all directions, legs as fast as the ground goes by. */
  private moving(out: Pose, fw: number, sd: number, v: number, dt: number) {
    this.idle += dt; sample(this.clip('ready'), this.idle, true, out);
    const want = ease((v - 0.35) / 2.2); this.runW += (want - this.runW) * (1 - Math.exp(-dt * 22)); if (this.runW < 0.004) { this.runW = 0; this.run = 0; return; }
    const w = { f: Math.max(0, fw), b: Math.max(0, -fw), l: Math.max(0, -sd), r: Math.max(0, sd) }, n = w.f + w.b + w.l + w.r || 1; let sum = 0, per = 0;
    for (const k of ['f', 'b', 'l', 'r'] as const) { w[k] /= n; per += w[k] / (RUNS[k] * this.size * this.clip('run_' + k).len); }
    this.run = (this.run + v * per * dt) % 1; let first = true;
    for (const k of ['f', 'b', 'l', 'r'] as const) { if (w[k] < 0.01) continue; const c = this.clip('run_' + k); sample(c, this.run * c.len, true, first ? this.tmp : this.up); sum += w[k]; if (!first) blend(this.tmp, this.up, w[k] / sum); first = false; }
    blend(out, this.tmp, this.runW);
  }

  update(a: Athlete, p: Place, ball: THREE.Vector3 | null, size: number, dt: number) {
    const f = ahead(a.side), r = right(a.side), g = this.group, k = 1 - Math.exp(-Math.min(dt, 0.05) * 30);
    if (this.first || Math.hypot(p.x - this.was.x, p.z - this.was.z) > 1.2) { this.was.set(p.x, p.y, p.z); this.vel.set(0, 0, 0); for (const t of this.tails) t.reset(); }
    if (dt > 0) { this.d.set((p.x - this.was.x) / dt, 0, (p.z - this.was.z) / dt); this.was.set(p.x, p.y, p.z); this.v.copy(this.vel); this.vel.lerp(this.d, k); this.v.subVectors(this.vel, this.v).divideScalar(dt); this.lean.lerp(this.v.clampLength(0, 40), 1 - Math.exp(-dt * 9)); }
    const run = a.hands !== 'down' && a.push <= 0, vx = run ? a.vx : 0, vz = run ? a.vz : 0, v = Math.hypot(vx, vz), now = this.pick(a, p, dt, v), c = now.low === 'move' ? null : this.clip(now.low);

    // The body.
    if (c) sample(c, now.low.startsWith('swing') ? now.t * c.len : now.t, LOOPS.has(now.low), this.low); else this.moving(this.low, (vz * f) / (v || 1), (vx * r) / (v || 1), v, dt);
    if (!c && now.low === 'move') { /* legs keep their own time */ } else if (now.low !== 'move') this.runW = Math.max(0, this.runW - dt * 5);
    const kindLow = now.low.replace(/^(swing)_(low|air)?_?/, '$1_$2');
    if (this.first) this.shown.copy(this.low);
    if (kindLow !== this.keyLow) { this.carryLow.start(this.shown, this.low, now.fade); this.yawOff = this.first ? 0 : wrap(this.yaw - now.turn); this.yawT = 0; this.keyLow = kindLow; }
    this.carryLow.apply(this.low, dt);
    // What the arms do on top of running legs.
    const wantUp = now.up ? 1 : 0; if (now.up) { sample(this.clip(now.up), now.ut, false, this.up); if (now.up !== this.keyUp) { this.carryUp.start(this.shown, this.up, 0.06); this.keyUp = now.up; } this.carryUp.apply(this.up, dt); }
    this.upW += (wantUp - this.upW) * (1 - Math.exp(-dt * (wantUp ? 40 : 11))); if (this.upW < 0.01) { this.upW = 0; if (!now.up) this.keyUp = ''; }
    if (this.upW > 0 && this.keyUp) { if (!now.up) sample(this.clip(this.keyUp), 9, false, this.up); above(this.low, this.up, this.upper, this.moves.at.get('Hips')!, this.moves.at.get('Spine')!, this.upW); }
    this.shown.copy(this.low); const q = this.low.q; this.bones.forEach((b, i) => { if (!/^(Scarf|Braid|Root)/.test(b.name)) b.quaternion.set(q[i * 4], q[i * 4 + 1], q[i * 4 + 2], q[i * 4 + 3]); }); this.b.Hips.position.set(this.low.h[0], this.low.h[1], this.low.h[2]);

    // Where it stands and which way it faces; a start or a stop tilts it.
    this.yawT += dt; const yo = this.yawOff * (1 - ease(this.yawT / 0.13)); this.yaw = now.turn + yo; g.position.set(p.x, p.y, p.z); g.rotation.set(0, 0, 0);
    const tilt = now.low === 'move' && !this.free ? 0.0042 : 0; this.q.setFromAxisAngle(this.w.set(this.lean.z, 0, -this.lean.x).normalize(), Math.min(0.16, this.lean.length() * tilt)); if (!Number.isFinite(this.q.x)) this.q.identity(); this.q2.setFromAxisAngle(this.w.set(0, 1, 0), this.yaw);
    // Leaning out to one side: that is where the ball will bend to.
    this.tip += ((a.push > 0 ? 0 : a.lean) - this.tip) * (1 - Math.exp(-dt * 20)); if (Math.abs(this.tip) > 0.01) { this.q3.setFromAxisAngle(this.w.set(0, 0, 1), -this.tip * LEAN); this.q.premultiply(this.q3); }
    g.quaternion.copy(this.q).multiply(this.q2); g.updateMatrixWorld(true);

    const ground = p.y < 0.01 && a.hands !== 'down' && !isSliding(a) && !now.low.startsWith('swing_low') && !now.low.startsWith('throw_skim') && !now.low.startsWith('pack');
    this.plant(ground, v, vx, vz, dt, now.low.startsWith('swing'));
    this.watch(a, now.low, dt);
    if (this.tee > 0 || this.star > 0) this.letter();
    if (!ball) this.await(a, dt);
    this.hands(ball, size, dt, g.position, a);
    this.time += dt; this.wind.set(Math.sin(this.time * 1.3) * 1.2 + 1.5, 0, Math.sin(this.time * 0.9 + 2) * 0.9); for (const t of this.tails) t.update(Math.min(dt, 0.05), this.wind);
    this.first = false;
  }

  /** Arms out and legs together for a T, or everything spread like a star. */
  private letter() {
    const k = Math.max(this.tee, this.star), st = this.star / (k || 1), side = this.d.set(1, 0, 0).applyQuaternion(this.group.quaternion).clone(), top = new THREE.Vector3(0, 1, 0).applyQuaternion(this.group.getWorldQuaternion(new THREE.Quaternion())), to = new THREE.Vector3(), from = new THREE.Vector3(), wide = 0.54 - 0.13 * st, up = 0.36 * st, legs = 0.27 * st - 0.03 * (1 - st);
    if (this.group.parent) side.applyQuaternion(this.group.parent.getWorldQuaternion(this.q));
    this.arms.forEach((m) => { placeOf(m.up, to).addScaledVector(side, m.side * wide * this.size).addScaledVector(top, up * this.size); placeOf(m.hand, from); limb(m.up, m.low, m.hand, from.lerp(to, k)); });
    this.feet.forEach((q) => { placeOf(q.hip, to).addScaledVector(side, q.side * legs * this.size).addScaledVector(top, -0.76 * this.size); placeOf(q.ankle, from); limb(q.hip, q.knee, q.ankle, from.lerp(to, k)); });
  }

  /** Boots stay where they were set down, until the leg would have to stretch; then they take a step. */
  private plant(ground: boolean, v: number, vx: number, vz: number, dt: number, turning: boolean) {
    const far = turning ? 0.24 : 0.3, T = Math.max(0.1, 0.17 - v * 0.012), y0 = this.group.position.y;
    for (const q of this.feet) {
      placeOf(q.toe, this.v); const x = this.v.x, z = this.v.z, down = ground && this.v.y - y0 < 0.06 * this.size, other = this.feet[q.side > 0 ? 1 : 0], fresh = () => { q.on = true; q.x = x + q.ox; q.z = z + q.oz; this.onStep?.(q.x, q.z, this.footYaw(q), v); };
      if (!ground) { q.on = false; q.step = -1; const e = Math.exp(-dt * 16); q.ox *= e; q.oz *= e; q.lift *= e; }
      else if (q.step >= 0) {
        q.step += dt / T; const u = ease(q.step), lx = Math.max(-0.2, Math.min(0.2, vx * T * 0.55)), lz = Math.max(-0.2, Math.min(0.2, vz * T * 0.55)); q.ox = q.fx + (lx - q.fx) * u; q.oz = q.fz + (lz - q.fz) * u; q.lift = Math.sin(Math.PI * Math.min(1, q.step)) * (0.07 + v * 0.008);
        if (q.step >= 1) { q.step = -1; q.lift = 0; if (down) fresh(); }
      } else if (down) {
        if (!q.on) fresh();
        q.ox = q.x - x; q.oz = q.z - z; q.lift = 0; const d = Math.hypot(q.ox, q.oz);
        if (d > far && (other.step < 0 || other.step > 0.7 || d > far * 1.8)) { q.step = 0; q.fx = q.ox; q.fz = q.oz; q.on = false; }
      } else { q.on = false; const e = Math.exp(-dt * 13); q.ox *= e; q.oz *= e; q.lift *= e; }
      if (Math.abs(q.ox) + Math.abs(q.oz) + q.lift < 1e-3) continue;
      placeOf(q.ankle, this.w); q.ankle.getWorldQuaternion(this.q); this.w.x += q.ox; this.w.z += q.oz; this.w.y += q.lift; limb(q.hip, q.knee, q.ankle, this.w); setWorldTurn(q.ankle, this.q);
    }
  }
  private footYaw(q: Foot) { placeOf(q.ankle, this.w); placeOf(q.toe, this.d); this.d.sub(this.w); return Math.atan2(this.d.z, this.d.x); }

  /** Eyes on the ball. */
  private watch(a: Athlete, low: string, dt: number) {
    let yaw = 0, pitch = 0; const busy = a.hands === 'hold' || a.hands === 'down' || a.hands === 'pack' || (!!this.free && this.free.clip !== 'stand') || low.startsWith('throw');
    if (this.look && !busy) { this.b.Chest.getWorldQuaternion(this.q).invert(); placeOf(this.b.Head, this.v); this.d.copy(this.look).sub(this.v); if (this.d.length() > 0.5) { this.d.applyQuaternion(this.q); yaw = Math.max(-1.1, Math.min(1.1, Math.atan2(this.d.x, this.d.z))) * 0.75; pitch = Math.max(-0.5, Math.min(0.6, Math.atan2(this.d.y, Math.hypot(this.d.x, this.d.z)))) * 0.6; } }
    const k = 1 - Math.exp(-dt * 12); this.headYaw += (yaw - this.headYaw) * k; this.headPitch += (pitch - this.headPitch) * k; if (Math.abs(this.headYaw) + Math.abs(this.headPitch) < 0.005) return;
    this.b.Chest.getWorldQuaternion(this.q); this.w.set(0, 1, 0).applyQuaternion(this.q); this.q2.setFromAxisAngle(this.w, this.headYaw * 0.4); turnBone(this.b.Neck, this.q2); this.q2.setFromAxisAngle(this.w, this.headYaw * 0.6); turnBone(this.b.Head, this.q2);
    this.b.Head.getWorldQuaternion(this.q); this.w.set(1, 0, 0).applyQuaternion(this.q); this.q2.setFromAxisAngle(this.w, -this.headPitch); turnBone(this.b.Head, this.q2);
  }

  /** Gets ready for a ball that is on its way: arms out to where it will be, palms towards it. */
  private await(a: Athlete, dt: number) {
    const c = this.coming, want = c && (a.hands === 'free' || a.hands === 'reach') && !this.thrown && !this.free ? ease(1 - (c.eta - 0.06) / 0.42) * (a.hands === 'reach' ? 0.95 : 0.8) : 0; this.open += (want - this.open) * (1 - Math.exp(-dt * (want > this.open ? 20 : 12))); if (this.open < 0.01 || !c) return;
    const [l, r] = this.arms, S = placeOf(l.up, new THREE.Vector3()).lerp(placeOf(r.up, this.w), 0.5), to = this.d.copy(c.p).sub(S), far = to.length() || 1, dir = to.clone().divideScalar(far), half = Math.min(0.34, c.r * 0.75 + 0.07) * this.size, mid = S.clone().addScaledVector(dir, Math.min(far - c.r * 0.5, 0.5 * this.size));
    const out = new THREE.Vector3().crossVectors(dir, new THREE.Vector3(0, 1, 0)); if (out.lengthSq() < 0.05) return; out.normalize(); const ls = placeOf(l.up, this.v).sub(S).dot(out) > 0 ? 1 : -1;
    for (const m of this.arms) {
      const s = (m === l ? ls : -ls), from = placeOf(m.hand, new THREE.Vector3()), goal = mid.clone().addScaledVector(out, s * half); m.hand.getWorldQuaternion(this.q);
      const palm = new THREE.Vector3(0, 0, -1).applyQuaternion(this.q), face = dir.clone().multiplyScalar(0.75).addScaledVector(out, -s * 0.66).normalize(); this.q2.setFromUnitVectors(palm, face); const turned = this.q2.multiply(this.q).clone();
      limb(m.up, m.low, m.hand, from.lerp(goal, this.open)); setWorldTurn(m.hand, this.q.slerp(turned, this.open * 0.7));
    }
  }

  /** Both mitts on the ball, whatever size it is. */
  private hands(ball: THREE.Vector3 | null, size: number, dt: number, at: THREE.Vector3, a: Athlete) {
    const swing = !!ball && a.hands === 'hold' && a.push <= 0, R0 = a.hands === 'pack' ? 0.16 : 0.3;
    this.arms.forEach((m, i) => {
      const want = ball ? 1 : 0; this.grip[i] += (want - this.grip[i]) * (1 - Math.exp(-dt * (ball ? 45 : 60))); if (!ball) { if (this.grip[i] < 0.02) this.grip[i] = 0; return; }
      const w = this.grip[i]; m.hand.updateWorldMatrix(true, false); this.v.copy(m.palm).multiplyScalar(1).applyMatrix4(m.hand.matrixWorld);
      // In the move itself the ball is a little one at a known place; the mitts keep their side of it.
      const b0 = this.w.set(0, a.hands === 'pack' ? 0.62 : a.push > 0 ? 1.1 : isSliding(a) ? 0.42 : inAir(a) ? 1.15 : 1, a.hands === 'pack' ? 0.42 : a.push > 0 ? 0.52 : isSliding(a) ? 0.68 : inAir(a) ? 0.6 : 0.66).multiplyScalar(this.size).applyMatrix4(this.group.matrixWorld);
      const d = this.d.subVectors(this.v, b0); if (d.lengthSq() < 1e-5) d.set(m.side, 0, 0); const was = d.clone().normalize(), pad = Math.max(0.005, Math.min(0.06, d.length() - R0 * this.size)); d.copy(was);
      const body = new THREE.Vector3(at.x - ball.x, 0.15, at.z - ball.z).normalize(), sh = placeOf(m.up, new THREE.Vector3()), reach = m.up.position.length() * 0 + 0.62 * this.size, to = new THREE.Vector3();
      for (let n = 0; n < 9; n++) { to.copy(ball).addScaledVector(d, size + pad); if (to.distanceTo(sh) < reach) break; d.lerp(body, 0.16).normalize(); }
      m.hand.getWorldQuaternion(this.q); this.q2.setFromUnitVectors(was, d); const turned = this.q2.clone().multiply(this.q), wrist = placeOf(m.hand, new THREE.Vector3()).sub(this.v).applyQuaternion(this.q2).add(to);
      const from = placeOf(m.hand, new THREE.Vector3()); wrist.lerpVectors(from, wrist, w); limb(m.up, m.low, m.hand, wrist); setWorldTurn(m.hand, this.q.slerp(turned, w));
    });
    this.holding = swing;
  }

  get isHolding() { return this.holding; }
}
