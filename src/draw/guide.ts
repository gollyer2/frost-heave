import * as THREE from 'three';
import { aimedAt, arrives, goal, launch, shoveOf, type Ball } from '../sim/ball.ts';
import { ahead } from '../sim/court.ts';
import { forecast, type Spot } from '../sim/forecast.ts';
import { dash, hangs, meet, type Meet } from '../sim/meet.ts';
import { AIM, CATCH, COURT, DT, POWER, PUSH, THROW, radius } from '../sim/tune.ts';
import { kindOf, newSwing, orbit, speedFor } from '../sim/swing.ts';
import { BACK, isSliding, type Athlete } from '../sim/athlete.ts';
import { NOISE } from './noise.ts';

const DOTS = 44, TRACE = 40, CUTS = 56, WIDE = 4.6;
const flat = { transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 };
const onSnow = 'varying vec2 vU; void main(){ vU=uv*2.-1.; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }';

/** The way of a ball as a band of dyed snow, everywhere as wide as the ball is there. */
class Lane {
  mesh: THREE.Mesh; u = { uCol: { value: new THREE.Color() }, uK: { value: 0 }, uLen: { value: 1 }, uFill: { value: 0.2 } };
  private at = new THREE.BufferAttribute(new Float32Array((CUTS + 1) * 6), 3); private way = new THREE.BufferAttribute(new Float32Array((CUTS + 1) * 6), 3);

  constructor(order: number) {
    const g = new THREE.BufferGeometry(), idx: number[] = []; for (let i = 0; i < CUTS; i++) idx.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2);
    this.at.setUsage(THREE.DynamicDrawUsage); this.way.setUsage(THREE.DynamicDrawUsage); g.setAttribute('position', this.at); g.setAttribute('way', this.way); g.setIndex(idx);
    this.mesh = new THREE.Mesh(g, new THREE.ShaderMaterial({ ...flat, side: THREE.DoubleSide, uniforms: this.u,
      vertexShader: 'attribute vec3 way; varying vec3 vW; varying vec2 vS; void main(){ vW=way; vS=position.xz; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
      fragmentShader: `varying vec3 vW; varying vec2 vS; uniform vec3 uCol; uniform float uK,uLen,uFill; ${NOISE}
      void main(){ float e=abs(vW.x), w=fwidth(e), n=vn(vS*8.)*.6+vn(vS*21.)*.4; float line=smoothstep(.72-w,.72+w,e)*smoothstep(1.,1.-w*1.5,e); float fill=smoothstep(1.,1.-w,e)*uFill*(.7+.6*n); float ends=smoothstep(0.,.7,vW.y)*smoothstep(0.,.5,uLen-vW.y); gl_FragColor=vec4(uCol,max(line*.95,fill)*ends*vW.z*uK); }` }));
    this.mesh.frustumCulled = false; this.mesh.renderOrder = order; this.mesh.visible = false;
  }

  /** seen: how clear it is where the ball is this high. */
  lay(way: Spot[], seen: (p: Spot) => number) {
    const p = this.at.array as Float32Array, w = this.way.array as Float32Array, last = way.length - 1; let far = 0, ox = way[0].x, oz = way[0].z, nx = 1, nz = 0;
    for (let i = 0; i <= CUTS; i++) {
      const q = (i / CUTS) * last, k = Math.min(last - 1, Math.floor(q)), a = way[Math.max(0, k)], b = way[Math.min(last, k + 1)], u = q - k, x = a.x + (b.x - a.x) * u, z = a.z + (b.z - a.z) * u, dx = x - ox, dz = z - oz, d = Math.hypot(dx, dz);
      if (d > 1e-4) { nx = -dz / d; nz = dx / d; } else if (!i) { const c = way[Math.min(last, 6)], l = Math.hypot(c.x - x, c.z - z) || 1; nx = -(c.z - z) / l; nz = (c.x - x) / l; }
      far += d; ox = x; oz = z; const s = seen(a), half = Math.max(0.17, a.r + (b.r - a.r) * u);
      for (const side of [0, 1]) { const j = (i * 2 + side) * 3, e = side ? 1 : -1; p[j] = x + nx * half * e; p[j + 1] = 0.017; p[j + 2] = z + nz * half * e; w[j] = e; w[j + 1] = far; w[j + 2] = s; }
    }
    this.u.uLen.value = far; this.at.needsUpdate = this.way.needsUpdate = true;
  }
  /** Comes and goes softly. */
  fade(to: number, dt: number, quick = 16) { const k = this.u.uK; k.value += (to - k.value) * (1 - Math.exp(-dt * quick)); this.mesh.visible = k.value > 0.01; }
}

