import * as THREE from 'three';
import { ahead, right } from '../sim/court.ts';
import { isSliding, type Athlete } from '../sim/athlete.ts';
import type { Kind } from '../sim/ball.ts';
import { BODY } from '../sim/tune.ts';

/** What the picture needs to know about an athlete between two steps. */
export interface Pose { x: number; y: number; z: number; angle: number }

/** Something that shows an athlete. */
export interface Figure {
  group: THREE.Object3D;
  /** Where the eyes go. */
  look?: THREE.Vector3 | null;
  /** The ball that will be here in a moment: where it is, how big, and in how many seconds. */
  coming?: { p: THREE.Vector3; r: number; eta: number } | null;
  /** Called for every boot that is set down. Without it the match guesses the steps. */
  onStep?: ((x: number, z: number, yaw: number, speed: number) => void) | null;
  /** The ball has left the mitts. */
  heave?(kind: Kind, way: number): void;
  /** Joy, defeat, a wave. */
  play?(clip: string, loop?: boolean): void;
  has?(clip: string): boolean;
  /** Forgets what it was doing: it stands somewhere else now. */
  fresh?(): void;
  update(a: Athlete, p: Pose, ball: THREE.Vector3 | null, size: number, dt: number): void;
}

/** A stand-in until the real athlete is there: a body, a head, two mitts that hold on to the ball. */
export class Dummy implements Figure {
  group = new THREE.Group();
  private body = new THREE.Group(); private mitts: THREE.Mesh[]; private legs: THREE.Mesh[]; private way = 0; private v = new THREE.Vector3();
  constructor(dye: THREE.Color) {
    const wool = new THREE.MeshStandardMaterial({ color: '#8d8674', roughness: 0.9 }), dark = new THREE.MeshStandardMaterial({ color: '#3b3f4a', roughness: 0.9 }), dyed = new THREE.MeshStandardMaterial({ color: dye, roughness: 0.85 });
    const add = (g: THREE.BufferGeometry, m: THREE.Material, y: number, to: THREE.Object3D = this.body) => { const q = new THREE.Mesh(g, m); q.position.y = y; q.castShadow = true; q.receiveShadow = true; to.add(q); return q; };
    add(new THREE.CapsuleGeometry(BODY.r * 0.92, 0.42, 6, 16), wool, 1.13); add(new THREE.SphereGeometry(0.14, 20, 16), wool, 1.62); add(new THREE.SphereGeometry(0.155, 20, 10, 0, 7, 0, 1.5), dyed, 1.64);
    this.legs = [-0.12, 0.12].map((x) => { const q = add(new THREE.CapsuleGeometry(0.09, 0.62, 4, 10).translate(0, -0.36, 0), dark, 0.82); q.position.x = x; return q; });
    this.mitts = [0, 1].map(() => add(new THREE.SphereGeometry(0.12, 16, 12).scale(1, 1.2, 0.7), dyed, 1, this.group));
    this.group.add(this.body);
  }
  update(a: Athlete, p: Pose, ball: THREE.Vector3 | null, size: number, dt: number) {
    const f = ahead(a.side), r = right(a.side); this.group.position.set(p.x, p.y, p.z);
    const turn = Math.atan2(0, f) - (a.swing ? p.angle * a.swing.way : 0); this.body.rotation.set(0, turn, 0);
    this.way += Math.hypot(a.vx, a.vz) * dt * (Math.sign(a.vz * f) || 1);
    const go = Math.min(1, Math.hypot(a.vx, a.vz) / 4); this.legs.forEach((l, i) => { l.rotation.x = Math.sin(this.way * 3.4 + i * Math.PI) * 0.7 * go; });
    this.body.position.set(0, 0, 0);
    if (isSliding(a)) { this.body.rotation.z = Math.sign(a.slideX || 1) * -f * -0.95; this.body.position.y = -0.1; } else if (a.hands === 'down') { this.body.rotation.x = -0.25; } else if (a.push > 0) this.body.rotation.x = 0.25;
    this.mitts.forEach((m, i) => {
      const s = i ? 1 : -1;
      if (ball) { this.v.copy(ball).sub(this.group.position); const back = Math.hypot(this.v.x, this.v.z) || 1; m.position.set(this.v.x - (this.v.x / back) * size * 0.75 + (this.v.z / back) * s * size * 0.7, this.v.y, this.v.z - (this.v.z / back) * size * 0.75 - (this.v.x / back) * s * size * 0.7); }
      else { const reach = a.hands === 'reach' ? 0.55 : a.hands === 'locked' ? 0.3 : 0.32; m.position.set(s * 0.26 * r, isSliding(a) ? 0.5 : 1.15, f * reach); if (a.hands === 'down') m.position.set(s * 0.6, 1.6, 0); }
    });
  }
}
