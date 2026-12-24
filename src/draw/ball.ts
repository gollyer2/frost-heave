import * as THREE from 'three';
import { radius } from '../sim/tune.ts';
import type { Side } from '../sim/court.ts';
import { NOISE } from './noise.ts';

/** How the belts of dye lie round the ball: the poles of nine great circles, far from each other. */
const POLES = [[0.1, 0.99, 0.12], [0.93, 0.24, 0.28], [-0.35, 0.18, 0.92], [0.62, -0.55, 0.56], [-0.72, 0.52, 0.46], [0.28, 0.6, -0.75], [-0.9, -0.2, 0.39], [0.45, 0.35, 0.82], [0.7, 0.68, -0.22]].map(([x, y, z]) => new THREE.Vector3(x, y, z).normalize());

const LINKS = 22;

/** A short streak of dyed powder behind a flying ball: shows from afar where it comes from and how it bends. */
export class Streak {
  mesh: THREE.Mesh; private pts: THREE.Vector4[] = []; private at: THREE.BufferAttribute; private on = 0; private a = new THREE.Vector3(); private b = new THREE.Vector3();
  private u = { uCol: { value: new THREE.Color() }, uK: { value: 0 } };
  constructor() {
    const g = new THREE.BufferGeometry(), ix: number[] = []; this.at = new THREE.BufferAttribute(new Float32Array(LINKS * 2 * 4), 4); this.at.setUsage(THREE.DynamicDrawUsage);
    g.setAttribute('aP', this.at); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(LINKS * 2 * 3), 3)); for (let i = 0; i < LINKS - 1; i++) ix.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2); g.setIndex(ix);
    this.mesh = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: this.u, transparent: true, depthWrite: false, side: THREE.DoubleSide, vertexShader: 'attribute vec4 aP; varying float vS,vU; void main(){ vU=aP.w; vS=float(gl_VertexID%2)*2.-1.; gl_Position=projectionMatrix*viewMatrix*vec4(aP.xyz,1.); }',
      fragmentShader: `varying float vS,vU; uniform vec3 uCol; uniform float uK; ${NOISE} void main(){ float n=vn(vec2(vU*9.,vS*1.6+4.)); float a=(1.-vU)*(1.-vU)*smoothstep(1.,.35,abs(vS)+(n-.5)*.5)*uK; gl_FragColor=vec4(mix(uCol,vec3(1.),.12+.25*vU),a*.62); }` }));
    this.mesh.frustumCulled = false; this.mesh.renderOrder = 2;
  }
  clear() { this.pts.length = 0; this.on = 0; }
  /** p: the middle of the ball, r its radius, life: how many seconds of its way are shown. */
  update(p: THREE.Vector3, r: number, flying: boolean, col: THREE.Color, cam: THREE.Vector3, dt: number, life = 0.2) {
    this.on += ((flying ? 1 : 0) - this.on) * Math.min(1, dt * (flying ? 18 : 30)); if (!flying && this.on < 0.02) { this.pts.length = 0; this.mesh.visible = false; return; }
    this.mesh.visible = true; this.u.uCol.value.copy(col); this.u.uK.value = this.on;
    for (const q of this.pts) q.w += dt; if (dt > 0 && flying) this.pts.unshift(new THREE.Vector4(p.x, p.y, p.z, 0)); while (this.pts.length > 2 && this.pts[this.pts.length - 1].w > life) this.pts.pop();
    const n = this.pts.length; if (n < 2) { this.mesh.visible = false; return; }
    for (let i = 0; i < LINKS; i++) {
      const f = (i / (LINKS - 1)) * (n - 1), k = Math.min(n - 2, Math.floor(f)), q = this.pts[k], s = this.pts[k + 1], u = f - k, x = q.x + (s.x - q.x) * u, y = q.y + (s.y - q.y) * u, z = q.z + (s.z - q.z) * u, age = Math.min(1, (q.w + (s.w - q.w) * u) / life);
      this.a.set(s.x - q.x, s.y - q.y, s.z - q.z); this.b.set(cam.x - x, cam.y - y, cam.z - z); this.a.cross(this.b).normalize().multiplyScalar(r * 0.92 * (1 - age * 0.72));
      this.at.setXYZW(i * 2, x - this.a.x, y - this.a.y, z - this.a.z, age); this.at.setXYZW(i * 2 + 1, x + this.a.x, y + this.a.y, z + this.a.z, age);
    }
    this.at.needsUpdate = true;
  }
}

