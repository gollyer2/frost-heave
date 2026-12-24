import * as THREE from 'three';
import { Light, type MoodName } from './light.ts';

export interface Quality { scale: number; samples: number; shadow: number; marks: number }
export const QUALITY = {
  low: { scale: 0.62, samples: 0, shadow: 1024, marks: 64 },
  medium: { scale: 0.85, samples: 2, shadow: 2048, marks: 84 },
  high: { scale: 1, samples: 4, shadow: 4096, marks: 100 },
} satisfies Record<string, Quality>;
export type QualityName = keyof typeof QUALITY;

const VS = 'varying vec2 vUv; void main(){ vUv=position.xy*.5+.5; gl_Position=vec4(position.xy,0.,1.); }';

/** Draws a full-screen picture with one shader. */
export class Quad {
  private mesh: THREE.Mesh; private scene = new THREE.Scene(); private cam = new THREE.Camera();
  constructor() {
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
    this.mesh = new THREE.Mesh(g); this.mesh.frustumCulled = false; this.scene.add(this.mesh);
  }
  draw(r: THREE.WebGLRenderer, m: THREE.Material, to: THREE.WebGLRenderTarget | null) { this.mesh.material = m; r.setRenderTarget(to); r.render(this.scene, this.cam); }
}
const pass = (fragmentShader: string, uniforms: Record<string, THREE.IUniform>, more: THREE.ShaderMaterialParameters = {}) => new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader, uniforms, depthTest: false, depthWrite: false, blending: THREE.NoBlending, ...more });
const target = (w: number, h: number, o: THREE.RenderTargetOptions = {}) => new THREE.WebGLRenderTarget(Math.max(1, w | 0), Math.max(1, h | 0), { depthBuffer: false, type: THREE.HalfFloatType, ...o });

/** The renderer, the light, and what happens to the picture before it reaches the screen. */
export class Stage {
  r: THREE.WebGLRenderer;
  scene = new THREE.Scene();
  cam = new THREE.PerspectiveCamera(46, 1, 0.1, 1500);
  light: Light;
  quality: QualityName;
  /** Drops when the graphics card cannot keep up. */
  auto = 1;
  u = { uCol: { value: null as THREE.Texture | null }, uBloom: { value: null as THREE.Texture | null }, uPx: { value: new THREE.Vector2() }, uExp: { value: 1 }, uFirst: { value: 0 }, uFlash: { value: 0 }, uCold: { value: 0 }, uFade: { value: 0 }, uAspect: { value: 1 }, uT: { value: 0 } };
  private canvas: HTMLCanvasElement; private quad = new Quad();
  private main = target(4, 4); private ldr = target(4, 4); private blur: THREE.WebGLRenderTarget[] = [];
  private down: THREE.ShaderMaterial; private up: THREE.ShaderMaterial; private grade: THREE.ShaderMaterial; private edge: THREE.ShaderMaterial;
  private size = [0, 0, 0, 0];

