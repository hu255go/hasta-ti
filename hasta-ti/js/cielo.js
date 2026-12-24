// Cielo, sol y evolución del atardecer al anochecer. t: 0 = sol bajo dorado, 1 = hora azul.
import * as THREE from 'three';
import { U } from './mundo.js';
const mix = (a, b, t) => a + (b - a) * t, sm = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
const pal = [ // t, cenit, medio, horizonte, sol, intensidad sol, ambiente, suelo, intensidad amb, exposición
  [0, '#2a62ab', '#79a9d6', '#c6d8e2', '#fff0d8', 4.6, '#dcdad4', '#c4b698', 1.0, .9],
  [.3, '#2f66aa', '#8fb0ce', '#e6d6bd', '#ffe2b8', 4.1, '#d3cfca', '#b8a184', 1.0, .98],
  [.48, '#3f6ca5', '#b9aba6', '#ffbe80', '#ffc088', 3.1, '#bfc0d0', '#a88b6a', 1.0, 1.1],
  [.62, '#33548b', '#a38c9f', '#ff8a4c', '#ffa06c', 1.6, '#a0a2c6', '#7a5f52', .85, 1.18],
  [.82, '#22396b', '#666794', '#dd8a62', '#ff9a72', .3, '#8d95b0', '#645c5a', 1.0, 1.42],
  [1, '#142550', '#3c4577', '#8a6c84', '#80628a', .0, '#5f6d98', '#363744', .7, 1.42]];