interface Ring { m: THREE.Mesh; u: { uCol: { value: THREE.Color }; uHome: { value: number }; uIn: { value: number }; uFar: { value: number }; uOn: { value: number }; uHot: { value: number }; uBury: { value: number }; uAt: { value: number }; uK: { value: number } }; ball: Ball | null; at: THREE.Vector2; fresh: boolean; /** Only a slide gets this one now: the dashed circle is there. */ far: boolean }

/**
 * What only you see, all of it on the snow: where you aim and which way your ball will take, which way the
 * other ball comes, a circle to stand in and a ring that closes on it when the ball is there.
 */
export class Guide {
  group = new THREE.Group();
  /** Draws everything it has, so that the browser knows all of it before the first match. */
  all = false;
  private aim: THREE.Mesh; private rail: THREE.Mesh; private mine = new Lane(2); private theirs = new Lane(1); private rings: Ring[] = []; /** Under a ball that hangs in the air: whoever stands there can take it. */ private pluck!: Ring; private turns: THREE.Mesh; private edge: THREE.Mesh;
  private dots: THREE.InstancedMesh; private trace: THREE.InstancedMesh; private place_: THREE.Mesh;
  private uS = { uCol: { value: new THREE.Color('#d42a78') }, uT: { value: 0 } }; private uA = { uCol: { value: new THREE.Color() }, uK: { value: 0 } }; private uR = { uCol: { value: new THREE.Color() }, uK: { value: 0 } };
  private uW = { uCol: { value: new THREE.Color() }, uP: { value: 0 }, uK: { value: 0 }, uT: { value: 0 } }; private uE = { uCol: { value: new THREE.Color() }, uK: { value: 0 }, uDeep: { value: 1 } };
  private ways = new WeakMap<Ball, { t0: number; age: number; banks: number; ax: number; way: Spot[] }>(); private e = new THREE.Euler(); private m = new THREE.Matrix4(); private q = new THREE.Quaternion(); private v = new THREE.Vector3(); private s = new THREE.Vector3();

