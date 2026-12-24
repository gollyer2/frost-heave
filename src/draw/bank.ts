import * as THREE from 'three';
import { ahead, type Side } from '../sim/court.ts';
import { COURT } from '../sim/tune.ts';
import { NOISE } from './noise.ts';
import { snowy } from './snow.ts';
import { even, strokes } from './yarn.ts';

const WIDE = COURT.wide * 2 + 1.6, HIGH = 3.2;

/** Way of the snow from the foot over the face to the top: how far behind the edge of the court, how high. */
const PROFILE: [number, number][] = [[-0.42, 0], [-0.26, 0.1], [-0.12, 0.28], [-0.04, 0.6], [0, 1], [0.04, 1.5], [0.1, 2], [0.2, 2.4], [0.38, 2.72], [0.66, 2.92], [1.1, 3.02], [1.9, 3.04], [3.4, 2.9]];

/**
 * A wall of soft snow that keeps the shape of everybody who was thrown into it.
 * The shape is taken from the figure itself in the moment it lies in there.
 */
export class Bank {
  mesh: THREE.Mesh; map: THREE.WebGLRenderTarget; side: Side;
  u: Record<string, THREE.IUniform>;
  private cam: THREE.OrthographicCamera; private press: THREE.ShaderMaterial; private pressSkin: THREE.ShaderMaterial; private wipe = true; private scene = new THREE.Scene(); private dot: THREE.Mesh;

