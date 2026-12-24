import * as THREE from 'three';
import { launch, type Ball, type Kind } from '../sim/ball.ts';
import { forecast } from '../sim/forecast.ts';
import { ahead } from '../sim/court.ts';
import { CATCH, COURT, radius, speedOf } from '../sim/tune.ts';
import { orbit } from '../sim/swing.ts';
import type { Athlete } from '../sim/athlete.ts';

const DOTS = 44;
const flat = { transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 };

/** What only you see: where you aim, how your throw would fly, and a ring that closes when the ball is there. */
export class Guide {
  group = new THREE.Group();
  private aim: THREE.Mesh; private ring: THREE.Mesh; private dots: THREE.InstancedMesh; private m = new THREE.Matrix4(); private q = new THREE.Quaternion(); private v = new THREE.Vector3(); private s = new THREE.Vector3();
  private uA = { uCol: { value: new THREE.Color() }, uT: { value: 0 }, uHot: { value: 0 } };
  private uR = { uCol: { value: new THREE.Color() }, uIn: { value: 0.5 }, uHot: { value: 0 }, uK: { value: 0 } };
  private hot = 0;

  constructor() {
    const plane = new THREE.PlaneGeometry(2, 2).rotateX(-Math.PI / 2), vertexShader = 'varying vec2 vU; void main(){ vU=uv*2.-1.; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }';
    this.aim = new THREE.Mesh(plane, new THREE.ShaderMaterial({ ...flat, uniforms: this.uA, vertexShader, fragmentShader: `varying vec2 vU; uniform vec3 uCol; uniform float uT,uHot;
      void main(){ float l=length(vU),an=atan(vU.y,vU.x); float w=fwidth(l)*1.2; float ring=smoothstep(.07+w,.07,abs(l-.70)); float gap=step(.22,abs(fract(an/1.5707963+.5)-.5)*2.); float dot_=smoothstep(.15+w,.15,l); float tick=smoothstep(.055+w,.055,min(abs(vU.x),abs(vU.y)))*step(.70,l)*step(l,.98); float a=max(max(ring*gap,dot_),tick); float halo=smoothstep(1.,.5,l)*.16; gl_FragColor=vec4(mix(vec3(1.),uCol,max(a,.0)),max(a*.95,halo)); }` }));
    this.ring = new THREE.Mesh(plane, new THREE.ShaderMaterial({ ...flat, uniforms: this.uR, vertexShader, fragmentShader: `varying vec2 vU; uniform vec3 uCol; uniform float uIn,uHot,uK;
      void main(){ float l=length(vU)*3.2; float w=fwidth(l)*1.2; float th=mix(.035,.075,uHot); float a=smoothstep(th+w,th,abs(l-uIn)); float home=smoothstep(.022+w,.022,abs(l-.62))*.5; gl_FragColor=vec4(uCol,max(a,home)*uK); }` }));
    this.ring.scale.setScalar(3.2); this.aim.scale.setScalar(0.42); this.aim.renderOrder = this.ring.renderOrder = 3;
    this.dots = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 10, 8), new THREE.MeshBasicMaterial({ transparent: true, opacity: 0.75, depthWrite: false }), DOTS); this.dots.frustumCulled = false; this.dots.renderOrder = 4;
    this.group.add(this.aim, this.ring, this.dots);
  }

  color(mine: THREE.Color, theirs: THREE.Color) { this.uA.uCol.value.copy(mine); this.uR.uCol.value.copy(theirs); (this.dots.material as THREE.MeshBasicMaterial).color.copy(mine); }

  /** Where the marker shows: aiming past the ice means off the ice. */
  place(ax: number, az: number) {
    const over = Math.abs(ax) - COURT.wide;
    this.aim.position.set(over > 0 ? Math.sign(ax) * (COURT.wide - over) : ax, 0.02, az);
  }

  update(a: Athlete, held: Ball | undefined, coming: Ball | undefined, kind: Kind, ax: number, az: number, dt: number, t: number, show: { path: boolean; ring: boolean; aim: boolean }) {
    this.place(ax, az); this.aim.visible = show.aim; this.uA.uT.value = t;
    let n = 0;
    if (show.path && held && a.swing && a.push <= 0) {
      const b: Ball = { ...held, bands: [] }; b.x = a.x; b.z = a.z + orbit(b.value) * ahead(a.side);
      launch(b, kind, ax, az, speedOf(b.value), a.vx);
      const way = forecast(b, 2), step = 6; const off = Math.floor((t * 14) % step);
      for (let i = 4 + off; i < way.length && n < DOTS; i += step) {
        const p = way[i], k = 1 - n / DOTS; this.s.setScalar(0.035 * (0.45 + 0.55 * k)); this.m.compose(this.v.set(p.x, p.y, p.z), this.q, this.s); this.dots.setMatrixAt(n++, this.m);
      }
    }
    this.dots.count = n; this.dots.visible = n > 0; if (n) this.dots.instanceMatrix.needsUpdate = true;
    let k = 0;
    if (show.ring && coming && coming.state === 'fly') {
      const f = ahead(a.side), gate = 0.26 + radius(coming.value), v = Math.max(3, -(coming.vz) * f), eta = coming.since >= 0 ? -coming.since : ((coming.z - a.z) * f - gate) / v;
      if (eta < 1.1 && eta > -0.12) { k = Math.min(1, (1.1 - eta) * 5); this.uR.uIn.value = 0.62 + Math.max(0, eta) * 2.3; this.hot = Math.abs(eta) < CATCH.early * 0.75 ? 1 : 0; }
    }
    this.uR.uK.value += (k - this.uR.uK.value) * Math.min(1, dt * 18); this.uR.uHot.value += (this.hot - this.uR.uHot.value) * Math.min(1, dt * 40);
    this.ring.visible = this.uR.uK.value > 0.01; this.ring.position.set(a.x, 0.018, a.z);
  }
}
