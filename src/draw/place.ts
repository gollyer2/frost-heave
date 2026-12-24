import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { COURT } from '../sim/tune.ts';
import { NOISE } from './noise.ts';
import { landAt, type World } from './world.ts';

export type Parts = Map<string, THREE.Object3D>;
const loader = new GLTFLoader();

export async function loadParts(url: string, step?: (part: number) => void): Promise<Parts> {
  const g = await loader.loadAsync(url, (e) => { if (e.lengthComputable) step?.(e.loaded / e.total); }), out: Parts = new Map();
  g.scene.updateMatrixWorld(true);
  g.scene.traverse((o) => {
    if (o.name && !out.has(o.name)) out.set(o.name, o);
    const m = o as THREE.Mesh; if (m.isMesh) for (const t of Object.values(m.material as THREE.MeshStandardMaterial)) if (t instanceof THREE.Texture) t.anisotropy = 8;
  });
  return out;
}

const at = (x: number, y: number, z: number, turn = 0, s = 1) => new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), turn), new THREE.Vector3(s, s, s));

/** Puts one piece in many places at once. */
export function many(piece: THREE.Object3D, where: THREE.Matrix4[], own?: (m: THREE.Material) => THREE.Material): THREE.Group {
  const g = new THREE.Group(), inv = new THREE.Matrix4().copy(piece.matrixWorld).invert();
  piece.traverse((o) => {
    const m = o as THREE.Mesh; if (!m.isMesh) return;
    const local = new THREE.Matrix4().multiplyMatrices(inv, m.matrixWorld), im = new THREE.InstancedMesh(m.geometry, own ? own(m.material as THREE.Material) : m.material, where.length), q = new THREE.Matrix4();
    where.forEach((w, i) => im.setMatrixAt(i, q.multiplyMatrices(w, local))); im.frustumCulled = false; im.name = m.name; g.add(im);
  });
  return g;
}

/** Wooden plates with painted numbers that are hung on the board. */
export class Board {
  group = new THREE.Group();
  private plates: { m: THREE.Object3D; mat: THREE.MeshStandardMaterial; now: string; next: string; t: number }[] = [];
  private paint: (what: string, col: string) => THREE.Texture;
  private cols: [string, string] = ['#2456c9', '#e8741c'];
  onPlate: () => void = () => {};

  constructor(parts: Parts, paint: (what: string, col: string, base: HTMLImageElement | ImageBitmap | null) => THREE.Texture) {
    const board = parts.get('Board')!.clone(), names = ['Plate_L10', 'Plate_L1', 'Plate_Value', 'Plate_R10', 'Plate_R1'];
    // What never moves is drawn like the rest of the stadium: with the same programs.
    const loose = new THREE.Group(); board.updateMatrixWorld(true); for (const n of names) { const p = board.getObjectByName(n); if (p) loose.attach(p); } this.group.add(loose, many(board, [board.matrix]));
    for (const n of names) {
      let p = loose.getObjectByName(n)!, mat!: THREE.MeshStandardMaterial; if (!p) this.group.add(p = parts.get(n)!.clone());
      p.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) m.material = mat = (m.material as THREE.MeshStandardMaterial).clone(); });
      this.plates.push({ m: p, mat, now: '?', next: '', t: 1 });
    }
    const base = this.plates[0].mat.map?.image as HTMLImageElement | null, done = new Map<string, THREE.Texture>();
    this.paint = (what, col) => { const k = what + col; if (!done.has(k)) done.set(k, paint(what, col, base)); return done.get(k)!; };
  }
  dyes(a: string, b: string) { this.cols = [a, b]; for (const p of this.plates) p.now = '?'; }
  /** What the board has to show. value 0 leaves the middle empty. */
  show(l: number, r: number, value: number) {
    const s = [l >= 10 ? `${Math.floor(l / 10)}` : '', `${l % 10}`, value ? `${value}` : '', r >= 10 ? `${Math.floor(r / 10) }` : '', `${r % 10}`];
    s.forEach((q, i) => { const p = this.plates[i]; if (p.next !== q || p.now === '?') { p.next = q; if (p.now === '?') { this.hang(i); p.t = 1; } else { p.t = 0; if (i !== 2) this.onPlate(); } } });
  }
  private hang(i: number) { const p = this.plates[i]; p.now = p.next; p.mat.map = this.paint(p.now, i < 2 ? this.cols[0] : i > 2 ? this.cols[1] : '#23262e'); if (p.mat.emissiveMap) p.mat.emissiveMap = p.mat.map; p.mat.needsUpdate = true; }
  update(dt: number) {
    this.plates.forEach((p, i) => {
      if (p.t >= 1) return; const was = p.t; p.t = Math.min(1, p.t + dt * (i === 2 ? 5 : 2.4));
      if (was < 0.35 && p.t >= 0.35) this.hang(i);
      // Swings up on its hook, comes down with the new number and settles.
      const u = p.t; p.m.rotation.x = u < 0.35 ? -(u / 0.35) * 1.5 : -1.5 * Math.exp(-(u - 0.35) * 7) * Math.cos((u - 0.35) * 16);
    });
  }
}