  constructor(side: Side, sun: THREE.Vector3) {
    this.side = side;
    const s = -ahead(side), px = 72;
    this.map = new THREE.WebGLRenderTarget(Math.round(WIDE * px), Math.round(HIGH * px), { type: THREE.HalfFloatType, depthBuffer: false });
    const nx = 460, rows: [number, number][] = [];
    for (let i = 0; i < PROFILE.length - 1; i++) { const [a, b] = [PROFILE[i], PROFILE[i + 1]], n = Math.max(1, Math.round(Math.hypot(b[0] - a[0], b[1] - a[1]) / (a[1] < 2.7 ? 0.0235 : 0.12))); for (let k = 0; k < n; k++) rows.push([a[0] + ((b[0] - a[0]) * k) / n, a[1] + ((b[1] - a[1]) * k) / n]); }
    rows.push(PROFILE[PROFILE.length - 1]);
    const pos: number[] = [], ix: number[] = [];
    for (const [d, y] of rows) for (let i = 0; i <= nx; i++) pos.push(((i / nx) - 0.5) * WIDE, y, d);
    for (let r = 0; r < rows.length - 1; r++) for (let i = 0; i < nx; i++) { const a = r * (nx + 1) + i, b = a + nx + 1; if (s > 0) ix.push(a, b, a + 1, a + 1, b, b + 1); else ix.push(a, a + 1, b, a + 1, b + 1, b); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(pos.map(() => 0), 3)); g.setIndex(ix);
    this.u = { uSunDir: { value: sun }, uHole: { value: this.map.texture }, uS: { value: s }, uHalf: { value: COURT.half }, uWide: { value: new THREE.Vector2(WIDE, HIGH) }, uHt: { value: new THREE.Vector2(1 / this.map.width, 1 / this.map.height) }, uCut: { value: 0 } };
    const m = new THREE.MeshStandardMaterial({ color: '#eff3fb', roughness: 0.95 });
    const shape = `uniform sampler2D uHole; uniform vec2 uWide,uHt; uniform float uS,uHalf;
      float bumps(vec2 p){ return (vn(p*.9+uS*7.)-.5)*.34+(vn(p*2.3+3.)-.5)*.11+(vn(p*6.1)-.5)*.03; }
      vec2 huv(vec2 p){ return vec2(p.x/uWide.x+.5,p.y/uWide.y); }
      // Deep where somebody lies, with a broken edge.
      float hole(vec2 p){ vec2 j=vec2(vn(p*14.)-.5,vn(p*14.+9.)-.5)*.045; vec2 uv=huv(p+j); float d=texture2D(uHole,uv).r*.4; for(int i=0;i<4;i++){ vec2 o=vec2(i<2?1.:-1.,(i&1)==0?1.:-1.)*uHt*1.4; d+=texture2D(uHole,uv+o).r*.15; } return d; }`;
    snowy(m, this.u, /* glsl */ `
        float hd=vH; vec2 q2=vB; float e2=.022; float h1=hole(q2),hx=hole(q2+vec2(e2,0.))-h1,hy=hole(q2+vec2(0.,e2))-h1;
        // The slope of the wall itself, then the hollow in it, then the crumbs.
        vec3 sm=normalize(vWN);
        float g0=relief(q2*1.3); vec2 gr=vec2(relief(q2*1.3+vec2(.03,0.))-g0,relief(q2*1.3+vec2(0.,.03))-g0)/.03*.03;
        // Seen from the court the hollow goes away from you, so its slopes face its middle.
        vec3 wall=normalize(sm+vec3(hx,hy,0.)/e2*.35*clamp(abs(sm.z)*1.4,0.,1.)); wn=normalize(wall+vec3(-gr.x,-gr.y*.6,0.)*.8);
        shade=1.-clamp(h1*1.5,0.,.72); tint=mix(vec3(1.),vec3(.66,.78,1.),clamp(h1*1.8,0.,.8));
        if(uCut>.5&&vW.y>.34+vn(vec2(vW.x*3.,1.))*.1) discard;`, `varying float vH; varying vec2 vB; uniform float uCut; ${shape}`);
    const was = m.onBeforeCompile;
    m.onBeforeCompile = (sh, r) => {
      was.call(m, sh, r);
      sh.vertexShader = sh.vertexShader.replace('#include <common>', `#include <common>\nvarying float vH; varying vec2 vB; ${NOISE} ${shape}
          vec3 at(vec3 p){ float b=bumps(p.xy+vec2(0.,p.z)); float h=hole(p.xy)*step(p.z,.6); float low=smoothstep(0.,.5,p.y); return vec3(p.x,p.y*(1.+.05*(vn(vec2(p.x*.8,uS))-.5)*smoothstep(.5,1.7,p.y))+b*.25*smoothstep(1.8,3.,p.y),uS*(uHalf+p.z+b*(.35+.35*low)+.12+h)); }`)
        .replace('#include <beginnormal_vertex>', 'vec3 p0=at(position); float ee=.03; float yy=position.y>2.8?0.:ee; vec3 px=at(position+vec3(ee,0.,0.))-p0, py=at(position+vec3(0.,yy,yy>0.?0.:ee))-p0; vec3 objectNormal=-uS*normalize(cross(px,py)); vH=hole(position.xy); vB=position.xy;')
        .replace('#include <begin_vertex>', 'vec3 transformed=p0;');
    };
    this.mesh = new THREE.Mesh(g, m); this.mesh.receiveShadow = false; this.mesh.frustumCulled = false;

    this.cam = new THREE.OrthographicCamera(-WIDE / 2, WIDE / 2, HIGH, 0, -50, 50); this.cam.position.set(0, 0, 0);
    // Everything of a figure that reaches behind the edge presses the snow back that far.
    const fragmentShader = 'varying float vD; void main(){ if(vD<=.02) discard; gl_FragColor=vec4(min(vD+.05,.62),0.,0.,1.); }', o = { side: THREE.DoubleSide, depthTest: false, depthWrite: false, transparent: true, blending: THREE.CustomBlending, blendEquation: THREE.MaxEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, uniforms: { uS: { value: s }, uHalf: { value: COURT.half } }, fragmentShader } as THREE.ShaderMaterialParameters;
    this.press = new THREE.ShaderMaterial({ ...o, vertexShader: 'varying float vD; uniform float uS,uHalf; void main(){ vec4 w=modelMatrix*vec4(position,1.); vD=w.z*uS-uHalf; gl_Position=projectionMatrix*viewMatrix*w; }' });
    this.pressSkin = new THREE.ShaderMaterial({ ...o, vertexShader: '#include <common>\n#include <skinning_pars_vertex>\nvarying float vD; uniform float uS,uHalf; void main(){\n#include <skinbase_vertex>\nvec3 transformed=position;\n#include <skinning_vertex>\nvec4 w=modelMatrix*vec4(transformed,1.); vD=w.z*uS-uHalf; gl_Position=projectionMatrix*viewMatrix*w; }' });
    this.dot = new THREE.Mesh(new THREE.SphereGeometry(1, 16, 12), this.press); this.scene.add(this.dot);
  }

