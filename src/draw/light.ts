import * as THREE from 'three';
import { NOISE } from './noise.ts';

/** One kind of light: where the sun stands and what colours it and the sky have. */
export interface Mood {
  sun: [number, number, number]; sunCol: THREE.ColorRepresentation; sunPow: number;
  up: THREE.ColorRepresentation; low: THREE.ColorRepresentation; fill: number;
  zenith: THREE.ColorRepresentation; middle: THREE.ColorRepresentation; edge: THREE.ColorRepresentation; glow: THREE.ColorRepresentation;
  haze: THREE.ColorRepresentation; hazeFar: number; exposure: number; stars: number;
  /** How bright the lanterns shine, in candela. 0: they only glow. */
  lamps: number;
}

export const MOODS = {
  // The cup takes one day. The sun goes from the right of the rival's hut round to the left.
  /** First match: cold and clear, the sun just over the hills. */
  morning: { sun: [0.76, 0.4, -0.5], sunCol: '#ffe6bd', sunPow: 6.6, up: '#a6c4ff', low: '#f6ece8', fill: 2.0, zenith: '#3f7ccc', middle: '#9dc4ea', edge: '#f6e3d8', glow: '#ffd2a6', haze: '#d3deec', hazeFar: 330, exposure: 0.93, stars: 0, lamps: 0 },
  /** Second: high sun, short shadows, the deepest blue of the day. */
  noon: { sun: [0.42, 0.62, -0.66], sunCol: '#fff0cf', sunPow: 5.7, up: '#83afff', low: '#f4f6f8', fill: 1.8, zenith: '#1b50ab', middle: '#5f9ce2', edge: '#d3e6f7', glow: '#fff0d2', haze: '#b9d2ee', hazeFar: 460, exposure: 0.86, stars: 0, lamps: 0 },
  /** Third, and the title: late in the afternoon, golden. */
  day: { sun: [-0.78, 0.46, -0.46], sunCol: '#ffe2a0', sunPow: 7.8, up: '#9cc0ff', low: '#fff6ea', fill: 2.1, zenith: '#2a5fb8', middle: '#7fb0e8', edge: '#dfe9f5', glow: '#ffcf96', haze: '#c4d7ee', hazeFar: 420, exposure: 0.92, stars: 0, lamps: 0 },
  /** Fourth: the sun is down behind the hills, the sky still burns, the lanterns are lit. */
  dusk: { sun: [-0.7, 0.34, -0.63], sunCol: '#ffc48a', sunPow: 4.7, up: '#8caeee', low: '#d4ccd2', fill: 1.75, zenith: '#24407f', middle: '#7f84c2', edge: '#ffbd94', glow: '#ff8a4e', haze: '#b0a6cb', hazeFar: 300, exposure: 0.96, stars: 0.12, lamps: 17 },
  /** Behind the house, before anyone is up. */
  dawn: { sun: [-0.72, 0.3, -0.6], sunCol: '#ffc6a0', sunPow: 4.2, up: '#8fa4ee', low: '#d9c6da', fill: 1.7, zenith: '#4a63a8', middle: '#b4a7cf', edge: '#ffd7bd', glow: '#ffb488', haze: '#dcc6d6', hazeFar: 260, exposure: 0.95, stars: 0, lamps: 9 },
  /** The final: lanterns and northern lights. */
  night: { sun: [-0.55, 0.62, -0.56], sunCol: '#b4ccff', sunPow: 2.1, up: '#4163b4', low: '#5a6a9c', fill: 1.35, zenith: '#050b22', middle: '#12224c', edge: '#2d4a78', glow: '#5fd6b0', haze: '#1c2d55', hazeFar: 300, exposure: 1.15, stars: 1, lamps: 34 },
} satisfies Record<string, Mood>;
export type MoodName = keyof typeof MOODS;