/** The people on the stands. */
export class Crowd {
  group = new THREE.Group(); private u = { uT: { value: 0 }, uHeat: { value: 0.1 }, uHush: { value: 0 } }; private heat = 0.1; private phase = 0;
  private a: THREE.InstancedBufferAttribute[] = [];

  constructor(parts: Parts, seats: { m: THREE.Matrix4; side: number }[]) {
    const kinds = [1, 2, 3, 4, 5, 6, 7, 8].map((n) => parts.get(`Fan_${n}`)!), of: typeof seats[] = kinds.map(() => []); let last = -1;
    for (const s of seats) { let k = Math.floor(Math.random() * 8); if (k === last || (k === 0 && Math.random() < 0.6)) k = (k + 3) % 8; last = k; of[k].push(s); }
    kinds.forEach((piece, k) => {
      if (!of[k].length) return;
      piece.traverse((o) => {
        const m = o as THREE.Mesh; if (!m.isMesh) return;
        const g = m.geometry.clone(), mat = (m.material as THREE.MeshStandardMaterial).clone(), n = of[k].length, extra = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4);
        g.setAttribute('aSwing', g.attributes.color); g.deleteAttribute('color'); mat.vertexColors = false; g.setAttribute('aWho', extra);
        const im = new THREE.InstancedMesh(g, mat, n); of[k].forEach((s, i) => { im.setMatrixAt(i, s.m); extra.setXYZW(i, Math.random(), s.side, Math.random(), 0.8 + Math.random() * 0.4); });
        this.a.push(extra); im.frustumCulled = false; this.group.add(im);
        mat.onBeforeCompile = (sh) => {
          Object.assign(sh.uniforms, this.u, this.dye);
          sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 aSwing,aWho; uniform float uT,uHeat,uHush; varying float vDye; varying float vSide;')
            .replace('#include <begin_vertex>', `vec3 transformed=position; { float r=aSwing.r, p=aWho.x*6.283, own=clamp(uHeat*1.5-aWho.z*.55,0.,1.); vDye=aSwing.g; vSide=aWho.y;
              float beat=uT*5.4*aWho.w+p; transformed.y+=(r*.16+.03)*abs(sin(beat))*own; transformed.x+=r*sin(beat*.5)*.13*own+r*sin(uT*.7+p)*.012; transformed.z+=r*(sin(uT*.5+p*2.)*.02-uHush*.05); }`);
          sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vDye; varying float vSide; uniform vec3 uDyeA,uDyeB;')
            .replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*(vSide<.5?vec3(1.):vSide<1.5?uDyeA:uDyeB)*1.25,vDye);');
        };
      });
    });
  }
  private dye = { uDyeA: { value: new THREE.Color('#2456c9') }, uDyeB: { value: new THREE.Color('#e8741c') } };
  dyes(a: THREE.Color, b: THREE.Color) { this.dye.uDyeA.value.copy(a); this.dye.uDyeB.value.copy(b); }
  update(dt: number, heat: number, hush: number) { this.heat += (heat - this.heat) * (1 - Math.exp(-dt * 5)); this.phase += dt * (0.55 + this.heat * 1.5); this.u.uT.value = this.phase; this.u.uHeat.value = this.heat; this.u.uHush.value += (hush - this.u.uHush.value) * (1 - Math.exp(-dt * 3)); }
}