const cols = pal.map(p => p.map((v, i) => typeof v === 'string' ? new THREE.Color(v) : v));
export class Cielo {
  constructor(escena, rend, cal) {
    this.e = escena; this.r = rend; this.cal = cal; this.az = 247 * Math.PI / 180; // oeste-suroeste, como en Sevilla en invierno
    this.u = { zen: { value: new THREE.Color() }, med: { value: new THREE.Color() }, hor: { value: new THREE.Color() }, sol: { value: new THREE.Color() }, dir: { value: new THREE.Vector3() }, uT: U.uT, noc: U.uNoche, env: { value: 0 }, niv: { value: 1 } };
    const mat = this.mat = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, depthTest: true, fog: false, uniforms: this.u,
      vertexShader: 'varying vec3 vD;void main(){vD=position;vec4 p=projectionMatrix*mat4(mat3(modelViewMatrix))*vec4(position,1.);gl_Position=p.xyww;}',
      fragmentShader: `varying vec3 vD;uniform vec3 zen,med,hor,sol,dir;uniform float uT,noc,env,niv;
float h(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
float fb(vec2 p){float a=.5,s=0.;for(int i=0;i<${cal.nubes};i++){s+=a*n(p);p=mat2(1.6,1.2,-1.2,1.6)*p;a*=.5;}return s;}
void main(){vec3 d=normalize(vD);float y=max(d.y,0.);vec3 c=mix(hor,med,smoothstep(0.,.2,y));c=mix(c,zen,smoothstep(.1,.72,y));
 float s=max(0.,dot(d,dir));float az=max(0.,dot(normalize(vec3(d.x,0.,d.z)+1e-4),normalize(vec3(dir.x,0.,dir.z))));
 c=mix(c,hor*1.12,pow(az,3.)*exp(-y*6.)*.65); c+=sol*(pow(s,9.)*.24+pow(s,90.)*.55)*(1.-noc*.6);
 float disc=smoothstep(.99935,.99975,s)*step(-.02,dir.y); c+=sol*disc*mix(26.,2.,env);
 if(d.y>.012){vec2 q=d.xz/(d.y+.16);vec2 w=vec2(uT*.004,uT*.0015);
  float a=fb(q*.75+w+3.1);float b=fb(q*2.4+w*2.+a*1.5);float k=smoothstep(.5,.86,a*.72+b*.36);
  float a2=fb((q+dir.xz*.13)*.75+w+3.1);float lz=clamp((a-a2)*3.2+.45,0.,1.);
  vec3 so=mix(zen*.62+med*.22,hor*.55,.4);vec3 cl=mix(so,sol*1.12+hor*.25,lz*(1.-noc*.72));cl+=sol*pow(s,6.)*.5*(1.-k)*(1.-noc);
  float ci=smoothstep(.45,.95,fb(vec2(q.x*.5+q.y*.35,q.y*2.6)+7.))*.32; c=mix(c,hor*.9+sol*.18,ci*smoothstep(.02,.25,d.y)*(1.-noc*.6));
  c=mix(c,cl,k*smoothstep(.012,.13,d.y)*.88);
  if(noc>.55){vec2 g=floor(d.xz/(d.y+.3)*170.);float st=step(.9972,h(g))*(noc-.55)*1.6*(1.-k)*smoothstep(.1,.5,d.y);c+=st;}}
 if(d.y<0.) c=mix(c,hor*.55,smoothstep(0.,-.25,d.y)*.8);
 gl_FragColor=vec4(c*niv,1.);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
}` });
    this.dom = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 24), mat); this.dom.frustumCulled = false; this.dom.renderOrder = -10; escena.add(this.dom);
    this.sol = new THREE.DirectionalLight('#fff', 3); this.sol.castShadow = cal.sombra > 0; if (cal.sombra) { this.sol.shadow.mapSize.set(cal.sombra, cal.sombra); const c = this.sol.shadow.camera, q = this.q = cal.radioS; c.left = -q; c.right = q; c.top = q; c.bottom = -q; c.near = 1; c.far = 520; this.sol.shadow.bias = -.0004; this.sol.shadow.normalBias = .06; this.sol.shadow.radius = 2.2; }
    this.hemi = new THREE.HemisphereLight('#fff', '#888', 1); escena.add(this.sol, this.sol.target, this.hemi); escena.fog = new THREE.Fog('#fff', 60, cal.dist * 1.25);
    this.pm = new THREE.PMREMGenerator(rend); this.envS = new THREE.Scene(); const m2 = mat.clone(); m2.uniforms = { ...this.u, env: { value: 1 } }; m2.vertexShader = 'varying vec3 vD;void main(){vD=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}'; m2.toneMapped = false; this.envS.add(new THREE.Mesh(new THREE.SphereGeometry(50, 32, 16), m2)); this.tEnv = -9; this.t = -1;
  }
  pon(t) { // aplica el instante del atardecer
    t = Math.max(0, Math.min(1, t)); if (Math.abs(t - this.t) < .0015) return; this.t = t; let i = 0; while (i < pal.length - 2 && t > pal[i + 1][0]) i++; const a = cols[i], b = cols[i + 1], k = (t - a[0]) / (b[0] - a[0]);
    this.u.zen.value.lerpColors(a[1], b[1], k); this.u.med.value.lerpColors(a[2], b[2], k); this.u.hor.value.lerpColors(a[3], b[3], k); this.u.sol.value.lerpColors(a[4], b[4], k);
    const el = mix(27, -3.4, Math.pow(t, .8)) * Math.PI / 180; const az = this.az; this.u.dir.value.set(Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el)); U.uSol.value.copy(this.u.dir.value);
    this.sol.color.copy(this.u.sol.value); this.sol.intensity = mix(a[5], b[5], k); this.hemi.color.lerpColors(a[6], b[6], k); this.hemi.groundColor.lerpColors(a[7], b[7], k); this.hemi.intensity = mix(a[8], b[8], k) * mix(2.5, 1.35, Math.min(1, t * 1.3)); this.expo = mix(a[9], b[9], k); this.r.toneMappingExposure = this.expo;
    const f = this.e.fog.color; f.copy(this.u.hor.value).lerp(this.u.med.value, .5).multiplyScalar(.93); this.noche = sm(.42, .95, t);
    if (Math.abs(t - this.tEnv) > this.cal.envPaso) { this.tEnv = t; const rt = this.pm.fromScene(this.envS, 0, .1, 100); this.e.environment = rt.texture; this.rt?.dispose(); this.rt = rt; } this.e.environmentIntensity = mix(.5, .8, t);
  }
  sigue(x, z, fx = 0, fz = 0) { // el mapa de sombras acompaña al coche
    if (!this.cal.sombra) return; const q = this.q, tx = x + fx * q * .55, tz = z + fz * q * .55, d = this.u.dir.value, y = Math.max(.14, d.y), l = Math.hypot(d.x, d.z), h = Math.sqrt(1 - y * y); const px = q * 2 / this.cal.sombra * 4; const ax = Math.round(tx / px) * px, az = Math.round(tz / px) * px; this.sol.target.position.set(ax, 0, az); this.sol.position.set(ax + d.x / l * h * 260, y * 260, az + d.z / l * h * 260); this.sol.target.updateMatrixWorld();
  }
}