/** The snowball: pressed by hand, with one belt of dye wound in for every point it is worth. */
export class BallView {
  group = new THREE.Group();
  mesh: THREE.Mesh;
  /** Soft dark place on the snow straight below: tells where the ball is over the court. */
  shade: THREE.Mesh;
  spin = new THREE.Vector3();
  streak: Streak;
  private u: Record<string, THREE.IUniform>; private size = 0; private count = 0; private wind = 1; private q = new THREE.Quaternion(); private ax = new THREE.Vector3();

  constructor(sun: THREE.Vector3) {
    const g = new THREE.IcosahedronGeometry(1, 24);
    this.u = { uSunDir: { value: sun }, uPole: { value: POLES.map((p) => new THREE.Vector4(p.x, p.y, p.z, 0)) }, uDye: { value: POLES.map(() => new THREE.Color()) }, uN: { value: 0 }, uWind: { value: 1 }, uClear: { value: 0 }, uR: { value: 0.2 }, uHeat: { value: 0 }, uRot: { value: new THREE.Matrix3() } };
    const m = new THREE.MeshStandardMaterial({ color: '#f4f6fc', roughness: 0.9 });
    const lumps = `float lumps(vec3 p){ return (vn3(p*2.3+4.)-.5)*.085+(vn3(p*5.5)-.5)*.05+(vn3(p*13.)-.5)*.022; }`;
    m.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, this.u);
      s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nvarying vec3 vO; varying vec3 vW; ${NOISE} ${lumps}`)
        .replace('#include <beginnormal_vertex>', `vec3 sp=normalize(position); float hh=lumps(sp); vec3 ta=normalize(cross(sp,abs(sp.y)<.9?vec3(0.,1.,0.):vec3(1.,0.,0.))),tb=cross(sp,ta); float he=.03; vec3 pa=normalize(sp+ta*he),pb=normalize(sp+tb*he); vec3 objectNormal=normalize(cross(pa*(1.+lumps(pa))-sp*(1.+hh),pb*(1.+lumps(pb))-sp*(1.+hh)));`)
        .replace('#include <begin_vertex>', 'vec3 transformed=sp*(1.+hh); vO=sp;')
        .replace('#include <project_vertex>', '#include <project_vertex>\nvW=(modelMatrix*vec4(transformed,1.)).xyz;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vO; varying vec3 vW; uniform vec4 uPole[9]; uniform vec3 uDye[9]; uniform float uN,uWind,uR,uHeat; uniform vec3 uSunDir; uniform mat3 uRot; ${NOISE} float crumb(vec3 o){ return vn3(o*uR*62.)*.5+vn3(o*uR*150.)*.5; }`)
        .replace('#include <normal_fragment_maps>', `
          vec3 o=normalize(vO); float cr=crumb(o); float dyed=0.; vec3 dc=vec3(0.);
          // Belt over belt, the newest on top. Its edge is as crumbly as the snow it lies in.
          for(int i=0;i<9;i++){ if(float(i)>=uN) break; vec3 p=uPole[i].xyz; float d=dot(o,p); float w=.075+.21/(uN+.35); float e=(vn3(o*9.+float(i)*7.)-.5)*.07+(cr-.5)*.05; float k=smoothstep(w+.018,w-.018,abs(d+(vn3(o*2.1+float(i)*3.)-.5)*.10)+e);
            if(float(i)>uN-1.5&&uWind<1.){ vec3 ta=normalize(cross(p,abs(p.y)<.9?vec3(0.,1.,0.):vec3(1.,0.,0.))),tb=cross(p,ta); float an=atan(dot(o,tb),dot(o,ta))/6.2831853+.5; k*=smoothstep(uWind*1.08,uWind*1.08-.06,an); }
            dc=mix(dc,uDye[i]*(.72+.45*cr),k); dyed=max(dyed*(1.-k),k); }
          diffuseColor.rgb=mix(diffuseColor.rgb*(.90+.14*cr),dc,dyed*.94);
          // Fine relief from the crumbs.
          { float e=.012/uR; vec3 g=uRot*(vec3(crumb(o+vec3(e,0.,0.)),crumb(o+vec3(0.,e,0.)),crumb(o+vec3(0.,0.,e)))-cr); vec3 vn0=normalize((vec4(normal,0.)*viewMatrix).xyz); normal=normalize((viewMatrix*vec4(normalize(vn0-(g-vn0*dot(g,vn0))*.85*smoothstep(16.,3.,length(cameraPosition-vW))),0.)).xyz); }`)
        .replace('#include <opaque_fragment>', `{ vec3 V=normalize(cameraPosition-vW); vec3 wn=normalize((vec4(normal,0.)*viewMatrix).xyz); float rim=pow(1.-clamp(dot(wn,V),0.,1.),3.); outgoingLight+=diffuseColor.rgb*rim*.28*vec3(.75,.88,1.2); outgoingLight+=diffuseColor.rgb*uHeat; }\n#include <opaque_fragment>`);
    };
    this.mesh = new THREE.Mesh(g, m); this.mesh.castShadow = true; this.mesh.receiveShadow = true; this.mesh.frustumCulled = false;
    this.shade = new THREE.Mesh(new THREE.PlaneGeometry(2, 2).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, uniforms: { uK: { value: 0.5 } }, vertexShader: 'varying vec2 vU; void main(){ vU=uv*2.-1.; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: 'varying vec2 vU; uniform float uK; void main(){ float l=length(vU); gl_FragColor=vec4(.09,.13,.30,smoothstep(1.,.25,l)*uK); }' }));
    this.shade.renderOrder = 1;
    this.streak = new Streak();
    this.group.add(this.mesh, this.shade, this.streak.mesh); this.group.visible = false;
  }

  set(value: number, bands: Side[], dyes: [THREE.Color, THREE.Color]) {
    if (bands.length > this.count && this.count > 0) this.wind = 0;
    this.count = bands.length; this.u.uN.value = bands.length;
    bands.forEach((b, i) => (this.u.uDye.value as THREE.Color[])[i].copy(dyes[b]));
    this.size = radius(value);
  }
  fresh() { this.count = 0; this.wind = 1; this.mesh.scale.setScalar(0.01); this.streak.clear(); }

  update(x: number, y: number, z: number, dt: number) {
    const s = this.mesh.scale.x + (this.size - this.mesh.scale.x) * Math.min(1, dt * 16);
    this.mesh.position.set(x, y, z); this.mesh.scale.setScalar(s); this.u.uR.value = s;
    this.wind = Math.min(1, this.wind + dt * 3.6); this.u.uWind.value = this.wind;
    const w = this.spin.length(); if (w > 0.01) { this.q.setFromAxisAngle(this.ax.copy(this.spin).divideScalar(w), w * dt); this.mesh.quaternion.premultiply(this.q).normalize(); }
    this.mesh.updateMatrixWorld(); (this.u.uRot.value as THREE.Matrix3).setFromMatrix4(this.mesh.matrixWorld).multiplyScalar(1 / s);
    const h = Math.max(0, y - s); this.shade.position.set(x, 0.012, z); this.shade.scale.setScalar(s * (1.15 + h * 0.25)); (this.shade.material as THREE.ShaderMaterial).uniforms.uK.value = 0.62 / (1 + h * 0.75);
  }
}
