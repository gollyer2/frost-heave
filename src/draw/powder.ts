import * as THREE from 'three';
import { mergeVertices } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { COURT } from '../sim/tune.ts';
import { NOISE } from './noise.ts';

const LUMPS = 1600, PUFFS = 240;
const WHITE = new THREE.Color('#f3f6fd');

/** Several crumbs pressed together, not a cut stone. */
export function crumb(): THREE.BufferGeometry {
  const v = new THREE.Vector3(), ball = new THREE.IcosahedronGeometry(1, 3); ball.deleteAttribute('uv'); ball.deleteAttribute('normal'); const g = mergeVertices(ball, 1e-3), at = g.attributes.position;
  const bits = Array.from({ length: 7 }, (_, i) => new THREE.Vector3(Math.sin(i * 2.4) * 0.52, Math.cos(i * 1.9) * 0.4, Math.sin(i * 3.7 + 1) * 0.5)), size = [0.62, 0.5, 0.55, 0.42, 0.48, 0.38, 0.44];
  for (let i = 0; i < at.count; i++) { v.fromBufferAttribute(at, i).normalize(); let far = 0.42; bits.forEach((b, k) => { const d = v.dot(b), h = b.lengthSq() - d * d, r = size[k]; if (h < r * r) far = Math.max(far, d + Math.sqrt(r * r - h)); }); at.setXYZ(i, v.x * far, v.y * far, v.z * far); }
  g.computeVertexNormals();
  return g;
}

/** Loose snow: lumps that fall and stay lying for a moment, and low powder that clears at once. */
export class Powder {
  group = new THREE.Group();
  private lumps: THREE.InstancedMesh; private l = new Float32Array(LUMPS * 12); private ln = 0;
  private puffs: THREE.Mesh; private p = new Float32Array(PUFFS * 10); private pn = 0;
  private pa: THREE.InstancedBufferAttribute; private pb: THREE.InstancedBufferAttribute; private pc: THREE.InstancedBufferAttribute; private geo: THREE.InstancedBufferGeometry;
  private m = new THREE.Matrix4(); private q = new THREE.Quaternion(); private e = new THREE.Euler(); private v = new THREE.Vector3(); private s = new THREE.Vector3(); private c = new THREE.Color();
  private u: Record<string, THREE.IUniform>;

