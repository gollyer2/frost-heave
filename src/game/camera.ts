import * as THREE from 'three';
import type { Athlete } from '../sim/athlete.ts';
import { clamp } from '../sim/court.ts';
import { COURT } from '../sim/tune.ts';

/** Where it stands, what it looks at, how wide. */
export type Shot = [number, number, number, number, number, number, number];
const ease = (u: number) => { const x = Math.min(1, Math.max(0, u)); return x * x * (3 - 2 * x); };
const damp = (a: number, b: number, k: number, dt: number) => a + (b - a) * (1 - Math.exp(-k * dt));

/** Stands behind you and always looks at the rival. Goes back as the ball grows. */
export class Camera {
  cam: THREE.PerspectiveCamera;
  /** 'play' behind you, 'bank' looks at you in the snow, 'show' follows a planned shot, 'free' is steered from outside. */
  mode: 'play' | 'bank' | 'show' | 'free' = 'play';
  /** How much of every knock and shake gets through. */
  shaky = 1;
  private shot: { a: Shot; b: Shot; T: number; t: number } | null = null; private live: (() => Shot) | null = null; private mix = { t: 1, T: 1, p: new THREE.Vector3(), q: new THREE.Quaternion(), fov: 46 }; private q = new THREE.Quaternion();
  private x = 0; private z = 11; private grow = 0; private lx = 0; private shake = 0; private kick = new THREE.Vector3(); private t = 0; private v = new THREE.Vector3(); private bx = 0;

  constructor(cam: THREE.PerspectiveCamera) { this.cam = cam; }

  /** A knock on the camera: how strong, and from where. */
  knock(k: number, dx = 0, dy = 0, dz = 0) { k *= this.shaky; this.shake = Math.min(1, this.shake + k); this.kick.x += dx * this.shaky; this.kick.y += dy * this.shaky; this.kick.z += dz * this.shaky; }
  /** From where it is now it glides to whatever comes next. */
  glide(T: number) { const c = this.cam; this.mix = { t: 0, T, p: c.position.clone(), q: c.quaternion.clone(), fov: c.fov }; }
  /** A planned shot, from a to b in T seconds. */
  show(a: Shot, b: Shot = a, T = 1, glide = 0) { if (glide) this.glide(glide); else this.mix.t = this.mix.T; this.shot = { a, b, T, t: 0 }; this.live = null; this.mode = 'show'; }
  /** A shot that something else steers from picture to picture. */
  run(f: () => Shot, glide = 0) { this.show(f(), f(), 1, glide); this.live = f; }
  jump(a: { x: number; z: number }) { this.x = a.x * 0.74; this.z = a.z; this.lx = a.x * 0.42; }

  update(me: { x: number; y: number; z: number; }, value: number, dt: number, fallen: Athlete | null) {
    this.t += dt; const c = this.cam;
    this.shake *= Math.exp(-7 * dt); this.kick.multiplyScalar(Math.exp(-11 * dt));
    if (this.mode === 'free') return;
    if (this.mode === 'show' && this.shot) {
      const s = this.shot; s.t += dt; if (this.live) s.a = s.b = this.live(); const k = ease(s.t / s.T), l = (i: 0 | 1 | 2 | 3 | 4 | 5 | 6) => s.a[i] + (s.b[i] - s.a[i]) * k;
      c.position.set(l(0), l(1), l(2)); c.lookAt(l(3), l(4), l(5)); c.fov = l(6);
    } else if (this.mode === 'bank' && fallen) {
      this.bx = damp(this.bx, fallen.x * 0.8, 6, dt);
      c.position.set(this.bx + (fallen.x > 0 ? -1.5 : 1.5), 1.55, 5.2); c.lookAt(fallen.x, 1.15, COURT.half); c.fov = 40;
    } else {
      this.grow = damp(this.grow, clamp((value - 1) / 8, 0, 1), 2.2, dt);
      this.x = damp(this.x, me.x * 0.74, 7, dt); this.z = damp(this.z, me.z, 9, dt); this.lx = damp(this.lx, me.x * 0.42, 6, dt); this.bx = me.x * 0.8;
      // High enough to look over your own head, and a step to the side, so that you never hide the ball.
      const back = 5.0 + this.grow * 1.3, high = 3.45 + this.grow * 0.5;
      c.position.set(this.x + 0.6, high, this.z + back); c.fov = 46;
      this.v.set(this.lx + 0.35, 0.35, this.z - 7.2); c.lookAt(this.v);
    }
    if (this.mix.t < this.mix.T) { const m = this.mix; m.t += dt; const k = ease(m.t / m.T); this.v.copy(c.position); c.position.lerpVectors(m.p, this.v, k); this.q.copy(c.quaternion); c.quaternion.slerpQuaternions(m.q, this.q, k); c.fov = m.fov + (c.fov - m.fov) * k; }
    const s = this.shake * this.shake, n = (q: number) => Math.sin(this.t * 61 * q + q * 9) * 0.6 + Math.sin(this.t * 97 * q + q * 3) * 0.4;
    c.position.x += this.kick.x + n(1) * s * 0.10; c.position.y += this.kick.y + n(1.13) * s * 0.09; c.position.z += this.kick.z; c.rotateZ(n(0.87) * s * 0.012);
    c.updateProjectionMatrix(); c.updateMatrixWorld();
  }
}