  constructor() {
    const plane = new THREE.PlaneGeometry(2, 2).rotateX(-Math.PI / 2), shader = (uniforms: Record<string, { value: unknown }>, fragmentShader: string) => new THREE.ShaderMaterial({ ...flat, uniforms, vertexShader: onSnow, fragmentShader });
    this.aim = new THREE.Mesh(plane, shader(this.uA, `varying vec2 vU; uniform vec3 uCol; uniform float uK;
      void main(){ float l=length(vU),w=fwidth(l)*1.2; float ring=smoothstep(.13+w,.13,abs(l-.78)), dot_=smoothstep(.27+w,.27,l), a=max(ring,dot_), halo=smoothstep(1.,.6,l)*.45; gl_FragColor=vec4(mix(vec3(1.),uCol,a),max(a*.97,halo)*uK); }`));
    this.aim.scale.setScalar(0.62); this.aim.renderOrder = 4;
    // The marker only ever moves along this line, and that is all there is to aiming.
    this.rail = new THREE.Mesh(plane, shader(this.uR, `varying vec2 vU; uniform vec3 uCol; uniform float uK; void main(){ float x=vU.x*4.5; float d=smoothstep(.32,.27,abs(fract(x*2.)-.5)); gl_FragColor=vec4(uCol,d*.6*uK); }`));
    this.rail.scale.set(4.5, 1, 0.07); this.rail.position.set(0, 0.016, -AIM.deep); this.rail.renderOrder = 1;
    for (let i = 0; i < 3; i++) {
      const u = { uCol: { value: new THREE.Color() }, uHome: { value: 1.5 }, uIn: { value: 1.5 }, uFar: { value: 0 }, uOn: { value: 0 }, uHot: { value: 0 }, uBury: { value: 0 }, uAt: { value: 0 }, uK: { value: 0 } }, m = new THREE.Mesh(plane, shader(u, `varying vec2 vU; uniform vec3 uCol; uniform float uHome,uIn,uFar,uOn,uHot,uBury,uAt,uK;
      void main(){ float l=length(vU)*${WIDE.toFixed(1)}, w=fwidth(l)*1.1, th=mix(.055,.11,uHot); float home=smoothstep(.055+w,.055,abs(l-uHome))*mix(.72,1.,uOn); float bars=smoothstep(.30,.24,abs(fract(((vU.x+vU.y)*${WIDE.toFixed(1)}+uAt)*1.4)-.5)); float fill=smoothstep(uHome+w,uHome,l)*mix(mix(.07,.26,uOn),bars*.62,uBury); float closing=smoothstep(th+w,th,abs(l-uIn))*mix(.72,1.,uOn);
        float far=uFar>0.?smoothstep(.03+w,.03,abs(l-uFar))*step(.45,fract(atan(vU.y,vU.x)*5.0930))*.7:0.; gl_FragColor=vec4(uCol,max(max(home,closing),max(fill,far))*uK); }`));
      m.scale.setScalar(WIDE); m.renderOrder = 3; this.rings.push({ m, u, ball: null, at: new THREE.Vector2(), fresh: true, far: false }); this.group.add(m);
    }
    this.pluck = this.rings.pop()!;
    // Three turns round your feet: each one is speed, and after the third there is no ball any more.
    this.turns = new THREE.Mesh(plane, shader(this.uW, `varying vec2 vU; uniform vec3 uCol; uniform float uP,uK,uT;
      void main(){ float l=length(vU), w=fwidth(l)*1.2, an=fract(atan(vU.x,-vU.y)/6.2831853+1.)*3., i=floor(an), f=fract(an); float band=smoothstep(.085+w,.085,abs(l-.86)), gap=smoothstep(.03,.05,f)*smoothstep(.97,.95,f), full=step(an,uP); float late=step(2.,uP)*(.5+.5*sin(uT*22.)); gl_FragColor=vec4(mix(uCol,vec3(1.),late*full*.45),band*gap*mix(.22,.95,full)*uK); }`));
    this.turns.scale.setScalar(0.95); this.turns.renderOrder = 4;
    // Too close to the bank for a ball this heavy.
    this.edge = new THREE.Mesh(plane, shader(this.uE, `varying vec2 vU; uniform vec3 uCol; uniform float uK,uDeep; void main(){ vec2 p=vec2(vU.x*${COURT.wide.toFixed(2)},(vU.y*.5+.5)*uDeep); float s=smoothstep(.30,.24,abs(fract((p.x+p.y)*1.4)-.5)), line=smoothstep(.05,.03,uDeep-p.y); gl_FragColor=vec4(uCol,max(s*.42,line*.9)*uK); }`));
    this.edge.renderOrder = 1;
    this.dots = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 10, 8), new THREE.MeshBasicMaterial({ transparent: true, opacity: 0.75, depthWrite: false }), DOTS); this.dots.frustumCulled = false; this.dots.renderOrder = 4;
    this.trace = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: '#2b86b8', transparent: true, opacity: 0.6, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 }), TRACE); this.trace.frustumCulled = false; this.trace.renderOrder = 2;
    // A place to run to: a ring of dyed snow that breathes.
    this.place_ = new THREE.Mesh(plane, shader(this.uS, `varying vec2 vU; uniform vec3 uCol; uniform float uT; ${NOISE}
      void main(){ float l=length(vU), n=vn(vU*9.)*.6+vn(vU*23.)*.4, r=.72+.05*sin(uT*4.); float a=smoothstep(.13,.05,abs(l-r)+(n-.5)*.07)*(.7+.3*n); a=max(a,smoothstep(r,0.,l)*.13); gl_FragColor=vec4(uCol*(.85+.3*n),a*.92); }`));
    this.place_.visible = false; this.place_.renderOrder = 2;
    this.group.add(this.theirs.mesh, this.mine.mesh, this.edge, this.rail, this.place_, this.aim, this.turns, this.dots, this.trace);
  }

  color(mine: THREE.Color, theirs: THREE.Color) {
    for (const u of [this.uA, this.uR, this.uW, this.mine.u]) u.uCol.value.copy(mine); for (const u of [this.uE, this.theirs.u, this.pluck.u, ...this.rings.map((r) => r.u)]) u.uCol.value.copy(theirs); (this.dots.material as THREE.MeshBasicMaterial).color.copy(mine);
  }

  /** Shows how far a slide reaches for every ball, not only for the far ones: while you learn it. */
  stretch = false;

  /** Shows a place to run to, or none. */
  spot(at: [number, number] | null) { this.place_.visible = !!at; if (at) this.place_.position.set(at[0], 0.017, at[1]); }

  /** The whole way of a flying ball. It is worked out once for every throw, and again when a bank or its thrower sends it somewhere else. */
  private wayOf(b: Ball, now: number) {
    let w = this.ways.get(b); if (!w || b.age < w.age - 1e-6 || b.banks !== w.banks || b.ax !== w.ax) this.ways.set(b, (w = { t0: now, age: b.age, banks: b.banks, ax: b.ax, way: forecast(b) })); else w.age = b.age;
    return { way: w.way, i: Math.max(0, Math.round((now - w.t0) / DT)) };
  }

  /** Where to stand for this ball, and how long until it is there. */
  meets(a: Athlete, b: Ball, now: number): Meet | null { const { way, i } = this.wayOf(b, now); return meet(a, b, way, i); }

  /** The way your ball would take if you let go now. */
  private toss(a: Athlete, foe: Athlete, held: Ball, aim: number): Spot[] {
    const w = a.swing ?? newSwing(a, held, false, false), q = w.sent, b: Ball = { ...held, bands: [], power: held.power === 'crystal' || held.power === 'avalanche' ? held.power : null }, kind = q?.kind ?? kindOf(a); b.x = a.x; b.z = a.z + orbit(b.value) * ahead(a.side);
    launch(b, kind, ...goal(kind, a.side, q?.ax ?? aim, 0, foe.z), b.power === 'crystal' ? POWER.ice : speedFor(w, b.value, q?.turns ?? w.passes + w.angle / (Math.PI * 2), !!q?.clean), (q?.lean ?? a.lean) * THROW.lean);
    return forecast(b, 2);
  }

  update(a: Athlete, foe: Athlete, held: Ball | undefined, balls: Ball[], now: number, aim: number, dt: number, t: number, show: { path: boolean; ring: boolean; aim: boolean }) {
    const ease = (u: { value: number }, to: number, quick = 14) => { u.value += (to - u.value) * (1 - Math.exp(-dt * quick)); return u.value > 0.01; };
    this.uS.uT.value = this.uW.uT.value = t; this.aim.visible = ease(this.uA.uK, show.aim ? 1 : 0); this.rail.visible = ease(this.uR.uK, show.aim ? 1 : 0);

    // Your throw.
    let n = 0, deep = -AIM.deep; const w = a.swing, mine = show.path && !!held && (held.state === 'pack' || !!w);
    // A ball of yours that still waits listens to the marker: its lane goes along.
    const waits = show.path ? balls.find((b) => b.by === a.side && b.wait > 0) : undefined;
    if (waits && !mine) { const way = forecast({ ...waits, ax: aim, wait: DT }).slice(1); if (way.length > 2) this.mine.lay(way, () => 1); this.mine.u.uFill.value = 0.8 + 0.2 * Math.sin(t * 14); }
    if (mine) {
      const all = this.toss(a, foe, held, aim), kind = w?.sent?.kind ?? kindOf(a), high = kind === 'lob' || kind === 'smash', r = radius(held.value);
      // What goes high or slams down ends, for the eye, where it meets the snow.
      const down = high ? all.findIndex((p, i) => i > 6 && p.y <= r + 0.04) : -1, way = down > 0 ? all.slice(0, down + 1) : all; if (down > 0) deep = all[down].z;
      this.mine.lay(way, () => 1); this.mine.u.uFill.value = a.push > 0 ? 0.14 : 0.3;
      if (high) for (let i = 4; i < way.length && n < DOTS; i += 5) { const p = way[i]; this.s.setScalar(0.05 * (1 - (n / DOTS) * 0.4)); this.m.compose(this.v.set(p.x, p.y, p.z), this.q, this.s); this.dots.setMatrixAt(n++, this.m); }
      if (w && !w.sent) this.uW.uP.value = Math.min(3, w.passes + w.angle / (Math.PI * 2));
    }
    const goes = this.aim.position; goes.set(a.swing?.sent?.ax ?? aim, 0.02, Math.abs(goes.z - deep) > 6 ? deep : goes.z + (deep - goes.z) * (1 - Math.exp(-dt * 30)));
    this.mine.fade(mine || waits ? 1 : 0, dt, mine || waits ? 30 : 9); this.dots.count = n; this.dots.visible = n > 0; if (n) this.dots.instanceMatrix.needsUpdate = true;
    this.turns.visible = ease(this.uW.uK, mine && w && !w.serve && a.push <= 0 && !w.sent ? 1 : 0, 18); this.turns.position.set(a.x, 0.019, a.z);

    // Whatever is on its way to you: its band, the circle to stand in, and the ring that closes. An echo gets its own.
    const near = show.ring && a.hands !== 'down' ? balls.filter((b) => (b.state === 'fly' || b.state === 'stuck' || (b.state === 'wait' && b.wait < 0.6)) && aimedAt(b) === a.side) : [], main = near.find((b) => !b.echo);
    if (main) { const f = ahead(a.side), way = this.wayOf(main, now).way.filter((p, k, all) => -p.z * f > -0.4 && (!k || p.z !== all[k - 1].z)); if (way.length > 2) { this.theirs.lay(way, (p) => Math.min(1, Math.max(0, (3 - p.y) / 0.8))); this.theirs.u.uFill.value = main.wait > 0 ? 0.36 : 0.24; } }
    this.theirs.fade(main ? 0.85 : 0, dt, main ? 20 : 12);
    for (const r of this.rings) if (r.ball && !near.includes(r.ball)) r.ball = null;
    for (const b of near) if (!this.rings.some((r) => r.ball === b)) { const r = this.rings.find((q) => !q.ball); if (r) { r.ball = b; r.fresh = true; r.u.uHot.value = 0; } }
    for (const r of this.rings) {
      const b = r.ball, at = b ? this.meets(a, b, now) : null, u = r.u; let k = 0, on = 0, hot = 0;
      if (b && at && at.eta > -CATCH.late) {
        const reach = at.reach + at.r, low = at.reach < CATCH.reach; k = Math.min(1, (1.35 - at.eta) * 4) * (b.echo ? 0.7 : 1);
        on = Math.abs(a.x - at.x) <= (isSliding(a) ? CATCH.slideReach + at.r : reach) && Math.abs(a.z - at.z) < 0.5 ? 1 : 0; hot = Math.abs(at.eta) < CATCH.perfect * 1.6 ? on : 0;
        r.far = low || (!r.fresh && r.far) || dash(a, b, at) || (this.stretch && at.y < CATCH.slideHigh); ease(u.uBury, arrives(b) >= 3 && Math.abs(at.z) > COURT.half - shoveOf(b) + PUSH.bury - BACK ? 1 : 0, 22); u.uHome.value = reach; u.uFar.value = !r.far ? 0 : low ? CATCH.slideReach + at.r : Math.max(reach, u.uFar.value) + (CATCH.slideReach + at.r - Math.max(reach, u.uFar.value)) * (1 - Math.exp(-dt * 22)); u.uIn.value = reach + Math.max(0, at.eta) * 2.2;
        if (r.fresh) { r.at.set(at.x, at.z); r.fresh = false; u.uK.value = 0; } else r.at.lerp(this.v2.set(at.x, at.z), 1 - Math.exp(-dt * 40));
      }
      const seen = ease(u.uK, Math.max(0, k), 18); ease(u.uOn, on, 25); ease(u.uHot, hot, 45); r.m.visible = seen; r.m.position.set(r.at.x, 0.018, r.at.y); u.uAt.value = r.at.x + COURT.half - r.at.y;
    }
    // Where a Time Snowball will hang: stand within an arm of it with open mitts, and it is yours before it flies on. A lob hangs too high for that.
    const hung = near.find((b) => b.power === 'time' && b.rush === 1), take = this.pluck.u; let there = 0;
    if (hung) {
      const { way, i } = this.wayOf(hung, now), p = hangs(hung, way, i);
      if (p) { there = 1; this.pluck.m.position.set(p.x, 0.018, p.z); take.uHome.value = p.reach; take.uIn.value = p.reach + (p.at - i) * DT * 2.2; ease(take.uOn, Math.hypot(a.x - p.x, a.z - p.z) <= p.reach ? 1 : 0, 25); ease(take.uHot, hung.wait > 0 ? 1 : 0, 45); }
    }
    this.pluck.m.visible = ease(take.uK, there, there ? 18 : 30);
    // How far that ball would shove you: whoever stands on the stripes ends in the bank.
    const shove = main && !main.banks && arrives(main) >= 3 ? shoveOf(main) - PUSH.bury + BACK : 0, from = COURT.half - (shove || this.uE.uDeep.value);
    if (shove) { this.uE.uDeep.value = shove; this.edge.scale.set(COURT.wide, 1, shove / 2); } this.edge.position.set(0, 0.0165, -ahead(a.side) * (COURT.half - this.uE.uDeep.value / 2)); this.edge.visible = ease(this.uE.uK, shove ? (Math.abs(a.z) > from ? 1 : 0.55) : 0, 12);

    // Where a crystal will go, drawn on the snow for both of you.
    let q = 0; for (const b of balls) if (b.power === 'crystal' && b.state === 'fly') {
      const { way, i } = this.wayOf(b, now), step = 11, from = step - (i % step);
      for (let k = i + from; k < way.length && k < i + 200 && q < TRACE; k += step) { const p = way[k], o = way[Math.max(0, k - 2)]; this.e.set(0, Math.atan2(p.x - o.x, p.z - o.z), 0); this.m.compose(this.v.set(p.x, 0.016, p.z), this.q.setFromEuler(this.e), this.s.set(0.07 * (1 - (k - i) / 260), 1, 0.34)); this.trace.setMatrixAt(q++, this.m); }
    }
    this.q.identity(); this.trace.count = q; this.trace.visible = q > 0; if (q) this.trace.instanceMatrix.needsUpdate = true;
    if (this.all) for (const m of this.group.children) { m.visible = true; const i = m as THREE.InstancedMesh; if (i.isInstancedMesh) i.count = Math.max(1, i.count); }
  }
  private v2 = new THREE.Vector2();
}