  constructor(sun: THREE.Vector3) {
    const g = crumb();
    const soft = new THREE.MeshStandardMaterial({ roughness: 0.95, color: '#ffffff' });
    soft.onBeforeCompile = (s) => {
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vO;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvO=position*3.4+float(gl_InstanceID%97);');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vO; ${NOISE}`).replace('#include <color_fragment>', '{ // The dye sits on one side of a lump.\n float d=smoothstep(.34,.56,vn3(vO*.62)*.8+vn3(vO*2.1)*.2); diffuseColor.rgb*=mix(vec3(.93,.95,.99),vColor.rgb,d); }').replace('#include <normal_fragment_maps>', 'normal=normalize(normal+(vec3(vn3(vO),vn3(vO+7.3),vn3(vO+15.1))-.5)*.85+(vec3(vn3(vO*3.1),vn3(vO*3.1+5.),vn3(vO*3.1+11.))-.5)*.4);');
    };
    this.lumps = new THREE.InstancedMesh(g, soft, LUMPS);
    this.lumps.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(LUMPS * 3).fill(1), 3);
    this.lumps.count = 0; this.lumps.frustumCulled = false; this.lumps.castShadow = false; this.lumps.receiveShadow = true;
    this.geo = new THREE.InstancedBufferGeometry();
    this.geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); this.geo.setIndex([0, 1, 2, 0, 2, 3]);
    const at4 = () => { const a = new THREE.InstancedBufferAttribute(new Float32Array(PUFFS * 4), 4); a.setUsage(THREE.DynamicDrawUsage); return a; };
    this.geo.setAttribute('aA', (this.pa = at4())); this.geo.setAttribute('aB', (this.pb = at4())); this.geo.setAttribute('aC', (this.pc = at4()));
    this.u = { uSun: { value: sun }, uLit: { value: new THREE.Color(1, 1, 1) }, uDark: { value: new THREE.Color(0.5, 0.6, 0.85) } };
    this.puffs = new THREE.Mesh(this.geo, new THREE.ShaderMaterial({
      uniforms: this.u, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
      vertexShader: `attribute vec4 aA,aB,aC; varying vec2 vP; varying vec3 vW,vC; varying vec4 vB;
        void main(){ vP=position.xy; vB=aB; vC=aC.rgb; float c=cos(aB.z),s=sin(aB.z); vec2 q=mat2(c,s,-s,c)*position.xy; vec4 v=viewMatrix*vec4(aA.xyz,1.); v.xy+=q*aA.w; vW=(inverse(viewMatrix)*v).xyz; gl_Position=projectionMatrix*v; }`,
      fragmentShader: `varying vec2 vP; varying vec3 vW,vC; varying vec4 vB; uniform vec3 uSun,uLit,uDark; ${NOISE}
        void main(){ float l=length(vP); if(l>1.) discard; vec2 q=vP*1.7+vB.w*17.; float n=vn(q)*.55+vn(q*2.3+3.)*.28+vn(q*5.1)*.17; float d=smoothstep(1.,.15,l+(n-.5)*1.15);
          // Powder thins out from the inside, and fades where it touches the ground.
          float a=smoothstep(vB.y,vB.y+.45,d*(.55+.6*n))*vB.x*smoothstep(0.,.16,vW.y); if(a<.004) discard;
          vec3 N=normalize(vec3(vP+(n-.5)*.9,sqrt(max(0.,1.-l*l))+.35)); vec3 S=normalize((viewMatrix*vec4(uSun,0.)).xyz); float lit=clamp(dot(N,S)*.6+.45,0.,1.);
          gl_FragColor=vec4(vC*mix(uDark,uLit,lit)*a,a); }`,
    }));
    this.puffs.frustumCulled = false; this.puffs.renderOrder = 5;
    this.group.add(this.lumps, this.puffs);
  }

  light(sun: THREE.Color, sunPow: number, up: THREE.Color, fill: number) {
    this.u.uLit.value.copy(sun).multiplyScalar(sunPow * 0.30).add(this.c.copy(up).multiplyScalar(fill * 0.30)); this.u.uDark.value.copy(up).multiplyScalar(fill * 0.42);
  }

  /** Lumps flung from one point: along (vx,vy,vz), each a little different. */
  lump(x: number, y: number, z: number, vx: number, vy: number, vz: number, n: number, spread: number, size: number, col: THREE.Color = WHITE, dyed = 1) {
    for (let k = 0; k < n; k++) {
      const i = (this.ln++ % LUMPS) * 12, a = this.l, r = () => (Math.random() + Math.random() - 1) * spread, big = size * (0.25 + 0.95 * Math.random() ** 2.4);
      a[i] = x + r() * 0.02; a[i + 1] = Math.max(0.02, y + r() * 0.02); a[i + 2] = z + r() * 0.02; a[i + 3] = vx + r(); a[i + 4] = vy + Math.abs(r()) * 0.7; a[i + 5] = vz + r();
      a[i + 6] = big; a[i + 7] = 0; const w = Math.random() < dyed ? 1 : 0;
      a[i + 8] = WHITE.r + (col.r - WHITE.r) * w; a[i + 9] = WHITE.g + (col.g - WHITE.g) * w; a[i + 10] = WHITE.b + (col.b - WHITE.b) * w; a[i + 11] = 0.45 + Math.random() * 0.9;
    }
  }

  /** Crumbs that hang still in the air for a while, before they fall. */
  still(x: number, y: number, z: number, hold: number, n: number, spread: number, size: number, col: THREE.Color = WHITE, dyed = 1) {
    for (let k = 0; k < n; k++) { const i = (this.ln % LUMPS) * 12; this.lump(x + (Math.random() - 0.5) * spread, y + (Math.random() - 0.5) * spread, z + (Math.random() - 0.5) * spread, 0, 0, 0, 1, 0.35, size, col, dyed); this.l[i + 7] = -hold; }
  }

  puff(x: number, y: number, z: number, vx: number, vy: number, vz: number, size: number, life: number, thick = 0.7, col: THREE.Color = WHITE) {
    const i = (this.pn++ % PUFFS) * 10, a = this.p;
    a[i] = x; a[i + 1] = y; a[i + 2] = z; a[i + 3] = vx; a[i + 4] = vy; a[i + 5] = vz; a[i + 6] = size; a[i + 7] = 0; a[i + 8] = life; a[i + 9] = thick;
    this.pb.setW((this.pn - 1) % PUFFS, Math.random()); this.pc.setXYZ((this.pn - 1) % PUFFS, col.r, col.g, col.b);
  }

  clear() { this.l.fill(0); this.p.fill(0); }

  update(dt: number) {
    const a = this.l, n = Math.min(this.ln, LUMPS); let shown = 0;
    for (let k = 0; k < n; k++) {
      const i = k * 12; if (a[i + 6] <= 0) continue;
      const t = (a[i + 7] += dt), lie = a[i + 11];
      if (t < 0) { /* it hangs */ } else if (a[i + 1] > 0.004 || a[i + 4] > 0) {
        a[i + 4] -= 13 * dt; const drag = Math.exp(-1.1 * dt); a[i + 3] *= drag; a[i + 5] *= drag;
        a[i] += a[i + 3] * dt; a[i + 1] += a[i + 4] * dt; a[i + 2] += a[i + 5] * dt;
        if (Math.abs(a[i]) > COURT.wide - 0.02 && Math.abs(a[i + 2]) < COURT.half + 1) { a[i] = Math.sign(a[i]) * (COURT.wide - 0.02); a[i + 3] *= -0.2; }
        if (a[i + 1] <= 0.004) { if (a[i + 4] < -2.4) { a[i + 1] = 0.005; a[i + 4] *= -0.22; a[i + 3] *= 0.45; a[i + 5] *= 0.45; } else { a[i + 1] = 0.003; a[i + 4] = a[i + 3] = a[i + 5] = 0; a[i + 7] = 0; } }
      } else if (t > lie) { a[i + 6] = 0; continue; }
      // Once it lies it sinks into the snow.
      const down = a[i + 4] === 0 && a[i + 1] < 0.01 ? Math.max(0, 1 - t / lie) : 1, s = a[i + 6] * (0.25 + 0.75 * down);
      this.e.set(k * 1.7 + a[i] * 9, k * 0.9 + a[i + 2] * 9, k * 2.3); this.q.setFromEuler(this.e);
      this.m.compose(this.v.set(a[i], a[i + 1] + s * 0.5 * down, a[i + 2]), this.q, this.s.set(s, s, s)); this.lumps.setMatrixAt(shown, this.m);
      this.lumps.setColorAt(shown, this.c.setRGB(a[i + 8], a[i + 9], a[i + 10])); shown++;
    }
    this.lumps.count = shown; this.lumps.instanceMatrix.needsUpdate = true; this.lumps.instanceColor!.needsUpdate = true; this.lumps.visible = shown > 0;
    const p = this.p, m = Math.min(this.pn, PUFFS); let any = false;
    for (let k = 0; k < m; k++) {
      const i = k * 10, life = p[i + 8]; let t = p[i + 7] += dt;
      if (!life || t >= life) { this.pa.setW(k, 0); this.pb.setX(k, 0); continue; }
      any = true; t /= life; const drag = Math.exp(-3.4 * dt); p[i + 3] *= drag; p[i + 4] = p[i + 4] * drag - 0.5 * dt; p[i + 5] *= drag;
      p[i] += p[i + 3] * dt; p[i + 1] = Math.max(0.05, p[i + 1] + p[i + 4] * dt); p[i + 2] += p[i + 5] * dt;
      this.pa.setXYZW(k, p[i], p[i + 1], p[i + 2], p[i + 6] * (0.45 + 0.75 * Math.sqrt(t))); this.pb.setX(k, p[i + 9] * Math.min(1, t * 14)); this.pb.setY(k, t * 0.8); this.pb.setZ(k, k * 2.4 + t * 0.5);
    }
    this.geo.instanceCount = any ? m : 0; this.puffs.visible = any;
    if (any) for (const x of [this.pa, this.pb, this.pc]) x.needsUpdate = true;
  }
}