const SKY = /* glsl */ `
uniform vec3 uSun,uZenith,uMiddle,uEdge,uGlow; uniform float uStars,uTime; varying vec3 vD;
${NOISE}
vec3 curtains(vec3 d){
  // Read along a circle, so that the sky closes behind you without a seam.
  vec2 ring=normalize(d.xz+1e-5); float el=asin(clamp(d.y,-1.,1.)); vec3 s=vec3(0.);
  for(int i=0;i<3;i++){ float k=float(i); vec2 u=ring*(1.3+k*.4)+k*4.1;
    float sway=vn(u+vec2(uTime*.02,uTime*.012)), fold=vn(u*3.6+vec2(-uTime*.035,uTime*.03));
    float hem=.22+k*.13+sway*.22+fold*.06, h=el-hem, on=smoothstep(.3,.75,vn(u*.9+vec2(9.,uTime*.02)));
    float ray=.55+.45*vn(u*26.+vec2(fold*7.,uTime*.24)), len=.09+.11*on;
    s+=mix(vec3(.12,.95,.52),vec3(.42,.22,.95),clamp(h/len*.55,0.,1.))*(h<0.?exp(-h*h*3600.):exp(-h/len))*ray*on*(1.-k*.18); }
  return s; }
void main(){
  vec3 d=normalize(vD); float h=max(d.y,0.), s=max(dot(d,uSun),0.);
  vec3 c=mix(uEdge,uMiddle,1.-exp(-h*6.)); c=mix(c,uZenith,1.-exp(-h*1.9));
  float az=max(dot(normalize(d.xz+1e-5),normalize(uSun.xz)),0.);
  c=mix(c,uGlow,exp(-h*5.)*(.05+.6*az*az*az)*(1.-uStars*.8)); c+=uGlow*(pow(s,8.)*.25+pow(s,60.)*.5+pow(s,900.)*7.)*(1.-uStars*.85);
  if(d.y>.02){ vec2 p=d.xz/(d.y+.2)*1.25+uTime*.0012; float w=fbm(p*vec2(.8,2.2)+fbm(p)*1.4); c=mix(c,mix(vec3(1.),uGlow*1.3,pow(s,3.)),smoothstep(.45,.85,w)*.5*smoothstep(.02,.3,d.y)*(1.-uStars*.9)); }
  if(uStars>.01&&d.y>0.){ vec3 q=d*150.; float r=h31(floor(q)); c+=vec3(.75,.86,1.)*step(.988,r)*smoothstep(.45,0.,length(fract(q)-.5))*(.55+.45*sin(uTime*2.6+r*900.))*smoothstep(0.,.25,d.y)*uStars*1.3; c+=curtains(d)*uStars*.75*smoothstep(.02,.16,d.y); }
  gl_FragColor=vec4(c,1.);
}`;

/** What clear ice shows of the world around it: sky above, snow below, the sun. Follows the light of the place. */
export const AIR = { uAirUp: { value: new THREE.Color() }, uAirMid: { value: new THREE.Color() }, uAirLow: { value: new THREE.Color() }, uAirSun: { value: new THREE.Color() } };

/**
 * Up to six lanterns that every material knows: where they hang as the camera sees them and how bright, and at last how many there are and their colour.
 * They are plain numbers instead of lights of the scene, because a light more or less would need a second set of all the programs.
 * One typed array for all: three copies vectors and lists for every material, but not this.
 */
const LAMPS = new Float32Array(28), REACH = 11.5, LAMP = new THREE.Color('#ffb26a');
(THREE.ShaderLib.physical.uniforms as Record<string, THREE.IUniform>).uLamp = { value: LAMPS };
THREE.ShaderChunk.lights_pars_begin += '\nuniform vec4 uLamp[7];';
/** The one line in which a lantern shines on something. */
export const LAMPLIGHT = 'RE_Direct(directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight);';
THREE.ShaderChunk.lights_fragment_begin = THREE.ShaderChunk.lights_fragment_begin.replace('IncidentLight directLight;', `IncidentLight directLight;
#ifdef STANDARD
  for (int i = 0; i < int(uLamp[6].x); i++) {
    vec3 lampWay = uLamp[i].xyz - geometryPosition; float lampFar = length(lampWay), lampEnd = clamp(1. - pow4(lampFar / ${REACH}), 0., 1.);
    if (lampEnd > 0.) { directLight.direction = lampWay / lampFar; directLight.color = uLamp[6].yzw * uLamp[i].w * lampEnd * lampEnd / max(lampFar * lampFar, .01); directLight.visible = true; ${LAMPLIGHT} }
  }
#endif`);

