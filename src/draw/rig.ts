import * as THREE from 'three';

/** A clip read out sixty times a second: a turn for every bone and the place of the hips. */
export interface Clip { len: number; n: number; q: Float32Array; h: Float32Array }

/** All moves, in the order of one skeleton. */
export class Moves {
  bones: string[]; at = new Map<string, number>(); clips = new Map<string, Clip>(); rest: Float32Array;
  constructor(anims: THREE.AnimationClip[], bones: THREE.Bone[]) {
    this.bones = bones.map((b) => b.name); this.bones.forEach((n, i) => this.at.set(n, i));
    this.rest = new Float32Array(bones.length * 4); bones.forEach((b, i) => b.quaternion.toArray(this.rest, i * 4));
    const hips = bones[this.at.get('Hips')!].position;
    for (const c of anims) {
      const n = Math.max(2, Math.round(c.duration * 60) + 1), q = new Float32Array(n * bones.length * 4), h = new Float32Array(n * 3);
      for (let f = 0; f < n; f++) { q.set(this.rest, f * bones.length * 4); hips.toArray(h, f * 3); }
      for (const t of c.tracks) {
        const dot = t.name.lastIndexOf('.'), i = this.at.get(t.name.slice(0, dot)), what = t.name.slice(dot + 1), rot = what === 'quaternion';
        if (i === undefined || (!rot && !(what === 'position' && this.bones[i] === 'Hips'))) continue;
        const w = rot ? 4 : 3, buf = new Float32Array(w), ip = (t as unknown as { createInterpolant(r: Float32Array): THREE.Interpolant }).createInterpolant(buf);
        for (let f = 0; f < n; f++) { const v = ip.evaluate(Math.min((f / (n - 1)) * c.duration, c.duration)); if (rot) q.set(v.slice(0, 4), (f * bones.length + i) * 4); else h.set(v.slice(0, 3), f * 3); }
      }
      this.clips.set(c.name, { len: c.duration, n, q, h });
    }
  }
}

export class Pose {
  q: Float32Array; h = new Float32Array(3);
  constructor(n: number) { this.q = new Float32Array(n * 4); }
  copy(p: Pose) { this.q.set(p.q); this.h.set(p.h); }
}

/** a towards b by w, into out: the short way round. */
function mixQ(out: Float32Array, o: number, a: Float32Array, i: number, b: Float32Array, j: number, w: number) {
  const s = a[i] * b[j] + a[i + 1] * b[j + 1] + a[i + 2] * b[j + 2] + a[i + 3] * b[j + 3] < 0 ? -w : w, v = 1 - w;
  const x = a[i] * v + b[j] * s, y = a[i + 1] * v + b[j + 1] * s, z = a[i + 2] * v + b[j + 2] * s, k = a[i + 3] * v + b[j + 3] * s, n = 1 / (Math.hypot(x, y, z, k) || 1);
  out[o] = x * n; out[o + 1] = y * n; out[o + 2] = z * n; out[o + 3] = k * n;
}
/** a after b. */
function mul(out: Float32Array, o: number, a: Float32Array, i: number, b: Float32Array, j: number, inv = false) {
  const ax = a[i], ay = a[i + 1], az = a[i + 2], aw = a[i + 3], s = inv ? -1 : 1, bx = b[j] * s, by = b[j + 1] * s, bz = b[j + 2] * s, bw = b[j + 3];
  out[o] = ax * bw + aw * bx + ay * bz - az * by; out[o + 1] = ay * bw + aw * by + az * bx - ax * bz; out[o + 2] = az * bw + aw * bz + ax * by - ay * bx; out[o + 3] = aw * bw - ax * bx - ay * by - az * bz;
}

export function sample(c: Clip, t: number, loop: boolean, out: Pose) {
  const u = loop ? ((((t / c.len) % 1) + 1) % 1) * (c.n - 1) : Math.min(Math.max(t / c.len, 0), 1) * (c.n - 1), f = Math.min(Math.floor(u), c.n - 2), w = u - f, m = out.q.length, a = f * m, b = a + m;
  for (let i = 0; i < m; i += 4) mixQ(out.q, i, c.q, a + i, c.q, b + i, w);
  for (let k = 0; k < 3; k++) out.h[k] = c.h[f * 3 + k] * (1 - w) + c.h[f * 3 + 3 + k] * w;
}
export function blend(out: Pose, p: Pose, w: number) {
  if (w <= 0) return; for (let i = 0; i < out.q.length; i += 4) mixQ(out.q, i, out.q, i, p.q, i, w); for (let k = 0; k < 3; k++) out.h[k] += (p.h[k] - out.h[k]) * w;
}
const ONE = new Float32Array([0, 0, 0, 1]);