  /** Is the camera behind this bank? Then only its foot is drawn, so that it hides nothing. */
  behind(cam: THREE.Vector3) { this.u.uCut.value = cam.z * -ahead(this.side) > COURT.half - 0.3 ? 1 : 0; }

  clear() { this.wipe = true; }

  private begin(r: THREE.WebGLRenderer) {
    r.setRenderTarget(this.map); r.autoClear = false;
    if (this.wipe) { r.setClearColor(0, 0); r.clear(true, false, false); this.wipe = false; }
  }

  /** Leaves the shape of a figure in the snow. */
  shape(r: THREE.WebGLRenderer, who: THREE.Object3D) {
    const was = r.getRenderTarget(), auto = r.autoClear, back: [THREE.Mesh, THREE.Material | THREE.Material[]][] = [], sh = r.shadowMap.enabled;
    this.begin(r); r.shadowMap.enabled = false;
    who.updateMatrixWorld(true);
    who.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) { back.push([m, m.material]); m.material = (m as THREE.SkinnedMesh).isSkinnedMesh ? this.pressSkin : this.press; } });
    const parent = who.parent; const s = new THREE.Scene(); s.matrixWorldAutoUpdate = false; s.children.push(who); // borrowed for one picture, it stays where it is
    r.render(s, this.cam); s.children.length = 0; who.parent = parent;
    for (const [m, q] of back) m.material = q;
    r.shadowMap.enabled = sh; r.setRenderTarget(was); r.autoClear = auto;
  }

  /** Leaves the mark of a ball. */
  dent(r: THREE.WebGLRenderer, x: number, y: number, size: number) {
    const was = r.getRenderTarget(), auto = r.autoClear;
    this.begin(r); this.dot.position.set(x, y, -ahead(this.side) * (COURT.half + size * 0.15)); this.dot.scale.setScalar(size * 1.08); this.dot.updateMatrixWorld();
    r.render(this.scene, this.cam); r.setRenderTarget(was); r.autoClear = auto;
  }

  /** Presses a word into the snow. (x, y) is the middle, size the height of the capitals; read from the court. */
  write(r: THREE.WebGLRenderer, word: string, x: number, y: number, size: number, thick: number, deep = 0.17) {
    const { lines, width } = strokes(word, 215), k = size / 700, mirror = ahead(this.side);
    const was = r.getRenderTarget(), auto = r.autoClear; this.begin(r); this.dot.scale.setScalar(thick / 2);
    for (const l of lines) for (const p of even(l, (thick * 0.16) / k)) { this.dot.position.set(x + (p.x - width / 2) * k * mirror, y + (350 - p.y) * k, -mirror * (COURT.half + deep)); this.dot.updateMatrixWorld(); r.render(this.scene, this.cam); }
    r.setRenderTarget(was); r.autoClear = auto;
  }

  /** Nothing to draw yet, but the map has to be empty before it is looked at. */
  ready(r: THREE.WebGLRenderer) { if (this.wipe) { const w = r.getRenderTarget(), a = r.autoClear; this.begin(r); r.setRenderTarget(w); r.autoClear = a; } }
}