/** The stadium: ice walls, timber stands, lanterns, the board above the far bank. */
export class Stadium {
  group = new THREE.Group(); crowd: Crowd; board: Board; pennants: { m: THREE.MeshStandardMaterial; side: number }[] = [];
  private wave = { uT: { value: 0 } }; lamps: THREE.Vector3[] = [];

  constructor(world: World, court: Parts, people: Parts, paint: ConstructorParameters<typeof Board>[1]) {
    const add = (o: THREE.Object3D) => { this.group.add(o); return o; }, H = Math.PI / 2, W = COURT.wide;
    const walls: THREE.Matrix4[] = [], ends: THREE.Matrix4[] = [], stands: THREE.Matrix4[] = [], seats: { m: THREE.Matrix4; side: number }[] = [];
    for (let k = 0; k < 8; k++) { const z = -8.75 + k * 2.5; walls.push(at(W, 0, z), at(-W, 0, z, Math.PI)); }
    for (const z of [-10, 10]) ends.push(at(W, 0, z), at(-W, 0, z, Math.PI));
    const rows = court.get('Stand')!.userData.rows as { z: number; floor: number }[], off = W + 1.75;
    for (const s of [-1, 1]) for (let k = 0; k < 5; k++) {
      const m = at(s * off, 0, -10 + k * 5, s > 0 ? -H : H); stands.push(m);
      for (const r of rows) for (let i = 0; i < 7; i++) if (Math.random() < 0.9) { const x = -2.1 + i * 0.7 + (Math.random() - 0.5) * 0.14; seats.push({ m: new THREE.Matrix4().multiplyMatrices(m, at(x, r.floor, r.z, (Math.random() - 0.5) * 0.3, 0.94 + Math.random() * 0.1)), side: Math.random() < 0.42 ? 0 : (Math.random() < 0.72) === (s < 0) ? 1 : 2 }); }
    }
    add(many(court.get('IceWall')!, walls)); add(many(court.get('IceEnd')!, ends)); add(many(court.get('Stand')!, stands));
    // Masts behind the ice, their arms over the first row; between them hang small lanterns.
    const masts: THREE.Matrix4[] = [], ropes: THREE.Matrix4[] = [], { pennant: hang, lantern } = court.get('Mast')!.userData as { pennant: number[]; lantern: number[] };
    for (const s of [-1, 1]) { for (const z of [-11, -1, 9]) masts.push(at(s * (off - 0.62), 0, z, s > 0 ? -H : H)); for (const z of [-6, 4]) ropes.push(at(s * (off - 0.62), 0, z, H)); }
    this.lamps = masts.map((m) => new THREE.Vector3(...lantern).applyMatrix4(m));
    const mast = add(many(court.get('Mast')!, masts)); mast.traverse((o) => { if ((o as THREE.Mesh).isMesh) o.castShadow = true; }); add(many(court.get('Rope')!, ropes));
    for (const s of [1, 2]) { const w = masts.filter((_, i) => (i < 3) === (s === 1)).map((m) => new THREE.Matrix4().multiplyMatrices(m, at(hang[0], hang[1], hang[2], H))); add(many(court.get('Pennant')!, w, (m) => { const q = (m as THREE.MeshStandardMaterial).clone(); q.side = THREE.DoubleSide; this.flutter(q); this.pennants.push({ m: q, side: s }); return q; })); }
    this.crowd = new Crowd(people, seats); add(this.crowd.group);
    this.board = new Board(court, paint); this.board.group.position.set(0, -0.35, -13.9); this.board.group.scale.setScalar(1.25); add(this.board.group);
    this.group.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) { const q = m.material as THREE.MeshStandardMaterial; if (q.name === 'glow') { q.emissive.set('#ffb765'); q.emissiveIntensity = 2.2; } if (q.name === 'ice') { q.envMapIntensity = 1; m.renderOrder = 1; } } });
    world.scene.add(this.group);
  }

  private flutter(q: THREE.MeshStandardMaterial) { q.onBeforeCompile = (s) => { Object.assign(s.uniforms, this.wave); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform float uT;').replace('#include <begin_vertex>', 'vec3 transformed=position; { float k=clamp(-position.y/1.4,0.,1.), ph=instanceMatrix[3].z*1.7; transformed.z+=k*(sin(uT*2.1+ph-position.y*3.)*.09+sin(uT*3.7+ph*2.+position.x*5.)*.03); }'); }; }

  dyes(a: THREE.Color, b: THREE.Color) { this.crowd.dyes(a, b); this.board.dyes('#' + a.getHexString(), '#' + b.getHexString()); for (const p of this.pennants) p.m.color.copy(p.side === 1 ? a : b); }
  update(dt: number, heat: number, hush: number) { this.wave.uT.value += dt; this.crowd.update(dt, heat, hush); this.board.update(dt); }
}

/** The farmyard behind Oda's house, where every winter of yours began: a plank fence, washing on the line, smoke from the chimney. */
export class Yard {
  group = new THREE.Group(); lamps: THREE.Vector3[] = []; private smoke: THREE.InstancedMesh | null = null; private u = { uT: { value: 0 }, uCol: { value: new THREE.Color('#e9dbe6') } };
  /** Where the washing line hangs: its middle, how high, how long. */
  line = { x: -6.9, y: 2.1, z: -2.2, long: 7 };
  /** The mittens she won everything with. */
  mitts: THREE.Object3D | null = null; private rest_ = new THREE.Matrix4();
  /** Back on the bench, where they always lie. */
  away() { if (!this.mitts) return; this.group.add(this.mitts); this.rest_.decompose(this.mitts.position, this.mitts.quaternion, this.mitts.scale); }

  constructor(world: World, yard: Parts) {
    const put = (n: string, m: THREE.Matrix4) => { const p = yard.get(n); if (!p) return null; const g = many(p, [m]); g.traverse((o) => { o.castShadow = o.receiveShadow = true; }); this.group.add(g); return p; }, W = COURT.wide, walls: THREE.Matrix4[] = [], ends: THREE.Matrix4[] = [];
    for (let k = 0; k < 8; k++) { const z = -8.75 + k * 2.5; walls.push(at(W, 0, z), at(-W, 0, z, Math.PI)); }
    for (const z of [-10, 10]) ends.push(at(W, 0, z), at(-W, 0, z, Math.PI));
    if (yard.get('Fence')) this.group.add(many(yard.get('Fence')!, walls)); if (yard.get('FenceEnd')) this.group.add(many(yard.get('FenceEnd')!, ends));
    const home = at(-6.2, 0, -21.5, 0.3), house = put('House', home), q = house?.userData as { smoke?: number[]; lantern?: number[] } | undefined;
    put('Barn', at(13.6, 0, -9.5, -Math.PI / 2 + 0.22)); put('Woodpile', at(9.2, 0, -15.8, -0.5)); put('Line', at(this.line.x, 0, this.line.z, Math.PI / 2)); const seat = at(-9.3, 0, -14.6, 0.55), bench = put('Bench', seat), lie = (bench?.userData as { mitts?: number[] } | undefined)?.mitts;
    const post = at(6.7, 0, -5.2, Math.PI), lamp = put('Lantern', post), hangs = (lamp?.userData as { lantern?: number[] } | undefined)?.lantern;
    const old = yard.get('OldMitts'); if (old) { this.mitts = many(old, [new THREE.Matrix4()]); this.mitts.traverse((o) => { o.castShadow = o.receiveShadow = true; o.frustumCulled = false; }); if (lie) this.rest_.multiplyMatrices(seat, new THREE.Matrix4().makeTranslation(lie[0], lie[1], lie[2])); this.away(); }
    if (hangs) this.lamps.push(new THREE.Vector3(...hangs).applyMatrix4(post)); if (q?.lantern) this.lamps.push(new THREE.Vector3(...q.lantern).applyMatrix4(home));
    this.group.traverse((o) => { const m = (o as THREE.Mesh).material as THREE.MeshStandardMaterial | undefined; if (m?.name === 'glow') { m.emissive.set('#ffb765'); m.emissiveIntensity = 1.7; } });
    if (q?.smoke) this.chimney(new THREE.Vector3(...q.smoke).applyMatrix4(home));
    this.group.visible = false; world.scene.add(this.group);
  }

  /** Somebody is up already and has lit the stove. */
  private chimney(p: THREE.Vector3) {
    const n = 16, g = new THREE.PlaneGeometry(1, 1), m = new THREE.ShaderMaterial({ uniforms: this.u, transparent: true, depthWrite: false, vertexShader: `varying vec2 vU; varying float vA; varying float vK; uniform float uT;
      void main(){ float k=fract(uT*.055+float(gl_InstanceID)/${n}.), s=float(gl_InstanceID)*2.4; vK=s; vU=uv*2.-1.; vA=smoothstep(0.,.06,k)*(1.-k)*(1.-k); vec3 c=vec3(k*k*5.+sin(k*6.+uT*.35+s*.1)*.35*k, k*8.5, k*1.6); vec4 v=viewMatrix*(modelMatrix*vec4(c,1.)); float r=.45+k*2.9; float a=s+k*1.6; v.xy+=mat2(cos(a),sin(a),-sin(a),cos(a))*position.xy*r; gl_Position=projectionMatrix*v; }`,
      fragmentShader: `varying vec2 vU; varying float vA; varying float vK; uniform vec3 uCol; ${NOISE} void main(){ float l=length(vU), n=fbm(vU*1.7+vK*3.1); float a=smoothstep(1.,.1,l+(n-.5)*.9)*vA*.5; gl_FragColor=vec4(uCol*(.82+.25*vU.y*.5+.2*n),a); }` });
    this.smoke = new THREE.InstancedMesh(g, m, n); this.smoke.frustumCulled = false; this.smoke.position.copy(p); this.smoke.renderOrder = 5; const one = new THREE.Matrix4(); for (let i = 0; i < n; i++) this.smoke.setMatrixAt(i, one); this.group.add(this.smoke);
  }
  update(dt: number) { this.u.uT.value += dt; }
}

/** Pines in loose groups on the slopes, a few rocks, and mountains all around: the same valley for every place in it. */
export class Valley {
  group = new THREE.Group();
  constructor(world: World, court: Parts) {
    let s = 77; const r = () => (s = (s * 16807) % 2147483647) / 2147483647, of: THREE.Matrix4[][] = [[], [], []], rocks: THREE.Matrix4[][] = [[], []];
    for (let g = 0; g < 26; g++) {
      const a = (g / 26) * Math.PI * 2 + r() * 0.2, far = 30 + r() * 75, cx = Math.sin(a) * far * 0.95, cz = Math.cos(a) * far;
      for (let i = 0; i < 2 + r() * 4; i++) { const x = cx + (r() - 0.5) * 16, z = cz + (r() - 0.5) * 16; if (Math.abs(x) < 17 && Math.abs(z) < 24) continue; of[Math.floor(r() * 3)].push(at(x, landAt(x, z) - 0.1, z, r() * 6.3, 0.62 + r() * 0.6)); }
      if (r() < 0.5) { const x = cx + (r() - 0.5) * 20, z = cz + (r() - 0.5) * 20; if (Math.abs(x) > 17 || Math.abs(z) > 24) rocks[r() < 0.5 ? 0 : 1].push(at(x, landAt(x, z), z, r() * 6.3, 0.8 + r() * 1.4)); }
    }
    of.forEach((w, i) => { const p = court.get(`Pine_${i + 1}`); if (p && w.length) this.group.add(many(p, w)); });
    rocks.forEach((w, i) => { const p = court.get(`Rock_${i + 1}`); if (p && w.length) this.group.add(many(p, w)); });
    const p = court.get('Peaks'); if (p) { const c = p.clone(); c.position.y = -6; c.traverse((o) => { o.frustumCulled = false; const q = (o as THREE.Mesh).material as THREE.MeshStandardMaterial | undefined; if (q) q.fog = false; }); this.group.add(c); }
    world.scene.add(this.group);
  }
}
