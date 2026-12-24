import * as THREE from 'three';
import { aimedAt, launch, type Ball, type Kind } from '../sim/ball.ts';
import { forecast, type Spot } from '../sim/forecast.ts';
import { ahead } from '../sim/court.ts';
import { BODY, CATCH, COURT, DT, radius, speedOf } from '../sim/tune.ts';
import { orbit } from '../sim/swing.ts';
import type { Athlete } from '../sim/athlete.ts';
import { NOISE } from './noise.ts';

const DOTS = 44, TRACE = 40;
const flat = { transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 };

/** What only you see: where you aim, how your throw would fly, and a ring that closes when the ball is there. */
export class Guide {
  group = new THREE.Group();
  private aim: THREE.Mesh; private rings: { m: THREE.Mesh; u: { uCol: { value: THREE.Color }; uIn: { value: number }; uHot: { value: number }; uK: { value: number } }; ball: Ball | null }[] = []; private dots: THREE.InstancedMesh; private trace: THREE.InstancedMesh;
  private place_: THREE.Mesh; private uS = { uCol: { value: new THREE.Color('#d42a78') }, uT: { value: 0 } };
  private ways = new WeakMap<Ball, { t0: number; age: number; way: Spot[] }>(); private e = new THREE.Euler(); private m = new THREE.Matrix4(); private q = new THREE.Quaternion(); private v = new THREE.Vector3(); private s = new THREE.Vector3();
  private uA = { uCol: { value: new THREE.Color() }, uT: { value: 0 }, uHot: { value: 0 } };