/** Sun, sky and the soft light that comes from it. */
export class Light {
  sun = new THREE.DirectionalLight(0xffffff, 1);
  sky: THREE.Mesh;
  fill = new THREE.HemisphereLight(0xffffff, 0xffffff, 1);
  dir = new THREE.Vector3();
  exposure = 1;
  u = { uSun: { value: this.dir }, uZenith: { value: new THREE.Color() }, uMiddle: { value: new THREE.Color() }, uEdge: { value: new THREE.Color() }, uGlow: { value: new THREE.Color() }, uStars: { value: 0 }, uTime: { value: 0 } };
  private scene: THREE.Scene; private bulbs: THREE.Vector3[] = []; private lamps = 0;

  /** Where lanterns hang that light up what is around them. */
  hang(at: THREE.Vector3[]) { this.bulbs = at.slice(0, 6); }
  /** Tells every material where the lanterns are, seen from here. */
  see(cam: THREE.Camera) { cam.updateMatrixWorld(); const n = this.lamps ? this.bulbs.length : 0; for (let i = 0; i < n; i++) { const p = this.v.copy(this.bulbs[i]).applyMatrix4(cam.matrixWorldInverse); LAMPS.set([p.x, p.y, p.z, this.lamps], i * 4); } LAMPS.set([n, LAMP.r, LAMP.g, LAMP.b], 24); }
  private v = new THREE.Vector3();

  constructor(scene: THREE.Scene, shadow: number) {
    this.scene = scene;
    this.sky = new THREE.Mesh(new THREE.SphereGeometry(900, 48, 24), new THREE.ShaderMaterial({ uniforms: this.u, side: THREE.BackSide, depthWrite: false, vertexShader: 'varying vec3 vD; void main(){ vD=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: SKY }));
    this.sky.renderOrder = -10; this.sky.frustumCulled = false;
    const s = this.sun; s.castShadow = true; s.shadow.mapSize.set(shadow, shadow); s.shadow.bias = -0.0004; s.shadow.normalBias = 0.018; s.shadow.radius = 3;
    const c = s.shadow.camera; c.left = -13; c.right = 13; c.top = 11; c.bottom = -11; c.near = 10; c.far = 90;
    scene.add(this.sky, s, s.target, this.fill);
  }

  shadows(size: number) { const s = this.sun.shadow; s.mapSize.set(size, size); s.map?.dispose(); s.map = null; }

  set(name: MoodName) {
    const m: Mood = MOODS[name];
    this.dir.set(...m.sun).normalize();
    this.sun.position.copy(this.dir).multiplyScalar(45); this.sun.color.set(m.sunCol); this.sun.intensity = m.sunPow;
    this.fill.color.set(m.up); this.fill.groundColor.set(m.low); this.fill.intensity = m.fill;
    this.u.uZenith.value.set(m.zenith); this.u.uMiddle.value.set(m.middle); this.u.uEdge.value.set(m.edge); this.u.uGlow.value.set(m.glow); this.u.uStars.value = m.stars;
    AIR.uAirUp.value.set(m.zenith); AIR.uAirMid.value.set(m.edge); AIR.uAirSun.value.set(m.sunCol).multiplyScalar(m.sunPow);
    AIR.uAirLow.value.set(m.sunCol).multiplyScalar((m.sunPow * Math.max(0.1, this.dir.y)) / Math.PI).add(new THREE.Color(m.up).multiplyScalar(m.fill / Math.PI));
    this.lamps = m.lamps;
    this.scene.fog = new THREE.Fog(m.haze, 45, m.hazeFar); this.exposure = m.exposure;
  }
}
