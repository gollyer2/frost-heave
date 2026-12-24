import * as THREE from 'three';
import { ahead, type Side } from '../sim/court.ts';
import { COURT } from '../sim/tune.ts';
import { NOISE } from './noise.ts';
import { snowy } from './snow.ts';
import { even, strokes } from './yarn.ts';

const WIDE = COURT.wide * 2 + 1.6, HIGH = 3.2, PX = 128, MOST = 0.62;

/** Way of the snow from the foot over the face to the top: how far behind the edge of the court, how high. */
const PROFILE: [number, number][] = [[-0.42, 0], [-0.26, 0.1], [-0.12, 0.28], [-0.04, 0.6], [0, 1], [0.04, 1.5], [0.1, 2], [0.2, 2.4], [0.38, 2.72], [0.66, 2.92], [1.1, 3.02], [1.9, 3.04], [3.4, 2.9]];

/**
 * A wall of soft snow that keeps the shape of everybody who was thrown into it.
 * The shape is taken from the figure itself in the moment it lies in there.
 * The wall is only bent roughly to that shape; every pixel then looks for the true edge along its own line of sight.
 */
export class Bank {
  mesh: THREE.Mesh; map: THREE.WebGLRenderTarget; side: Side;
  /** Somebody else has painted its map. */
  touched() { this.stale = true; }
  u: Record<string, THREE.IUniform>;
  private cam: THREE.OrthographicCamera; private press: THREE.ShaderMaterial; private pressSkin: THREE.ShaderMaterial; private wipe = true; private stale = true; private scene = new THREE.Scene(); private dot: THREE.Mesh;
  /** The pressed shape with a soft, broken edge: what the wall is drawn from. */
  private worn: THREE.WebGLRenderTarget; private wear = new THREE.Scene(); private flat = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);

  constructor(side: Side, sun: THREE.Vector3) {
    this.side = side;
    const s = -ahead(side);
    this.map = new THREE.WebGLRenderTarget(Math.round(WIDE * PX), Math.round(HIGH * PX), { type: THREE.HalfFloatType, depthBuffer: false });
    this.worn = new THREE.WebGLRenderTarget(this.map.width, this.map.height, { type: THREE.HalfFloatType, depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
    const nx = 460, rows: [number, number][] = [];
    for (let i = 0; i < PROFILE.length - 1; i++) { const [a, b] = [PROFILE[i], PROFILE[i + 1]], n = Math.max(1, Math.round(Math.hypot(b[0] - a[0], b[1] - a[1]) / (a[1] < 2.7 ? 0.0235 : 0.12))); for (let k = 0; k < n; k++) rows.push([a[0] + ((b[0] - a[0]) * k) / n, a[1] + ((b[1] - a[1]) * k) / n]); }
    rows.push(PROFILE[PROFILE.length - 1]);
    const pos: number[] = [], ix: number[] = [];
    for (const [d, y] of rows) for (let i = 0; i <= nx; i++) pos.push(((i / nx) - 0.5) * WIDE, y, d);
    for (let r = 0; r < rows.length - 1; r++) for (let i = 0; i < nx; i++) { const a = r * (nx + 1) + i, b = a + nx + 1; if (s > 0) ix.push(a, b, a + 1, a + 1, b, b + 1); else ix.push(a, a + 1, b, a + 1, b + 1, b); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(pos.map(() => 0), 3)); g.setIndex(ix);
    this.u = { uSunDir: { value: sun }, uHole: { value: this.worn.texture }, uS: { value: s }, uHalf: { value: COURT.half }, uWide: { value: new THREE.Vector2(WIDE, HIGH) }, uCut: { value: 0 } };
    const m = new THREE.MeshStandardMaterial({ color: '#eff3fb', roughness: 0.95 });
    const shape = `uniform sampler2D uHole; uniform vec2 uWide; uniform float uS,uHalf;
      vec2 huv(vec2 p){ return vec2(p.x/uWide.x+.5,p.y/uWide.y); }
      float hole(vec2 p,float lod){ return textureLod(uHole,huv(p),lod).r; }
      float grain(vec3 p){ return vn3(p)+vn3(p*2.7+5.)*.45; }
      float crust(vec2 p){ return .5+gn(p*1.6)*.62+gn(mat2(.8,.6,-.6,.8)*p*3.9)*.27+gn(mat2(.6,-.8,.8,.6)*p*9.7)*.12+(vn(p*27.)-.5)*.07+(vn(p*63.)-.5)*.045; }`;
    snowy(m, this.u, /* glsl */ `
        if(uCut>.5&&vW.y>.34+vn(vec2(vW.x*3.,1.))*.1) discard;
        // Along the line of sight, from the face of the wall inwards, up to the first snow: k is how far sideways for every metre in.
        vec3 D=normalize(vW-cameraPosition); vec2 k=D.xy/max(D.z*uS,.16), q2=vB; float h1=0., past=dot(normalize(vWN),uSunDir), px=length(cameraPosition-vW)*.0006, lod=clamp(log2(px*${PX}.),0.,4.), hx=0., hy=0.;
        sunlit=smoothstep(-.02,.13,past); // No sun comes through the wall.
        if(uCut<.5&&textureLod(uHole,huv(vB),5.).r>.0003){ // The rim that is left when the camera stands in the bank has no holes: they would show as blue splinters.
          float from=max(0.,uS*(cameraPosition.z-vW.z)+vH+.03), d=from, last=from, go=(${(MOST + 0.04).toFixed(2)}-from)/26.;
          for(int i=0;i<27;i++){ if(hole(vB+k*(d-vH),lod)<=d+.0008) break; last=d; d+=go; }
          if(d>from) for(int i=0;i<6;i++){ float mid=(last+d)*.5; if(hole(vB+k*(mid-vH),lod)<=mid+.0008) d=mid; else last=mid; }
          q2=vB+k*(d-vH); h1=d; float e2=max(.012,px);
          hx=(hole(q2+vec2(e2,0.),lod)-hole(q2-vec2(e2,0.),lod))/(2.*e2); hy=(hole(q2+vec2(0.,e2),lod)-hole(q2-vec2(0.,e2),lod))/(2.*e2);
          // Towards the sun: does the edge stand in the way?
          float front=-uSunDir.z*uS; if(h1>.01&&front>.05){ vec2 ks=uSunDir.xy/front; float go2=h1/20., dark=0.; for(int i=0;i<20;i++){ float t=go2*(float(i)+.6); dark=max(dark,h1-t-hole(q2+ks*t,lod)); } sunlit*=1.-smoothstep(.0,.04,dark); }
        }
        // The slope of the wall itself, then the hollow in it, whose sides face its middle, then the crumbs.
        vec3 sm=normalize(vWN); float g0=crust(q2*1.3); vec2 gr=vec2(crust(q2*1.3+vec2(.03,0.))-g0,crust(q2*1.3+vec2(0.,.03))-g0);
        wn=normalize(sm/max(abs(sm.z),.25)+vec3(hx,hy,0.)); float inside=smoothstep(.004,.05,h1); wn=normalize(wn+vec3(-gr.x,-gr.y*.6,0.)*.8*(1.-inside));
        if(inside>0.){ // Broken snow is rough in every direction, also into the wall.
          vec3 p3=vec3(q2,h1)*21., s3=vec3(.3,0.,0.); float c0=grain(p3); vec3 g3=vec3(grain(p3+s3.xyy),grain(p3+s3.yxy),(grain(p3+s3.yyx))*1.)-c0; g3.z*=uS; wn=normalize(wn-(g3-wn*dot(g3,wn))*1.5*inside); }
        // The deeper and narrower, the less sky: dark blue, and no lantern reaches in.
        float deep=clamp((h1-hole(q2,3.))*.9+(h1-hole(q2,4.6))*1.7+(h1-hole(q2,6.))*.7+h1*.35,0.,1.); deep=1.-exp(-deep*2.6); shade=1.-deep*.8; lamplit=1.-smoothstep(.0,.16,h1)*.94;
        tint=mix(vec3(1.),vec3(.36,.52,.9),deep); tint*=mix(vec3(.80,.86,.95),vec3(1.06),smoothstep(.05,.8,g0+(vn(q2*41.)-.5)*.18));`, `varying float vH; varying vec2 vB; uniform float uCut; ${shape}\n#define SOFT .55\n`);
    const was = m.onBeforeCompile;
    m.onBeforeCompile = (sh, r) => {
      was.call(m, sh, r);
      sh.vertexShader = sh.vertexShader.replace('#include <common>', `#include <common>\nvarying float vH; varying vec2 vB; uniform float uCut; ${NOISE} ${shape}
          float bumps(vec2 p){ return gn(p*.9+uS*7.)*.34+gn(mat2(.8,.6,-.6,.8)*p*2.1+3.)*.13+gn(p*5.3)*.04; }
          vec3 at(vec3 p){ float b=bumps(p.xy+vec2(0.,p.z)); float low=smoothstep(0.,.5,p.y); return vec3(p.x,p.y*(1.+.05*(vn(vec2(p.x*.8,uS))-.5)*smoothstep(.5,1.7,p.y))+b*.25*smoothstep(1.8,3.,p.y),uS*(uHalf+p.z+b*(.35+.35*low)+.12)); }`)
        .replace('#include <beginnormal_vertex>', 'vec3 p0=at(position); float ee=.03; float yy=position.y>2.8?0.:ee; vec3 px=at(position+vec3(ee,0.,0.))-p0, py=at(position+vec3(0.,yy,yy>0.?0.:ee))-p0; vec3 objectNormal=-uS*normalize(cross(px,py)); vH=hole(position.xy,0.)*step(position.z,.6)*(1.-uCut); vB=position.xy; p0.z+=uS*vH;')
        .replace('#include <begin_vertex>', 'vec3 transformed=p0;');
    };
    this.mesh = new THREE.Mesh(g, m); this.mesh.receiveShadow = false; this.mesh.frustumCulled = false;

    this.cam = new THREE.OrthographicCamera(-WIDE / 2, WIDE / 2, HIGH, 0, -50, 50); this.cam.position.set(0, 0, 0);
    // Everything of a figure that reaches behind the edge presses the snow back that far.
    const fragmentShader = `varying float vD; void main(){ if(vD<=.02) discard; gl_FragColor=vec4(min(vD+.05,${MOST}),0.,0.,1.); }`, o = { side: THREE.DoubleSide, depthTest: false, depthWrite: false, transparent: true, blending: THREE.CustomBlending, blendEquation: THREE.MaxEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, uniforms: { uS: { value: s }, uHalf: { value: COURT.half } }, fragmentShader } as THREE.ShaderMaterialParameters;
    this.press = new THREE.ShaderMaterial({ ...o, vertexShader: 'varying float vD; uniform float uS,uHalf; void main(){ vec4 w=modelMatrix*vec4(position,1.); vD=w.z*uS-uHalf; gl_Position=projectionMatrix*viewMatrix*w; }' });
    this.pressSkin = new THREE.ShaderMaterial({ ...o, vertexShader: '#include <common>\n#include <skinning_pars_vertex>\nvarying float vD; uniform float uS,uHalf; void main(){\n#include <skinbase_vertex>\nvec3 transformed=position;\n#include <skinning_vertex>\nvec4 w=modelMatrix*vec4(transformed,1.); vD=w.z*uS-uHalf; gl_Position=projectionMatrix*viewMatrix*w; }' });
    this.dot = new THREE.Mesh(new THREE.SphereGeometry(1, 16, 12), this.press); this.scene.add(this.dot);
    // Snow breaks off in crumbs, so no edge stays as clean as it was pressed.
    this.wear.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { uRaw: { value: this.map.texture }, uWide: this.u.uWide }, vertexShader: 'varying vec2 vU; void main(){ vU=uv; gl_Position=vec4(position.xy,0.,1.); }', fragmentShader: `varying vec2 vU; uniform sampler2D uRaw; uniform vec2 uWide; ${NOISE}
      float raw(vec2 p){ return texture2D(uRaw,vec2(p.x/uWide.x+.5,p.y/uWide.y)).r; }
      void main(){ vec2 p=vec2((vU.x-.5)*uWide.x,vU.y*uWide.y); p+=vec2(vn(p*14.)-.5,vn(p*14.+9.)-.5)*.04+vec2(vn(p*37.+3.)-.5,vn(p*37.+17.)-.5)*.007;
        float d=raw(p)*2., w=2.; for(int i=0;i<12;i++){ float a=float(i)*2.3999, l=.017*sqrt((float(i)+.7)/12.), g=exp(-l*l*5200.); d+=raw(p+vec2(cos(a),sin(a))*l)*g; w+=g; } gl_FragColor=vec4(d/w,0.,0.,1.); }` })));
  }

  /** Is the camera behind this bank? Then only its foot is drawn, so that it hides nothing. */
  behind(cam: THREE.Vector3) { this.u.uCut.value = cam.z * -ahead(this.side) > COURT.half - 0.3 ? 1 : 0; }

  clear() { this.wipe = true; }

  private begin(r: THREE.WebGLRenderer) {
    this.stale = true;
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

  /** Before the wall is drawn: takes over what was pressed into it since. */
  ready(r: THREE.WebGLRenderer) {
    if (!this.wipe && !this.stale) return;
    const was = r.getRenderTarget(), auto = r.autoClear; if (this.wipe) this.begin(r);
    r.setRenderTarget(this.worn); r.autoClear = false; r.render(this.wear, this.flat); r.setRenderTarget(was); r.autoClear = auto; this.stale = false;
  }
}
