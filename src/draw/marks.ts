import * as THREE from 'three';
import { COURT } from '../sim/tune.ts';
import { NOISE } from './noise.ts';

/** What can be pressed into the snow. */
const TRENCH = 0, FOOT = 1, SPLAT = 2, PIT = 3, HEAP = 4;
const MOST = 512;

/**
 * Remembers what happened to the court. One picture holds how deep the snow is dug and heaped, another which dye lies
 * on it. Nothing here moves anybody: marks are for show, the court stays fair.
 */
export class Marks {
  /** The court with a rim around it, in metres. */
  static W = COURT.wide * 2 + 1.5; static L = COURT.half * 2 + 1.5;
  dig: THREE.WebGLRenderTarget; dye: THREE.WebGLRenderTarget;
  private scene = new THREE.Scene(); private cam: THREE.OrthographicCamera; private mesh: THREE.Mesh; private geo = new THREE.InstancedBufferGeometry();
  private a = new THREE.InstancedBufferAttribute(new Float32Array(MOST * 4), 4); private b = new THREE.InstancedBufferAttribute(new Float32Array(MOST * 4), 4); private c = new THREE.InstancedBufferAttribute(new Float32Array(MOST * 4), 4);
  private n = 0; private painted = false; private wipe = true;
  private digM: THREE.ShaderMaterial; private dyeM: THREE.ShaderMaterial;