  constructor() {
    const plane = new THREE.PlaneGeometry(2, 2).rotateX(-Math.PI / 2), vertexShader = 'varying vec2 vU; void main(){ vU=uv*2.-1.; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }';
    this.aim = new THREE.Mesh(plane, new THREE.ShaderMaterial({ ...flat, uniforms: this.uA, vertexShader, fragmentShader: `varying vec2 vU; uniform vec3 uCol; uniform float uT,uHot;
      void main(){ float l=length(vU),an=atan(vU.y,vU.x); float w=fwidth(l)*1.2; float ring=smoothstep(.07+w,.07,abs(l-.70)); float gap=step(.22,abs(fract(an/1.5707963+.5)-.5)*2.); float dot_=smoothstep(.15+w,.15,l); float tick=smoothstep(.055+w,.055,min(abs(vU.x),abs(vU.y)))*step(.70,l)*step(l,.98); float a=max(max(ring*gap,dot_),tick); float halo=smoothstep(1.,.5,l)*.16; gl_FragColor=vec4(mix(vec3(1.),uCol,max(a,.0)),max(a*.95,halo)); }` }));
    for (let i = 0; i < 2; i++) { const u = { uCol: { value: new THREE.Color() }, uIn: { value: 0.5 }, uHot: { value: 0 }, uK: { value: 0 } }, m = new THREE.Mesh(plane, new THREE.ShaderMaterial({ ...flat, uniforms: u, vertexShader, fragmentShader: `varying vec2 vU; uniform vec3 uCol; uniform float uIn,uHot,uK;
      void main(){ float l=length(vU)*3.2; float w=fwidth(l)*1.2; float th=mix(.035,.075,uHot); float a=smoothstep(th+w,th,abs(l-uIn)); float home=smoothstep(.022+w,.022,abs(l-.62))*.5; gl_FragColor=vec4(uCol,max(a,home)*uK); }` })); m.scale.setScalar(3.2); m.renderOrder = 3; this.rings.push({ m, u, ball: null }); this.group.add(m); }
    this.aim.scale.setScalar(0.42); this.aim.renderOrder = 3;
    this.dots = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 10, 8), new THREE.MeshBasicMaterial({ transparent: true, opacity: 0.75, depthWrite: false }), DOTS); this.dots.frustumCulled = false; this.dots.renderOrder = 4;
    this.trace = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: '#2b86b8', transparent: true, opacity: 0.6, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 }), TRACE); this.trace.frustumCulled = false; this.trace.renderOrder = 2;
    // A place to run to: a ring of dyed snow that breathes.
    this.place_ = new THREE.Mesh(plane, new THREE.ShaderMaterial({ ...flat, uniforms: this.uS, vertexShader, fragmentShader: `varying vec2 vU; uniform vec3 uCol; uniform float uT; ${NOISE}
      void main(){ float l=length(vU), n=vn(vU*9.)*.6+vn(vU*23.)*.4, r=.72+.05*sin(uT*4.); float a=smoothstep(.13,.05,abs(l-r)+(n-.5)*.07)*(.7+.3*n); a=max(a,smoothstep(r,0.,l)*.13); gl_FragColor=vec4(uCol*(.85+.3*n),a*.92); }` }));
    this.place_.visible = false; this.place_.renderOrder = 2; this.group.add(this.place_);
    this.group.add(this.aim, this.dots, this.trace);
  }

  color(mine: THREE.Color, theirs: THREE.Color) { this.uA.uCol.value.copy(mine); for (const r of this.rings) r.u.uCol.value.copy(theirs); (this.dots.material as THREE.MeshBasicMaterial).color.copy(mine); }

  /** Shows a place to run to, or none. */
  spot(at: [number, number] | null) { this.place_.visible = !!at; if (at) this.place_.position.set(at[0], 0.017, at[1]); }

  /** Where the marker shows: aiming past the ice means off the ice. */
  place(ax: number, az: number) {
    const over = Math.abs(ax) - COURT.wide;
    this.aim.position.set(over > 0 ? Math.sign(ax) * (COURT.wide - over) : ax, 0.02, az);
  }

  /** The whole way of a flying ball. It never changes in flight, so it is worked out once for every throw. */
  private wayOf(b: Ball, now: number) {
    let w = this.ways.get(b); if (!w || b.age < w.age - 1e-6) this.ways.set(b, (w = { t0: now, age: b.age, way: forecast(b) })); else w.age = b.age;
    return { way: w.way, i: Math.max(0, Math.round((now - w.t0) / DT)) };
  }

  /** Seconds until the best moment to press, wherever you stand along the court. */
  eta(a: Athlete, b: Ball, now: number): number | null {
    if (b.since >= 0 && b.wait <= 0) return -b.since;
    const { way, i } = this.wayOf(b, now), f = ahead(a.side), r = radius(b.value), gate = BODY.r + r + 0.02; let first = -1;
    for (let k = i; k < way.length; k++) {
      const w = way[k], front = (w.z - a.z) * f; if (front > gate || front < -CATCH.behind) { if (first >= 0) break; continue; }
      if (first < 0) first = k; if (b.kind === 'skim' || (w.y - r >= CATCH.low && w.y <= CATCH.high)) return (k - i) * DT;
    }
    return first >= 0 ? (first - i) * DT : null;
  }

  update(a: Athlete, held: Ball | undefined, balls: Ball[], now: number, kind: Kind, ax: number, az: number, dt: number, t: number, show: { path: boolean; ring: boolean; aim: boolean }) {
    this.place(ax, az); this.aim.visible = show.aim; this.uA.uT.value = this.uS.uT.value = t;
    let n = 0;
    if (show.path && held && a.swing && a.push <= 0) {
      const b: Ball = { ...held, bands: [] }; b.x = a.x; b.z = a.z + orbit(b.value) * ahead(a.side);
      launch(b, kind, ax, az, speedOf(b.value), a.vx);
      const way = forecast(b, b.power === 'crystal' ? 1.7 : b.power === 'time' ? 2.4 : 2).filter((p, i, all) => !i || p.z !== all[i - 1].z), step = 6; const off = Math.floor((t * 14) % step);
      for (let i = 4 + off; i < way.length && n < DOTS; i += step) {
        const p = way[i], k = 1 - n / DOTS; this.s.setScalar(0.035 * (0.45 + 0.55 * k)); this.m.compose(this.v.set(p.x, p.y, p.z), this.q, this.s); this.dots.setMatrixAt(n++, this.m);
      }
    }
    this.dots.count = n; this.dots.visible = n > 0; if (n) this.dots.instanceMatrix.needsUpdate = true;
    // A ring for every ball that is on its way to you: an echo gets its own.
    const near = show.ring && a.hands !== 'down' ? balls.filter((b) => (b.state === 'fly' || b.state === 'stuck' || (b.state === 'wait' && b.wait < 0.45)) && aimedAt(b) === a.side) : [];
    for (const r of this.rings) if (r.ball && !near.includes(r.ball)) r.ball = null;
    for (const b of near) if (!this.rings.some((r) => r.ball === b)) { const r = this.rings.find((q) => !q.ball); if (r) { r.ball = b; r.u.uHot.value = 0; } }
    for (const r of this.rings) {
      const eta = r.ball ? this.eta(a, r.ball, now) : null; let k = 0, hot = 0;
      if (eta !== null && eta < 1.1 && eta > -0.12) { k = Math.min(1, (1.1 - eta) * 5) * (r.ball!.echo ? 0.75 : 1); r.u.uIn.value = 0.62 + Math.max(0, eta) * 2.3; hot = Math.abs(eta) < CATCH.early * 0.75 ? 1 : 0; }
      r.u.uK.value += (k - r.u.uK.value) * Math.min(1, dt * 18); r.u.uHot.value += (hot - r.u.uHot.value) * Math.min(1, dt * 40);
      r.m.visible = r.u.uK.value > 0.01; r.m.position.set(a.x, 0.018, a.z);
    }
    // Where a crystal will go, drawn on the snow for both of you.
    let q = 0; for (const b of balls) if (b.power === 'crystal' && b.state === 'fly') {
      const { way, i } = this.wayOf(b, now), step = 11, from = step - (i % step);
      for (let k = i + from; k < way.length && k < i + 200 && q < TRACE; k += step) { const p = way[k], o = way[Math.max(0, k - 2)]; this.e.set(0, Math.atan2(p.x - o.x, p.z - o.z), 0); this.m.compose(this.v.set(p.x, 0.016, p.z), this.q.setFromEuler(this.e), this.s.set(0.07 * (1 - (k - i) / 260), 1, 0.34)); this.trace.setMatrixAt(q++, this.m); }
    }
    this.q.identity(); this.trace.count = q; this.trace.visible = q > 0; if (q) this.trace.instanceMatrix.needsUpdate = true;
  }
}
