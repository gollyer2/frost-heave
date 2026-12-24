import * as THREE from 'three';
import { COURT } from '../sim/tune.ts';
import { Bank } from './bank.ts';
import { Guide } from './guide.ts';
import { MOODS, type MoodName } from './light.ts';
import { Marks } from './marks.ts';
import { Memory } from './memory.ts';
import { Stadium, Valley, Yard, type Parts } from './place.ts';
import { Powder } from './powder.ts';
import { Snow, snowy } from './snow.ts';
import { QUALITY, type Stage } from './stage.ts';
import { plate } from './yarn.ts';

/** How high the land lies: flat where people walk, then hills. */
export function landAt(x: number, z: number): number {
  const n = (a: number, b: number) => Math.sin(a * 1.3 + Math.sin(b * 0.7) * 1.7) * Math.cos(b * 1.1 + Math.sin(a * 0.9) * 1.3), far = Math.max(Math.abs(x) - 15, Math.abs(z) - 19, 0), k = Math.min(1, far / 60);
  return -0.02 + k * (1.5 + far * 0.05 + n(x * 0.03, z * 0.03) * (1.5 + far * 0.055) + n(x * 0.11, z * 0.11) * 0.9);
}

/** The place: court, banks, walls, and everything that lies or flies around on it. */
export class World {
  scene: THREE.Scene; r: THREE.WebGLRenderer; sun: THREE.Vector3;
  marks: Marks; snow: Snow; banks: [Bank, Bank]; powder: Powder; guide = new Guide();
  private stage: Stage; private todo: (() => void)[] = [];

  constructor(stage: Stage) {
    this.stage = stage; this.scene = stage.scene; this.r = stage.r; this.sun = stage.light.dir;
    this.marks = new Marks(QUALITY[stage.quality].marks); this.snow = new Snow(this.marks, this.sun); this.powder = new Powder(this.sun); this.banks = [new Bank(0, this.sun), new Bank(1, this.sun)];
    this.scene.add(this.snow.mesh, this.banks[0].mesh, this.banks[1].mesh, this.powder.group, this.guide.group);
    this.land();
  }

  /** The land around: flat where people walk, then hills. */
  private land() {
    const g = new THREE.PlaneGeometry(1, 1, 150, 150).rotateX(-Math.PI / 2), p = g.attributes.position;
    for (let i = 0; i < p.count; i++) {
      // Fine near the court, coarse far away.
      const q = (v: number) => Math.sign(v) * (Math.abs(v * 2) ** 1.7) * 330, x = q(p.getX(i)), z = q(p.getZ(i));
      const inside = Math.max(Math.abs(x) - COURT.wide - 0.2, Math.abs(z) - COURT.half - 0.2) < 0;
      p.setXYZ(i, x, inside ? -0.25 : landAt(x, z), z);
    }
    g.computeVertexNormals();
    const m = new THREE.Mesh(g, snowy(new THREE.MeshStandardMaterial({ color: '#eef2fa', roughness: 0.95 }), { uSunDir: { value: this.sun } }, `float far=length(cameraPosition-vW), k1=smoothstep(60.,14.,far), k2=smoothstep(420.,60.,far); vec2 p=vW.xz;
      vec2 g1=vec2(relief(p*.4+vec2(.1,0.))-relief(p*.4),relief(p*.4+vec2(0.,.1))-relief(p*.4)); vec2 q=p*vec2(.055,.09); vec2 g2=vec2(vn(q+vec2(.06,0.))-vn(q),vn(q+vec2(0.,.06))-vn(q));
      wn=normalize(wn-vec3(g1.x,0.,g1.y)*1.6*k1-vec3(g2.x,0.,g2.y)*3.2*k2);`, '// land')); m.receiveShadow = true; m.frustumCulled = false; this.scene.add(m);
  }

  stadium: Stadium | null = null; yard: Yard | null = null;
  /** Where everything happens right now. */
  here: 'lake' | 'yard' = 'lake';
  build(court: Parts, people: Parts, yard: Parts) { new Valley(this, court); this.stadium = new Stadium(this, court, people, plate); this.yard = new Yard(this, yard); this.go('lake'); }
  /** To the ice stadium by the lake, or to the yard behind the house. */
  go(where: 'lake' | 'yard') { this.here = where; this.stadium!.group.visible = where === 'lake'; this.yard!.group.visible = where === 'yard'; this.stage.light.hang((where === 'lake' ? this.stadium! : this.yard!).lamps); }

  /** What shiny things mirror: the sky and the snow around. Painted once for every light, because that takes far longer than one picture. */
  private mirrors: Partial<Record<MoodName, THREE.Texture>> = {}; private oven: THREE.PMREMGenerator | null = null;
  private mirror() {
    const t = (this.mirrors[this.light] ??= this.bake());
    this.scene.traverse((o) => { const m = (o as THREE.Mesh).material as THREE.MeshStandardMaterial; if (m && (m.name === 'ice' || m.name === 'glass') && m.envMap !== t) { if (!m.envMap) m.needsUpdate = true; m.envMap = t; m.envMapIntensity = m.name === 'glass' ? 1.4 : 0.9; } });
  }
  private bake(): THREE.Texture {
    const s = new THREE.Scene(), g = (this.oven ??= new THREE.PMREMGenerator(this.r)), sky = this.stage.light.sky, p = sky.parent; s.add(sky); const f = new THREE.Mesh(new THREE.CircleGeometry(800, 32).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: MOODS[this.light].low })); f.position.y = -40; s.add(f);
    const t = g.fromScene(s, 0.01, 0.1, 1000).texture; p?.add(sky); f.geometry.dispose(); f.material.dispose(); return t;
  }

  private light: MoodName = 'day';
  mood(m: MoodName) { this.light = m; this.stage.mood(m); this.mirror(); const q = MOODS[m]; this.powder.light(new THREE.Color(q.sunCol), q.sunPow, new THREE.Color(q.up), q.fill); }

  /** Something that has to be drawn into a map, once the figures stand where they belong. */
  later(f: () => void) { this.todo.push(f); }

  private memory: Memory | null = null;
  /** Keeps the snow as it is now, under a name. */
  keep(name: string) { this.marks.flush(this.r); (this.memory ??= new Memory([this.marks.dig, this.marks.dye, ...this.banks.map((b) => b.map)])).keep(this.r, name); }
  /** Back to how it was then. */
  give(name: string) { this.marks.flush(this.r); if (this.memory?.give(this.r, name)) for (const b of this.banks) b.touched(); }

  clear() { this.marks.clear(); this.powder.clear(); for (const b of this.banks) b.clear(); }

  update(dt: number, cam: THREE.Vector3) {
    if (this.here === 'yard') this.yard?.update(dt);
    this.powder.update(dt); this.marks.flush(this.r);
    for (const f of this.todo) f(); this.todo.length = 0;
    for (const b of this.banks) { b.ready(this.r); b.behind(cam); }
  }
}
