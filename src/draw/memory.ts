import * as THREE from 'three';

/** Copies of everything the snow remembers, under a name: to go back to an earlier moment, and forward again. */
export class Memory {
  private maps: THREE.WebGLRenderTarget[]; private kept = new Map<string, THREE.WebGLRenderTarget[]>();
  private scene = new THREE.Scene(); private cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); private m: THREE.ShaderMaterial;

  constructor(maps: THREE.WebGLRenderTarget[]) {
    this.maps = maps;
    this.m = new THREE.ShaderMaterial({ uniforms: { uFrom: { value: null } }, depthTest: false, depthWrite: false, blending: THREE.NoBlending, vertexShader: 'varying vec2 vU; void main(){ vU=uv; gl_Position=vec4(position.xy*2.,0.,1.); }', fragmentShader: 'uniform sampler2D uFrom; varying vec2 vU; void main(){ gl_FragColor=textureLod(uFrom,vU,0.); }' });
    const q = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), this.m); q.frustumCulled = false; this.scene.add(q);
  }

  private copy(r: THREE.WebGLRenderer, from: THREE.WebGLRenderTarget, to: THREE.WebGLRenderTarget) {
    const was = r.getRenderTarget(); this.m.uniforms.uFrom.value = from.texture; r.setRenderTarget(to); r.render(this.scene, this.cam); r.setRenderTarget(was);
  }

  keep(r: THREE.WebGLRenderer, name: string) {
    let k = this.kept.get(name); if (!k) this.kept.set(name, (k = this.maps.map((m) => new THREE.WebGLRenderTarget(m.width, m.height, { type: m.texture.type, depthBuffer: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }))));
    this.maps.forEach((m, i) => this.copy(r, m, k[i]));
  }

  /** Back to how it was then. false: nothing was kept under that name. */
  give(r: THREE.WebGLRenderer, name: string): boolean {
    const k = this.kept.get(name); if (!k) return false; this.maps.forEach((m, i) => this.copy(r, k[i], m)); return true;
  }
}