/** Carries what was on screen over into a new move and lets it fade, so that nothing ever jumps. */
export class Carry {
  private off: Float32Array; private h = new Float32Array(3); private t = 1; private T = 0.1; private of: number[]; private hips: boolean;
  constructor(n: number, of: number[], hips: boolean) { this.off = new Float32Array(n * 4); this.of = of; this.hips = hips; }
  start(shown: Pose, now: Pose, T: number) { this.t = 0; this.T = T; for (const i of this.of) mul(this.off, i * 4, shown.q, i * 4, now.q, i * 4, true); if (this.hips) for (let k = 0; k < 3; k++) this.h[k] = shown.h[k] - now.h[k]; }
  apply(p: Pose, dt: number) {
    if (this.t >= this.T) return; this.t += dt; const u = Math.min(1, this.t / this.T), w = 1 - u * u * (3 - 2 * u); if (w <= 0) return;
    const o = new Float32Array(4); for (const i of this.of) { mixQ(o, 0, ONE, 0, this.off, i * 4, w); mul(p.q, i * 4, o, 0, p.q, i * 4); } if (this.hips) for (let k = 0; k < 3; k++) p.h[k] += this.h[k] * w;
  }
}
/** Lets the body above the hips of `up` sit on the hips of `out` without turning along with them. */
export function above(out: Pose, up: Pose, of: number[], hips: number, spine: number, w: number) {
  if (w <= 0) return; const a = new Float32Array(4), b = new Float32Array(4), inv = new Float32Array([-out.q[hips * 4], -out.q[hips * 4 + 1], -out.q[hips * 4 + 2], out.q[hips * 4 + 3]]);
  mul(a, 0, up.q, hips * 4, up.q, spine * 4); mul(b, 0, inv, 0, a, 0);
  for (const i of of) if (i === spine) mixQ(out.q, i * 4, out.q, i * 4, b, 0, w); else mixQ(out.q, i * 4, out.q, i * 4, up.q, i * 4, w);
}

const A = new THREE.Vector3(), B = new THREE.Vector3(), C = new THREE.Vector3(), X = new THREE.Vector3(), Y = new THREE.Vector3(), Z = new THREE.Vector3(), AX = new THREE.Vector3();
const Q = new THREE.Quaternion(), R = new THREE.Quaternion(), P = new THREE.Quaternion(), W = new THREE.Quaternion();
export const placeOf = (o: THREE.Object3D, v: THREE.Vector3) => v.setFromMatrixPosition(o.matrixWorld);
/** Turns a bone by a turn given in the world, and everything on it along. */
export function turnBone(b: THREE.Object3D, by: THREE.Quaternion) { b.getWorldQuaternion(W).premultiply(by); b.parent!.getWorldQuaternion(P).invert(); b.quaternion.copy(P.multiply(W)); b.updateWorldMatrix(false, true); }
export function setWorldTurn(b: THREE.Object3D, q: THREE.Quaternion) { b.parent!.getWorldQuaternion(P).invert(); b.quaternion.copy(P.multiply(q)); b.updateWorldMatrix(false, true); }

