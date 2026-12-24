import * as THREE from 'three';
import { COURT } from '../sim/tune.ts';
import { Bank } from './bank.ts';
import { Guide } from './guide.ts';
import { MOODS, type MoodName } from './light.ts';
import { Marks } from './marks.ts';
import { Powder } from './powder.ts';
import { Snow } from './snow.ts';
import { QUALITY, type Stage } from './stage.ts';

/** The place: court, banks, walls, and everything that lies or flies around on it. */
export class World {
  scene: THREE.Scene; r: THREE.WebGLRenderer; sun: THREE.Vector3;
  marks: Marks; snow: Snow; banks: [Bank, Bank]; powder: Powder; guide = new Guide();
  private stage: Stage; private todo: (() => void)[] = [];

  constructor(stage: Stage) {
    this.stage = stage; this.scene = stage.scene; this.r = stage.r; this.sun = stage.light.dir;
    this.marks = new Marks(QUALITY[stage.quality].marks); this.snow = new Snow(this.marks, this.sun); this.powder = new Powder(this.sun); this.banks = [new Bank(0, this.sun), new Bank(1, this.sun)];
    this.scene.add(this.snow.mesh, this.banks[0].mesh, this.banks[1].mesh, this.powder.group, this.guide.group);
    this.rough();
  }

  /** Plain walls until the built ones are there. */
  private rough() {
    const ice = new THREE.MeshStandardMaterial({ color: '#a9dcec', roughness: 0.25, transparent: true, opacity: 0.55 }), wood = new THREE.MeshStandardMaterial({ color: '#7a5637', roughness: 0.8 });
    for (const s of [-1, 1]) { const w = new THREE.Mesh(new THREE.BoxGeometry(0.35, 1.5, COURT.half * 2 + 1), ice); w.position.set(s * (COURT.wide + 0.175), 0.75, 0); const t = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.1, COURT.half * 2 + 1), wood); t.position.set(s * (COURT.wide + 0.175), 1.55, 0); this.scene.add(w, t); }
    const field = new THREE.Mesh(new THREE.PlaneGeometry(300, 300).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: '#e9eef8', roughness: 1 })); field.position.y = -0.03; field.receiveShadow = true; this.scene.add(field);
  }

  mood(m: MoodName) { this.stage.mood(m); const q = MOODS[m]; this.powder.light(new THREE.Color(q.sunCol), q.sunPow, new THREE.Color(q.up), q.fill); }

  /** Something that has to be drawn into a map, once the figures stand where they belong. */
  later(f: () => void) { this.todo.push(f); }

  clear() { this.marks.clear(); this.powder.clear(); for (const b of this.banks) b.clear(); }

  update(dt: number, cam: THREE.Vector3) {
    this.powder.update(dt); this.marks.flush(this.r);
    for (const b of this.banks) { b.ready(this.r); b.behind(cam); }
    for (const f of this.todo) f(); this.todo.length = 0;
  }
}