  constructor(perMetre: number) {
    const w = Math.round(Marks.W * perMetre), h = Math.round(Marks.L * perMetre);
    this.dig = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, depthBuffer: false });
    this.dye = new THREE.WebGLRenderTarget(w, h, { type: THREE.UnsignedByteType, depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, anisotropy: 8 });
    this.cam = new THREE.OrthographicCamera(-Marks.W / 2, Marks.W / 2, Marks.L / 2, -Marks.L / 2, -1, 1);
    this.geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); this.geo.setIndex([0, 1, 2, 0, 2, 3]);
    for (const [k, v] of [['aA', this.a], ['aB', this.b], ['aC', this.c]] as const) { v.setUsage(THREE.DynamicDrawUsage); this.geo.setAttribute(k, v); }
    // Picture up is towards the rival, so z runs downwards.
    const vertexShader = `attribute vec4 aA,aB,aC; varying vec2 vP; varying vec4 vB,vC; flat varying float vT; varying vec2 vW;
      void main(){ vec2 p=position.xy*aB.xy; float c=cos(aA.z),s=sin(aA.z); vec2 w=vec2(p.x*c-p.y*s,p.x*s+p.y*c)+aA.xy; vP=p; vB=aB; vC=aC; vT=aA.w; vW=w; gl_Position=projectionMatrix*vec4(w.x,-w.y,0.,1.); }`;
    const common = `varying vec2 vP; varying vec4 vB,vC; flat varying float vT; varying vec2 vW; ${NOISE}
      // How far inside a splash of snow or dye this place is: lobes, and drops flung ahead.
      float splash(vec2 p,float r,float seed){ float l=length(p)/r, an=atan(p.y,p.x); float lobes=.50+.26*vn(vec2(an*1.9+seed*7.,seed))+.20*vn(vec2(an*5.3-seed*3.,seed*2.)); lobes*=1.+.35*smoothstep(-.2,1.,cos(an))*vn(vec2(an*9.,seed*5.));
        float d=smoothstep(lobes+.05,lobes-.07,l); vec2 q=p/r*7.+seed*13.; vec2 i=floor(q),f=fract(q)-.5; float k=h21(i+seed); vec2 o=(vec2(h21(i+3.1),h21(i+7.7))-.5)*.5; float drop=smoothstep(.34*k,.34*k-.12,length(f-o))*step(.55,k)*smoothstep(1.,.62,l); return max(d,drop); }`;
    this.digM = new THREE.ShaderMaterial({ vertexShader, side: THREE.DoubleSide, depthTest: false, depthWrite: false, transparent: true, blending: THREE.CustomBlending, blendEquation: THREE.MaxEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor,
      fragmentShader: `${common}
      void main(){ vec2 h=vB.xy; float dig=0.,heap=0.,firm=0.; float g=vn(vW*38.)*.5+vn(vW*90.)*.5;
        if(vT<.5){ // a groove with crumbled rims
          float e=abs(vP.y)/(h.y*.62)+ (vn(vW*17.)-.5)*.35, en=max(0.,abs(vP.x)-(h.x-h.y))/(h.y*.62); e=length(vec2(e,en)); dig=vB.z*smoothstep(1.,.45,e)*(.86+.28*g); heap=vB.w*smoothstep(.85,1.12,e)*smoothstep(1.6,1.15,e)*(.4+1.1*g); firm=smoothstep(1.,.6,e);
        } else if(vT<1.5){ // a boot: ball and heel, with a waist
          vec2 p=vP/vec2(.155,.058); float wide=mix(.74,1.,smoothstep(-.35,.45,p.x))*mix(1.,.80,smoothstep(.62,1.,p.x)); float e=length(vec2(max(0.,abs(p.x)-.45)/.55,p.y/wide)); float arch=1.-.55*exp(-pow((p.x+.18)*4.6,2.)); float tread=.88+.12*step(.45,fract(p.x*5.2)); dig=vB.z*smoothstep(1.03,.80,e)*arch*tread; heap=vB.w*smoothstep(.95,1.12,e)*smoothstep(1.55,1.12,e)*(.3+g); firm=smoothstep(1.,.8,e);
        } else if(vT<2.5){ float R=h.x/1.4, d=splash(vP,R,vC.w); heap=vB.w*d*(.35+1.3*g); dig=vB.z*smoothstep(.45,.0,length(vP)/R);
        } else if(vT<3.5){ float l=length(vP)/h.x+(vn(vW*11.)-.5)*.30; dig=vB.z*smoothstep(.72,.1,l); heap=vB.w*smoothstep(.62,.8,l)*smoothstep(1.,.8,l)*(.3+1.2*g);
        } else { float l=length(vP/h); heap=vB.w*smoothstep(1.,.2,l+(g-.5)*.4)*(.5+g); }
        gl_FragColor=vec4(dig,heap,firm,1.); }` });
    this.dyeM = new THREE.ShaderMaterial({ vertexShader, side: THREE.DoubleSide, depthTest: false, depthWrite: false, transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor,
      fragmentShader: `${common} void main(){ if(vT<1.5||vT>2.5) discard; float R=vB.x/1.4, d=splash(vP,R,vC.w), g=vn(vW*30.)*.6+vn(vW*75.)*.4; float mid=1.-smoothstep(.25,.75,length(vP)/R); gl_FragColor=vec4(vC.rgb*(.86+.28*g),d*mix(.35+.6*smoothstep(.2,.65,g),.97,mid)); }` });
    this.mesh = new THREE.Mesh(this.geo, this.digM); this.mesh.frustumCulled = false; this.scene.add(this.mesh);
  }

  private put(type: number, x: number, z: number, angle: number, hx: number, hy: number, dig: number, heap: number, col?: THREE.Color, seed = Math.random()) {
    if (this.n >= MOST) return;
    const k = this.n++ * 4;
    this.a.array.set([x, z, angle, type], k); this.b.array.set([hx, hy, dig, heap], k); this.c.array.set([col?.r ?? 0, col?.g ?? 0, col?.b ?? 0, seed], k);
    if (col) this.painted = true;
  }

  /** A groove from one place to another, as heels or a sliding hip leave it. */
  groove(x0: number, z0: number, x1: number, z1: number, wide: number, deep: number) {
    const l = Math.hypot(x1 - x0, z1 - z0); if (l < 0.004) return;
    this.put(TRENCH, (x0 + x1) / 2, (z0 + z1) / 2, Math.atan2(z1 - z0, x1 - x0), l / 2 + wide * 1.2, wide * 1.7, deep, deep * 0.55);
  }
  /** One boot, angle along x to z. */
  boot(x: number, z: number, angle: number, deep = 0.028) { this.put(FOOT, x, z, angle, 0.21, 0.11, deep, deep * 0.5); }
  /** A ball bursts: dye and crumbs, thrown on the way it flew. */
  splash(x: number, z: number, vx: number, vz: number, size: number, col: THREE.Color) { this.put(SPLAT, x, z, Math.atan2(vz, vx), size * 1.4, size * 1.4, 0.02, 0.035, col); }
  pit(x: number, z: number, r: number, deep: number) { this.put(PIT, x, z, Math.random() * 6, r, r, deep, deep * 0.7); }
  heap(x: number, z: number, r: number, high: number) { this.put(HEAP, x, z, Math.random() * 6, r, r * 0.8, 0, high); }
  clear() { this.wipe = true; this.n = 0; }

  /** Draws what was added since the last picture. */
  flush(r: THREE.WebGLRenderer) {
    if (!this.wipe && !this.n) return;
    const auto = r.autoClear, was = r.getRenderTarget(); r.autoClear = false;
    if (this.wipe) { r.setClearColor(0, 0); for (const t of [this.dig, this.dye]) { r.setRenderTarget(t); r.clear(true, false, false); } this.wipe = false;
      // An empty picture on top, so that the small copies for the distance forget the old splashes too.
      this.geo.instanceCount = 0; this.mesh.material = this.dyeM; r.render(this.scene, this.cam); }
    if (this.n) {
      this.geo.instanceCount = this.n; for (const q of [this.a, this.b, this.c]) { q.clearUpdateRanges(); q.addUpdateRange(0, this.n * 4); q.needsUpdate = true; }
      this.mesh.material = this.digM; r.setRenderTarget(this.dig); r.render(this.scene, this.cam);
      if (this.painted) { this.mesh.material = this.dyeM; r.setRenderTarget(this.dye); r.render(this.scene, this.cam); this.painted = false; }
      this.n = 0;
    }
    r.setRenderTarget(was); r.autoClear = auto;
  }
}