/** Two bones bend in the plane they already bend in, until the end of the second one is at `to`. */
export function limb(upper: THREE.Object3D, lower: THREE.Object3D, end: THREE.Object3D, to: THREE.Vector3, hint?: THREE.Vector3) {
  placeOf(upper, A); placeOf(lower, B); placeOf(end, C);
  const ab = A.distanceTo(B), bc = B.distanceTo(C), at = Math.min(Math.max(A.distanceTo(to), Math.abs(ab - bc) + 1e-3), (ab + bc) * 0.9995), ac = A.distanceTo(C);
  const ang = (o: number, p: number, q: number) => Math.acos(Math.min(1, Math.max(-1, (o * o + p * p - q * q) / (2 * o * p))));
  X.subVectors(C, A); Y.subVectors(B, A); AX.crossVectors(X, Y); if (AX.lengthSq() < 1e-8) AX.copy(hint ?? AX.set(1, 0, 0)); AX.normalize();
  const da = ang(ab, at, bc) - ang(ab, ac, bc), db = ang(ab, bc, at) - ang(ab, bc, ac);
  Q.setFromAxisAngle(AX, da); turnBone(upper, Q); Q.setFromAxisAngle(AX, db);
  // The axis has not moved: both turns lie in the same plane, and opening the elbow goes on in the same direction.
  turnBone(lower, Q); placeOf(end, C); X.subVectors(C, A).normalize(); Z.subVectors(to, A).normalize(); R.setFromUnitVectors(X, Z); turnBone(upper, R);
}

/** A tail of cloth or hair: every joint falls, swings and stays outside the body. */
interface Hang { stiff: number; drag: number; keep: THREE.Bone | null; r: number; /** How much of the drag comes from the air (1, a scarf) and not from the thing itself (0, a rope). */ air?: number; /** How hard it is pulled down. */ fall?: number }
export class Tail {
  private j: { b: THREE.Bone; rest: THREE.Quaternion; tip: THREE.Vector3; v: THREE.Vector3; at: THREE.Vector3; len: number; dir: THREE.Vector3 }[]; private o: Hang; private left = 0; private go = new THREE.Vector3();
  constructor(bones: THREE.Bone[], o: Hang) {
    this.o = o; this.j = bones.map((b, i) => { const n = bones[i + 1]; const d = n ? n.position.clone() : new THREE.Vector3(0, bones[i].position.length(), 0); return { b, rest: b.quaternion.clone(), tip: new THREE.Vector3(NaN), v: new THREE.Vector3(), at: new THREE.Vector3(), len: d.length(), dir: d.clone().normalize() }; });
  }
  reset() { for (const q of this.j) q.tip.x = NaN; }
  update(dt: number, wind: THREE.Vector3) {
    this.left = Math.min(this.left + dt, 0.05); const H = 1 / 120, steps = Math.floor(this.left / H); this.left -= steps * H;
    for (const q of this.j) {
      q.b.quaternion.copy(q.rest); q.b.updateWorldMatrix(false, true); placeOf(q.b, A); q.b.getWorldQuaternion(W); X.copy(q.dir).applyQuaternion(W); Y.copy(A).addScaledVector(X, q.len);
      if (Number.isNaN(q.tip.x) || q.tip.distanceTo(A) > 2) { q.tip.copy(Y); q.v.set(0, 0, 0); q.at.copy(A); }
      const go = this.go, own = 1 - (this.o.air ?? 1), k = 1 - Math.exp(-this.o.drag * H), fall = this.o.fall ?? 9; if (steps) { go.subVectors(A, q.at).multiplyScalar(own / (steps * H)); q.at.copy(A); }
      for (let s = 0; s < steps; s++) {
        q.v.addScaledVector(Z.subVectors(Y, q.tip), this.o.stiff * H); q.v.y -= fall * H; q.v.addScaledVector(wind, H * (1 - own)); q.v.lerp(go, k); q.tip.addScaledVector(q.v, H);
        if (this.o.keep) { placeOf(this.o.keep, B); const dx = q.tip.x - B.x, dz = q.tip.z - B.z, d = Math.hypot(dx, dz) || 1e-3; if (d < this.o.r && q.tip.y < B.y + 0.35) { q.tip.x = B.x + (dx / d) * this.o.r; q.tip.z = B.z + (dz / d) * this.o.r; const vn = (q.v.x * dx + q.v.z * dz) / d; if (vn < 0) { q.v.x -= (vn * dx) / d; q.v.z -= (vn * dz) / d; } } }
        Z.subVectors(q.tip, A).setLength(q.len); q.tip.copy(A).add(Z); Z.normalize(); q.v.addScaledVector(Z, -q.v.dot(Z));
      }
      Z.subVectors(q.tip, A).normalize(); R.setFromUnitVectors(X, Z); turnBone(q.b, R);
    }
  }
}