  constructor(canvas: HTMLCanvasElement, quality: QualityName) {
    this.canvas = canvas; this.quality = quality;
    this.r = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, depth: false, stencil: false, powerPreference: 'high-performance' });
    this.r.outputColorSpace = THREE.LinearSRGBColorSpace; this.r.toneMapping = THREE.NoToneMapping; this.r.setPixelRatio(1);
    this.r.shadowMap.enabled = true; this.r.shadowMap.type = THREE.PCFShadowMap;
    this.light = new Light(this.scene, QUALITY[quality].shadow);
    this.down = pass(`varying vec2 vUv; uniform sampler2D uCol; uniform vec2 uPx; uniform float uFirst,uExp;
      vec3 g(vec2 o){ vec3 c=texture2D(uCol,vUv+o*uPx).rgb; if(uFirst>.5){ c=min(c*uExp,vec3(30.)); float l=max(c.r,max(c.g,c.b)); c*=smoothstep(1.15,3.2,l)*.8; c/=1.+l*.07; } return c; }
      void main(){ vec3 c=g(vec2(0.))*4.; c+=g(vec2(-1.,-1.))+g(vec2(1.,-1.))+g(vec2(-1.,1.))+g(vec2(1.,1.)); c+=(g(vec2(2.,0.))+g(vec2(-2.,0.))+g(vec2(0.,2.))+g(vec2(0.,-2.)))*.5; gl_FragColor=vec4(c/10.,1.); }`, this.u);
    this.up = pass(`varying vec2 vUv; uniform sampler2D uCol; uniform vec2 uPx; void main(){ vec3 c=texture2D(uCol,vUv).rgb*4.; for(int i=0;i<4;i++){ vec2 o=vec2(i<2?1.:-1.,(i&1)==0?1.:-1.); c+=texture2D(uCol,vUv+o*uPx).rgb+2.*texture2D(uCol,vUv+(i<2?vec2(o.y,0.):vec2(0.,o.y))*uPx).rgb; } gl_FragColor=vec4(c/16.*.72,1.); }`, this.u, { blending: THREE.AdditiveBlending, transparent: true });
    this.grade = pass(`varying vec2 vUv; uniform sampler2D uCol,uBloom; uniform float uExp,uFlash,uCold,uFade,uAspect,uT;
      // Straight through the middle, a soft toe and a long shoulder, so that sunlit snow keeps its shape.
      vec3 film(vec3 x){ float pk=max(x.r,max(x.g,x.b)); x=mix(x,vec3(dot(x,vec3(.3,.55,.15))),smoothstep(1.4,9.,pk)*.55);
        const float m=.22,S=.56; vec3 w0=1.-smoothstep(vec3(0.),vec3(m),x),w2=step(vec3(S),x),w1=1.-w0-w2; x=m*pow(max(x,vec3(1e-6))/m,vec3(1.28))*w0+x*w1+(1.-(1.-S)*exp(-(x-S)/(1.-S)))*w2; float l=dot(x,vec3(.2126,.7152,.0722)); return clamp(l+(x-l)*1.12,0.,1.); }
      float h(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
      float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1.,0.)),f.x),mix(h(i+vec2(0.,1.)),h(i+vec2(1.,1.)),f.x),f.y); }
      // Lumps of snow that fly by: so many to one height of the picture, so fast, so far along the wind.
      float lumps(vec2 q,vec2 many,float go){ vec2 p=q*many-vec2(go,0.),i=floor(p),f=fract(p)-.5; float k=h(i+3.); f-=(vec2(h(i+11.),h(i+5.))-.5)*.6; return smoothstep(.20*k+.03,.20*k-.05,length(f*vec2(.55,1.)))*step(.45,k); }
      // A gust of snow. fade 0 to 1: it comes from the left until it covers everything; 1 to 2: it blows on to the right.
      vec3 gust(vec3 s,float fade){ float t=mod(uT,40.); vec2 q=vec2((vUv.x-.5)*uAspect,vUv.y-.5); q=vec2(q.x*.97-q.y*.24,q.x*.24+q.y*.97); float w=uAspect*.5+.14,a=(q.x+w)/(2.*w);
        float n=vn(vec2(q.x*1.7-t*7.,q.y*4.5))*.5+vn(vec2(q.x*5.-t*19.,q.y*15.))*.32+vn(vec2(q.x*13.-t*40.,q.y*46.))*.18;
        float e=fade<1.?fade*2.05-a-n*.75:a+n*.75+.3-(fade-1.)*2.05, all=smoothstep(0.,.28,e), near=smoothstep(-.5,.05,e);
        all=max(all,near*max(lumps(q,vec2(11.,17.),t*34.),lumps(q+.37,vec2(23.,34.),t*58.)*.9)); return mix(s,vec3(.925,.945,.985)*(.955+.06*n),all); }
      void main(){ vec3 c=texture2D(uCol,vUv).rgb*uExp+texture2D(uBloom,vUv).rgb*.55; vec2 e=(vUv-.5)*vec2(min(uAspect/1.6,1.),1.); c*=1.-dot(e,e)*.55;
        float g=dot(c,vec3(.25,.6,.15)); c=mix(c,g*vec3(.60,.80,1.25),uCold*.8); c*=1.+uFlash*1.4; c=film(c);
        float l=dot(c,vec3(.2126,.7152,.0722)); c+=vec3(-.003,0.,.010)*(1.-smoothstep(0.,.35,l)); 
        vec3 s=mix(c*12.92,1.055*pow(max(c,vec3(1e-5)),vec3(1./2.4))-.055,step(.0031308,c)); if(uFade>0.) s=gust(s,uFade); s+=(h(gl_FragCoord.xy+fract(uT)*61.)-.5)/255.; gl_FragColor=vec4(s,dot(s,vec3(.299,.587,.114))); }`, this.u);
    // A little sharpening, and smoothing where the samples of the scene were not enough.
    this.edge = pass(`varying vec2 vUv; uniform sampler2D uCol; uniform vec2 uPx;
      void main(){ vec4 m=texture2D(uCol,vUv),n=texture2D(uCol,vUv+vec2(0.,uPx.y)),s=texture2D(uCol,vUv-vec2(0.,uPx.y)),e=texture2D(uCol,vUv+vec2(uPx.x,0.)),w=texture2D(uCol,vUv-vec2(uPx.x,0.));
        float hi=max(m.a,max(max(n.a,s.a),max(e.a,w.a))),lo=min(m.a,min(min(n.a,s.a),min(e.a,w.a))),r=hi-lo;
        if(r<.09){ gl_FragColor=vec4(clamp(m.rgb+(m.rgb-(n+s+e+w).rgb*.25)*.35,0.,1.),1.); return; }
        vec2 d=vec2((n.a-s.a),(w.a-e.a)); d=d/(abs(d.x)+abs(d.y)+1e-4)*uPx*.75; gl_FragColor=vec4(mix(m.rgb,(texture2D(uCol,vUv+d).rgb+texture2D(uCol,vUv-d).rgb)*.5,.6),1.); }`, this.u);
  }

  /** Has the graphics card prepare everything in the background. */
  prepare() { this.r.compile(this.scene, this.cam); }
  /** Waits until nothing is being prepared any more, or gives up after a while. */
  async ready(most = 12) { const end = performance.now() + most * 1000; while (performance.now() < end && this.r.info.programs?.some((p) => !(p as unknown as { isReady(): boolean }).isReady())) await new Promise((f) => setTimeout(f, 15)); }

  mood(m: MoodName) { this.light.set(m); this.u.uExp.value = this.light.exposure; }

  private resize() {
    const d = Math.min(devicePixelRatio || 1, 2), W = Math.max(320, Math.round(this.canvas.clientWidth * d)), H = Math.max(200, Math.round(this.canvas.clientHeight * d)), q = QUALITY[this.quality];
    const cap = Math.min(1, Math.sqrt((2560 * 1440) / (W * H))), s = q.scale * this.auto * cap, w = Math.round((W * s) / 4) * 4, h = Math.round((H * s) / 4) * 4;
    if (this.size[0] === W && this.size[1] === H && this.size[2] === w && this.size[3] === h) return;
    this.size = [W, H, w, h];
    this.r.setSize(W, H, false);
    this.main.dispose(); this.ldr.dispose(); this.blur.forEach((b) => b.dispose());
    this.main = target(w, h, { depthBuffer: true, samples: q.samples }); this.ldr = target(w, h, { type: THREE.UnsignedByteType }); this.blur = [];
    for (let i = 0, bw = w / 2, bh = h / 2; i < 6 && bh > 12; i++, bw /= 2, bh /= 2) this.blur.push(target(bw, bh));
    this.u.uAspect.value = W / H; this.cam.aspect = W / H; this.cam.updateProjectionMatrix();
  }

  /** Looks after the speed by itself. */
  watch = false; private slow = 0; private seen = 0; private calm = 0;
  set(q: QualityName) { if (q !== this.quality) { this.quality = q; this.light.shadows(QUALITY[q].shadow); } }
  private mind(dt: number) {
    if (!this.watch || dt <= 0 || dt > 0.09) return; this.slow += (dt - this.slow) * 0.02; if (++this.seen < 150) return;
    // Fewer than 50 pictures a second for a while: one step less, then look again.
    if (this.slow > 0.0205 && ++this.calm > 60) { this.seen = 0; this.calm = 0; this.slow = 0.012; if (this.quality === 'high') this.set('medium'); else if (this.quality === 'medium') this.set('low'); else this.auto = Math.max(0.55, this.auto * 0.85); } else if (this.slow <= 0.0205) this.calm = 0;
  }

  render(t: number, dt = 0) {
    this.mind(dt); this.resize();
    const { r, u, quad, blur } = this;
    this.light.u.uTime.value = t; u.uT.value = t; this.light.sky.position.copy(this.cam.position);
    this.light.see(this.cam); r.autoClear = true; r.setRenderTarget(this.main); r.render(this.scene, this.cam);
    let src = this.main; u.uFirst.value = 1;
    for (const b of blur) { u.uCol.value = src.texture; u.uPx.value.set(1 / src.width, 1 / src.height); quad.draw(r, this.down, b); src = b; u.uFirst.value = 0; }
    r.autoClear = false;
    for (let i = blur.length - 1; i > 0; i--) { u.uCol.value = blur[i].texture; u.uPx.value.set(1 / blur[i].width, 1 / blur[i].height); quad.draw(r, this.up, blur[i - 1]); }
    r.autoClear = true;
    u.uCol.value = this.main.texture; u.uBloom.value = blur[0].texture; quad.draw(r, this.grade, this.ldr);
    u.uCol.value = this.ldr.texture; u.uPx.value.set(1 / this.ldr.width, 1 / this.ldr.height); quad.draw(r, this.edge, null);
  }

  get pixels() { return [this.size[2], this.size[3]]; }
}
