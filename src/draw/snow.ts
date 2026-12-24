import * as THREE from 'three';
import { COURT } from '../sim/tune.ts';
import { LAMPLIGHT } from './light.ts';
import { Marks } from './marks.ts';
import { NOISE } from './noise.ts';

/** Gives a standard material the look of snow: fine relief, glitter, light that goes in and comes out blue. */
export function snowy(m: THREE.MeshStandardMaterial, u: Record<string, THREE.IUniform>, body = '', head = '') {
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW; varying vec3 vWN;').replace('#include <project_vertex>', '#include <project_vertex>\nvW=(modelMatrix*vec4(transformed,1.)).xyz; vWN=normalize(mat3(modelMatrix)*objectNormal);');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vW; varying vec3 vWN; uniform vec3 uSunDir; float sunlit=1.,lamplit=1.;\n${NOISE}\nfloat relief(vec2 p){ return vn(p*1.7)*.62+vn(p*5.3)*.24+vn(p*17.)*.09+vn(p*61.)*.05; }\n${head}`)
      .replace('#include <normal_fragment_maps>', `
        vec3 wn=normalize(vWN); float shade=1.; vec3 tint=vec3(1.); float gloss=0.;
        ${body}
        normal=normalize((viewMatrix*vec4(wn,0.)).xyz);
        diffuseColor.rgb*=tint; roughnessFactor=mix(roughnessFactor,.42,gloss);`)
      .replace('#include <opaque_fragment>', `
        { // Snow shines blue where the sun only grazes it, and glitters towards the light.
          vec3 V=normalize(cameraPosition-vW), H=normalize(uSunDir+V); float d=length(cameraPosition-vW);
          vec2 g=vW.xz*130.+vW.y*90.; vec2 gi=floor(g); float r=h21(gi); vec3 gn=normalize(wn+(vec3(h21(gi+1.7),h21(gi+5.3),h21(gi+9.1))-.5)*1.5);
          float spark=step(.93,r)*pow(max(dot(gn,H),0.),90.)*smoothstep(16.,3.,d)*smoothstep(.5,.1,length(fract(g)-.5));
          outgoingLight+=directLight.color*spark*2.2*shade; outgoingLight*=mix(vec3(.62,.74,1.),vec3(1.),shade); }
        #include <opaque_fragment>`)
      .replace('#include <lights_fragment_begin>', '#include <lights_fragment_begin>\n');
    // The sun's own colour is needed for the glitter; the light loop leaves it behind under this name.
    s.fragmentShader = s.fragmentShader.replace('void main() {', 'IncidentLight directLight;\nvoid main() {').replace('#include <lights_fragment_begin>', THREE.ShaderChunk.lights_fragment_begin.replace('IncidentLight directLight;', '').replace('getDirectionalLightInfo( directionalLight, directLight );', 'getDirectionalLightInfo( directionalLight, directLight ); directLight.color*=sunlit;').replace('directLight.visible = true;', 'directLight.visible = true; directLight.color*=lamplit;')
      // Lamp light goes into a wall of snow and comes out round the next bump, so it never breaks off where it only grazes the wall.
      .replace(LAMPLIGHT, `\n#ifdef SOFT\n float nl=dot(geometryNormal,directLight.direction); reflectedLight.directDiffuse+=directLight.color*pow(clamp((nl+SOFT)/(1.+SOFT),0.,1.),1.5)*BRDF_Lambert(material.diffuseContribution);\n#else\n ${LAMPLIGHT}\n#endif\n`));
  };
  m.customProgramCacheKey = () => 'snow' + body.length + head.length;
  return m;
}

/** The court itself, with everything that was pressed into it. */
export class Snow {
  mesh: THREE.Mesh;
  u: Record<string, THREE.IUniform>;
  constructor(marks: Marks, sun: THREE.Vector3) {
    this.u = { uSunDir: { value: sun }, uDig: { value: marks.dig.texture }, uDye: { value: marks.dye.texture }, uSize: { value: new THREE.Vector2(Marks.W, Marks.L) }, uPx: { value: new THREE.Vector2(1 / marks.dig.width, 1 / marks.dig.height) }, uLine: { value: new THREE.Color('#2f5fd0') } };
    const m = new THREE.MeshStandardMaterial({ color: '#f0f3fa', roughness: 0.93, metalness: 0 });
    snowy(m, this.u, /* glsl */ `
        vec2 uv=vec2(vW.x/uSize.x+.5,.5-vW.z/uSize.y); bool on=all(greaterThan(uv,vec2(0.)))&&all(lessThan(uv,vec2(1.)));
        float e=.035; float h0=relief(vW.xz); vec2 gr=vec2(relief(vW.xz+vec2(e,0.))-h0,relief(vW.xz+vec2(0.,e))-h0)/e*.022;
        if(on){ vec4 k=texture2D(uDig,uv); float l=high(uv-vec2(uPx.x,0.)),r=high(uv+vec2(uPx.x,0.)),b=high(uv-vec2(0.,uPx.y)),t=high(uv+vec2(0.,uPx.y)); vec2 m=uPx*uSize*2.;
          gr=mix(gr,gr*.35,k.b); gr+=vec2((r-l)/m.x,-(t-b)/m.y)*.95;
          // The low sun throws the rims' shadows into the grooves.
          float here=high(uv), sh=0.; vec2 step2=vec2(uSunDir.x,-uSunDir.z)/uSize*.022; float rise=uSunDir.y/length(uSunDir.xz)*.022; for(int i=1;i<=7;i++){ float f=float(i)*(1.+float(i)*.14); sh=max(sh,(high(uv+step2*f)-here-rise*f)*38.); } shade=1.-clamp(sh,0.,.85);
          vec4 d=texture2D(uDye,uv); tint=tint*(1.-d.a)+d.rgb*(.88+.3*h0); gloss=k.b*.5; tint*=1.-.22*smoothstep(0.,.09,k.r); }
        // The line: dye that was poured along a cord.
        float ln=abs(vW.z)+(vn(vec2(vW.x*7.,3.))-.5)*.035; float lk=smoothstep(.062,.036,ln)*(.62+.38*vn(vW.xz*31.))*step(abs(vW.x),${COURT.wide.toFixed(2)}); tint=mix(tint,uLine,lk*.85);
        wn=normalize(vec3(-gr.x,1.,-gr.y));`, 'uniform sampler2D uDig,uDye; uniform vec2 uSize,uPx; uniform vec3 uLine; float high(vec2 uv){ vec4 k=texture2D(uDig,uv); return k.g*(1.-smoothstep(.004,.022,k.r))-k.r; }');
    this.mesh = new THREE.Mesh(new THREE.PlaneGeometry(Marks.W, Marks.L).rotateX(-Math.PI / 2), m);
    this.mesh.receiveShadow = true;
  }
}
