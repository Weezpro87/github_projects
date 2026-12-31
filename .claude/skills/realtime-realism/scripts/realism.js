// realism.js: eleven real-time graphics techniques for three.js (WebGLRenderer, tested on 0.186.1).
// Everything takes time as an argument and uses seeded noise, so the same code works live in a game and frame by frame in a film.
import * as THREE from 'three';
import { CSM } from 'three/addons/csm/CSM.js';
import { CSMShader } from 'three/addons/csm/CSMShader.js';
import { Reflector } from 'three/addons/objects/Reflector.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

export const rng = (seed) => () => { seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };

// Several features edit the same built-in material. patch() stacks edits instead of letting the last one win.
export function patch(material, name, fn) {
  const list = (material.userData.patches ??= []);
  if (!list.some((p) => p.name === name)) list.push({ name, fn });
  material.onBeforeCompile = (shader, r) => { for (const p of list) p.fn(shader, r); material.userData.shader = shader; };
  material.customProgramCacheKey = () => list.map((p) => p.name).join('|');
  material.needsUpdate = true;
  return material;
}
const NOISE = /* glsl */`
float h11(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
vec3 h33(vec3 p){p=fract(p*vec3(.1031,.1030,.0973));p+=dot(p,p.yxz+33.33);return fract((p.xxy+p.yxx)*p.zyx);}
float vnoise(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 #define H(o) h33(i+o).x
 return mix(mix(mix(H(vec3(0,0,0)),H(vec3(1,0,0)),f.x),mix(H(vec3(0,1,0)),H(vec3(1,1,0)),f.x),f.y),mix(mix(H(vec3(0,0,1)),H(vec3(1,0,1)),f.x),mix(H(vec3(0,1,1)),H(vec3(1,1,1)),f.x),f.y),f.z);}
float fbm(vec3 p){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*vnoise(p);p=p*2.03+17.1;a*=.5;}return s;}`;

// 1. PROCEDURAL MODELING -----------------------------------------------------------------------------------------------
// loft: skins a smooth body through cross-sections. stations: [{x, w (half width), y0, y1, n (squareness, 2 = oval)}]
export function loft(stations, { seg = 48, sub = 8 } = {}) {
  const get = (k) => new THREE.CatmullRomCurve3(stations.map((s) => new THREE.Vector3(s.x, s[k] ?? 0, 0)), false, 'centripetal');
  const W = get('w'), A = get('y0'), Bc = get('y1'), rows = (stations.length - 1) * sub, pos = [], idx = [];
  for (let i = 0; i <= rows; i++) {
    const t = i / rows, w = W.getPoint(t), lo = A.getPoint(t).y, hi = Bc.getPoint(t).y, f = t * (stations.length - 1), k = Math.min(stations.length - 2, Math.floor(f));
    const n = THREE.MathUtils.lerp(stations[k].n ?? 3, stations[k + 1].n ?? 3, f - k);
    for (let j = 0; j < seg; j++) { const a = (j / seg) * Math.PI * 2, c = Math.cos(a), s = Math.sin(a), e = 2 / n;
      pos.push(w.x, (lo + hi) / 2 + ((hi - lo) / 2) * Math.sign(s) * Math.abs(s) ** e, w.y * Math.sign(c) * Math.abs(c) ** e); }
  }
  for (let i = 0; i < rows; i++) for (let j = 0; j < seg; j++) { const a = i * seg + j, b = i * seg + ((j + 1) % seg), c = a + seg, d = b + seg; idx.push(a, c, b, b, c, d); }
  for (const r of [0, rows]) { const c = pos.length / 3, o = r * seg; let y = 0; for (let j = 0; j < seg; j++) y += pos[(o + j) * 3 + 1] / seg; pos.push(pos[o * 3], y, 0);
    for (let j = 0; j < seg; j++) { const a = o + j, b = o + ((j + 1) % seg); r ? idx.push(b, a, c) : idx.push(a, b, c); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals(); return g;
}
export function leafTexture(seed = 3, size = 256) { // a sprig of leaves with alpha
  const c = document.createElement('canvas'); c.width = c.height = size; const g = c.getContext('2d'), r = rng(seed); g.translate(size / 2, size / 2);
  for (let i = 0; i < 26; i++) { const a = r() * 6.28, d = Math.sqrt(r()) * size * 0.36, s = size * (0.07 + r() * 0.06), l = 0.72 + r() * 0.28; g.save(); g.translate(Math.cos(a) * d, Math.sin(a) * d); g.rotate(a + (r() - 0.5) * 1.6);
    g.fillStyle = `rgb(${92 * l},${132 * l},${48 * l})`; g.beginPath(); g.moveTo(-s, 0); g.quadraticCurveTo(0, -s * 0.75, s, 0); g.quadraticCurveTo(0, s * 0.75, -s, 0); g.fill(); g.strokeStyle = `rgba(168,196,110,.45)`; g.lineWidth = size / 220; g.beginPath(); g.moveTo(-s, 0); g.lineTo(s, 0); g.stroke(); g.restore(); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}
export function tree(seed, leafMat, barkMat) { // branching trunk, then leaf cards on every tip, normals pointing out from the crown
  const r = rng(seed), wood = [], tips = [], up = new THREE.Vector3(0, 1, 0);
  const grow = (p, d, len, rad, depth) => { const q = p.clone().addScaledVector(d, len), g = new THREE.CylinderGeometry(rad * 0.62, rad, len, 7, 1);
    g.translate(0, len / 2, 0).applyQuaternion(new THREE.Quaternion().setFromUnitVectors(up, d)).translate(p.x, p.y, p.z); wood.push(g);
    if (depth === 0) { tips.push(q); return; } if (depth < 3) tips.push(q);
    const n = depth > 2 ? 3 : 4; for (let i = 0; i < n; i++) { const a = (i / n) * 6.28 + r() * 1.2, k = 0.55 + r() * 0.35; grow(q, new THREE.Vector3(Math.cos(a) * k, 0.62 + r() * 0.3, Math.sin(a) * k).add(d.clone().multiplyScalar(0.45)).normalize(), len * (0.66 + r() * 0.14), rad * 0.6, depth - 1); } };
  grow(new THREE.Vector3(), up.clone(), 1.7, 0.17, 3);
  const box = new THREE.Box3().setFromPoints(tips), mid = box.getCenter(new THREE.Vector3()), per = 13, quad = new THREE.PlaneGeometry(1, 1), leaves = new THREE.InstancedMesh(quad, leafMat, tips.length * per), o = new THREE.Object3D(), out = new Float32Array(tips.length * per * 3);
  tips.forEach((p, i) => { for (let j = 0; j < per; j++) { const k = i * per + j; o.position.set(p.x + (r() - 0.5) * 1.1, p.y + (r() - 0.5) * 0.9, p.z + (r() - 0.5) * 1.1); o.rotation.set(r() * 6.28, r() * 6.28, r() * 6.28); o.scale.setScalar(0.5 + r() * 0.42); o.updateMatrix(); leaves.setMatrixAt(k, o.matrix); o.position.clone().sub(mid).normalize().toArray(out, k * 3); } });
  leaves.geometry = quad.clone(); leaves.geometry.setAttribute('crown', new THREE.InstancedBufferAttribute(out, 3)); leaves.castShadow = leaves.receiveShadow = true;
  const trunk = new THREE.Mesh(mergeGeometries(wood), barkMat); trunk.castShadow = trunk.receiveShadow = true; const g = new THREE.Group(); g.add(trunk, leaves); return g;
}

// 2. CLEARCOAT FLAKE PAINT ---------------------------------------------------------------------------------------------
// Two layers: a smooth lacquer on top, and under it a metallic base whose tiny flakes each tilt a different way.
export function flakePaint({ color = '#d00009', flakeScale = 220, flakeTilt = 0.32, sparkle = 1, envMap = null, envMapIntensity = 1 } = {}) {
  const m = new THREE.MeshPhysicalMaterial({ color, metalness: 0.55, roughness: 0.38, clearcoat: 1, clearcoatRoughness: 0.03, envMap, envMapIntensity });
  return patch(m, `flake${flakeScale}`, (s) => {
    s.uniforms.uFlake = { value: new THREE.Vector3(flakeScale, flakeTilt, sparkle) }; m.userData.flake = s.uniforms.uFlake;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vObj;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvObj=position;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vObj;uniform vec3 uFlake;${NOISE}`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        float fw=length(fwidth(vObj))*uFlake.x, keep=1.-smoothstep(.35,1.3,fw);          // fade flakes before they alias
        vec3 fr=h33(floor(vObj*uFlake.x)+7.);vec3 fn=normalize(normal+(fr*2.-1.)*uFlake.y*keep);normal=fn;`)
      .replace('#include <opaque_fragment>', `
        #if NUM_DIR_LIGHTS > 0
        {vec3 hv=normalize(directionalLights[0].direction+normalize(vViewPosition));float g=pow(saturate(dot(fn,hv)),260.)*step(.55,fr.x)*keep;outgoingLight+=diffuseColor.rgb*directionalLights[0].color*g*2.2*uFlake.z;}
        #endif
        #include <opaque_fragment>`);
  });
}

// Cuts round holes through a body from side to side (wheel arches, vents) without touching the mesh. holes: [[x, y, radius], ...], in object space.
export function cutHoles(material, holes, inner = 0) {
  return patch(material, 'holes' + holes.flat().join(), (s) => {
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vCut;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvCut=position;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vCut;').replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>\n${holes.map(([x, y, r]) => `if(abs(vCut.z)>${inner.toFixed(3)}&&length(vCut.xy-vec2(${x.toFixed(3)},${y.toFixed(3)}))<${r.toFixed(3)})discard;`).join('\n')}`);
  });
}

// 3. DYNAMIC REFLECTIONS -----------------------------------------------------------------------------------------------
// A cube camera at the object's centre, hidden from itself. In a game, call update every 2 to 4 frames; in a film, every frame.
export class LiveReflections {
  constructor(size = 256, near = 0.3, far = 400) { this.target = new THREE.WebGLCubeRenderTarget(size, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }); this.camera = new THREE.CubeCamera(near, far, this.target); }
  get texture() { return this.target.texture; }
  update(renderer, scene, object, lift = 0.7) { const v = object.visible; object.visible = false; object.getWorldPosition(this.camera.position); this.camera.position.y += lift; this.camera.update(renderer, scene); object.visible = v; }
}

// 4. PARALLAX OCCLUSION MAPPING ----------------------------------------------------------------------------------------
// Marches the view ray through a height map, so cracks have walls, hide what is behind them and shade themselves.
export function parallax(material, heightMap, { depth = 0.06, steps = 40, fade = 45 } = {}) {
  return patch(material, `pom${steps}`, (s) => {
    s.uniforms.uH = { value: heightMap }; s.uniforms.uDepth = { value: depth }; material.userData.depth = s.uniforms.uDepth;
    const swap = (chunk) => THREE.ShaderChunk[chunk].replace(/v(Map|RoughnessMap|NormalMap|AoMap)Uv/g, 'pUv');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nuniform sampler2D uH;uniform float uDepth;`)
      .replace('#include <map_fragment>', `
        vec3 pP=-vViewPosition,pN=normalize(vNormal)*(gl_FrontFacing?1.:-1.),dx=dFdx(pP),dy=dFdy(pP);vec2 ux=dFdx(vMapUv),uy=dFdy(vMapUv);
        vec3 cy=cross(dy,pN),cx=cross(pN,dx);float det=dot(dx,cy);vec3 gU=(cy*ux.x+cx*uy.x)/det,gV=(cy*ux.y+cx*uy.y)/det;  // how uv changes per unit moved
        vec3 rd=normalize(pP);float dep=uDepth*(1.-smoothstep(${(fade * 0.4).toFixed(1)},${fade.toFixed(1)},length(pP)));
        vec3 full=rd*dep/max(-dot(rd,pN),.10);vec2 du=vec2(dot(full,gU),dot(full,gV))/float(${steps});vec2 pUv=vMapUv;float ly=0.,hh=1.-textureGrad(uH,pUv,ux,uy).r,ph=hh,pl=0.;
        if(dep>.0001)for(int i=0;i<${steps};i++){if(ly>=hh)break;ph=hh;pl=ly;pUv+=du;ly+=1./float(${steps});hh=1.-textureGrad(uH,pUv,ux,uy).r;}
        {float a=ph-pl,b=ly-hh;if(a+b>0.)pUv-=du*b/(a+b);}
        float pShade=1.;
        #if NUM_DIR_LIGHTS > 0
        {vec3 L=directionalLights[0].direction;float nl=dot(L,pN),h0=1.-textureGrad(uH,pUv,ux,uy).r;if(nl>.02&&dep>.0001){vec3 t=L*dep/max(nl,.12);vec2 d2=vec2(dot(t,gU),dot(t,gV));for(int i=1;i<=14;i++){float k=float(i)/14.*h0;float hs=1.-textureGrad(uH,pUv+d2*k,ux,uy).r;pShade=min(pShade,1.-saturate((h0-k-hs)*7.));}}}
        #endif
        ${swap('map_fragment')}`)
      .replace('#include <roughnessmap_fragment>', swap('roughnessmap_fragment'))
      .replace('#include <normal_fragment_maps>', `{vec2 e=vec2(1./float(textureSize(uH,0).x),0.);float hc=textureGrad(uH,pUv,ux,uy).r;float a=textureGrad(uH,pUv+e.xy,ux,uy).r-hc,b=textureGrad(uH,pUv+e.yx,ux,uy).r-hc;normal=normalize(pN-dep*(gU*a+gV*b)/e.x);}`)
      .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>\nreflectedLight.directDiffuse*=mix(.12,1.,pShade);reflectedLight.directSpecular*=pShade;float cav=mix(.45,1.,smoothstep(0.,.75,textureGrad(uH,pUv,ux,uy).r));reflectedLight.indirectDiffuse*=cav;reflectedLight.indirectSpecular*=cav;`);
  });
}
export function crackedAsphalt(size = 1024, seed = 5, cells = 5) { // tiling albedo, height and roughness made from Voronoi cracks and grit
  const r = rng(seed), P = Array.from({ length: cells * cells }, () => [r(), r(), r()]), h = new Uint8Array(size * size * 4), a = new Uint8Array(size * size * 4), ro = new Uint8Array(size * size * 4), g = Array.from({ length: 256 * 256 }, () => r()), G = (x, y) => g[((y % 256 + 256) % 256) * 256 + ((x % 256 + 256) % 256)];
  const sm = (x, y, f) => { x = (x / size) * f; y = (y / size) * f; const i = Math.floor(x), j = Math.floor(y), u = x - i, v = y - j, q = (m, n) => G(((m % f) + f) % f, ((n % f) + f) % f + f); return (q(i, j) * (1 - u) + q(i + 1, j) * u) * (1 - v) + (q(i, j + 1) * (1 - u) + q(i + 1, j + 1) * u) * v; };
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const wx = x + (sm(x, y, 16) - 0.5) * 90 + (sm(x, y, 64) - 0.5) * 26, wy = y + (sm(y, x, 16) - 0.5) * 90 + (sm(y, x, 64) - 0.5) * 26, u = (wx / size) * cells, v = (wy / size) * cells, cx = Math.floor(u), cy = Math.floor(v); let d1 = 9, d2 = 9;
    for (let j = -1; j < 2; j++) for (let i = -1; i < 2; i++) { const p = P[(((cy + j) % cells + cells) % cells) * cells + (((cx + i) % cells + cells) % cells)], d = Math.hypot(cx + i + p[0] - u, cy + j + p[1] - v); if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) d2 = d; }
    const wide = 0.012 + 0.05 * Math.max(0, sm(x, y, 8) - 0.35), crack = THREE.MathUtils.smoothstep(d2 - d1, wide * 0.25, wide * 1.7), grit = G(x, y) * 0.5 + sm(x, y, 256) * 0.5, big = sm(x, y, 8), H = crack * (0.72 + 0.14 * grit + 0.14 * big), k = (y * size + x) * 4, c = (74 + 42 * grit + 26 * big) * (0.22 + 0.78 * crack);
    h[k] = h[k + 1] = h[k + 2] = H * 255; a[k] = c; a[k + 1] = c; a[k + 2] = c * 1.03; ro[k] = 0; ro[k + 1] = 255 * (0.8 + 0.18 * grit - 0.1 * big); h[k + 3] = a[k + 3] = ro[k + 3] = 255; }
  const T = (d, s) => { const t = new THREE.DataTexture(d, size, size); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 16; if (s) t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; return t; };
  return { map: T(a, true), height: T(h), roughnessMap: T(ro) };
}

// 5. LEAF TRANSLUCENCY -------------------------------------------------------------------------------------------------
// Light arriving on the far side of a leaf glows through it, strongest when you look toward the sun.
export function translucent(material, { color = '#c4d65a', strength = 0.8, power = 5 } = {}) {
  material.side = THREE.DoubleSide; material.alphaTest ||= 0.4;
  return patch(material, 'translucent', (s) => {
    s.uniforms.uTr = { value: new THREE.Color(color) }; s.uniforms.uTrK = { value: new THREE.Vector2(strength, power) }; material.userData.translucency = s.uniforms.uTrK;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n#ifdef USE_INSTANCING\nattribute vec3 crown;\n#endif\nvarying vec3 vCrown;').replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\nvCrown=vec3(0.,1.,0.);\n#ifdef USE_INSTANCING\nvCrown=normalize(normalMatrix*crown);\n#endif');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec3 uTr;uniform vec2 uTrK;varying vec3 vCrown;')
      .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nnormal=normalize(mix(normal,vCrown,.72));')   // shade the crown as one soft volume
      .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
        #if NUM_DIR_LIGHTS > 0
        {vec3 L=directionalLights[0].direction,V=normalize(vViewPosition);float through=pow(saturate(dot(V,-normalize(L+vCrown*.35))),uTrK.y)*2.4+saturate(-dot(vCrown,L))*.35+.10;
         reflectedLight.directDiffuse+=diffuseColor.rgb*uTr*directionalLights[0].color*through*uTrK.x*RECIPROCAL_PI;}
        #endif`);
  });
}

// 6. CASCADED SHADOW MAPS ----------------------------------------------------------------------------------------------
// Several shadow maps nested along the view: sharp by the camera, cheap far away. Every lit material must go through apply().
// three 0.186.1's CSM add-on replaces the lighting chunk with an older copy that never sets material.dfg, so every metal turns black.
// Keep the library's own opening and take only the light loops from the add-on. Does nothing once the add-on is fixed.
{ const at = 'IncidentLight directLight;', now = THREE.ShaderChunk.lights_fragment_begin, old = CSMShader.lights_fragment_begin;
  if (now.includes('material.dfg') && !old.includes('material.dfg')) CSMShader.lights_fragment_begin = now.slice(0, now.indexOf(at)) + old.slice(old.indexOf(at)); }
export class CascadedSun {
  constructor(scene, camera, { direction = new THREE.Vector3(-1, -1, -1), color = '#fff1dc', intensity = 3.4, cascades = 4, maxFar = 160, mapSize = 2048 } = {}) {
    this.csm = new CSM({ parent: scene, camera, cascades, maxFar, mode: 'practical', shadowMapSize: mapSize, lightDirection: direction.clone().normalize(), lightIntensity: intensity, lightMargin: 60, shadowBias: -0.0002 });
    this.csm.fade = true; for (const l of this.csm.lights) { l.color.set(color); l.shadow.normalBias = 0.03; l.shadow.radius = 2; } this.done = new Set();
  }
  apply(root) { root.traverse((o) => { for (const m of [o.material ?? []].flat()) if (m.isMeshStandardMaterial && !this.done.has(m)) { this.done.add(m); const own = m.userData.patches ?? []; this.csm.setupMaterial(m); const fn = m.onBeforeCompile; m.userData.patches = own.filter((p) => p.name !== 'csm'); patch(m, 'csm', fn); } }); }
  update() { this.csm.updateFrustums(); this.csm.update(); }
}

// 7. RIPPLE SIMULATION -------------------------------------------------------------------------------------------------
// The wave equation on the GPU, two textures swapped each step. Fixed time step: for films, step from zero to reach a frame.
const FS = new THREE.PlaneGeometry(2, 2), fsCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), QV = 'varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}';
const blit = (renderer, mat, target) => { const s = (blit.s ??= new THREE.Scene()), q = (blit.q ??= new THREE.Mesh(FS)); q.frustumCulled = false; q.material = mat; if (!q.parent) s.add(q); renderer.setRenderTarget(target); renderer.render(s, fsCam); };
export class Ripples {
  constructor(size = 256, damping = 0.992) {
    const o = { type: THREE.HalfFloatType, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter }; this.a = new THREE.WebGLRenderTarget(size, size, o); this.b = this.a.clone(); this.drops = [];
    this.mat = new THREE.ShaderMaterial({ uniforms: { t: { value: null }, px: { value: 1 / size }, k: { value: damping }, d: { value: Array.from({ length: 8 }, () => new THREE.Vector4()) } }, vertexShader: QV, depthTest: false,
      fragmentShader: `varying vec2 vUv;uniform sampler2D t;uniform float px,k;uniform vec4 d[8];void main(){vec2 c=texture2D(t,vUv).rg;float s=texture2D(t,vUv+vec2(px,0.)).r+texture2D(t,vUv-vec2(px,0.)).r+texture2D(t,vUv+vec2(0.,px)).r+texture2D(t,vUv-vec2(0.,px)).r;
        float n=(s*.5-c.g)*k;for(int i=0;i<8;i++)if(d[i].z>0.){float q=length(vUv-d[i].xy)/d[i].z;n+=d[i].w*exp(-q*q*4.);}gl_FragColor=vec4(n,c.r,0.,1.);}` });
  }
  drop(u, v, radius = 0.03, strength = 0.3) { this.drops.push([u, v, radius, strength]); }
  step(renderer) { const d = this.mat.uniforms.d.value, q = this.drops.splice(0, 8); d.forEach((v, i) => v.set(...(q[i] ?? [0, 0, 0, 0]))); this.mat.uniforms.t.value = this.a.texture; const old = renderer.getRenderTarget(); blit(renderer, this.mat, this.b); renderer.setRenderTarget(old); [this.a, this.b] = [this.b, this.a]; }
  get texture() { return this.a.texture; }
}
// A flat mirror whose reflection is bent by the ripples. mask (0..1) gives puddles a soft, irregular edge.
export function rippleWater(geometry, ripples, { deep = '#0b1a1c', strength = 0.6, mask = null, size = 1024 } = {}) {
  const w = new Reflector(geometry, { textureWidth: size, textureHeight: size, clipBias: 0.002, shader: { name: 'RippleWater', uniforms: { color: { value: null }, tDiffuse: { value: null }, textureMatrix: { value: null }, uR: { value: null }, uM: { value: mask }, uHasM: { value: !!mask }, uDeep: { value: new THREE.Color(deep) }, uS: { value: strength }, uSun: { value: new THREE.Vector3(0, 1, 0) } },
    vertexShader: 'uniform mat4 textureMatrix;varying vec4 vP;varying vec2 vUv;varying vec3 vW;void main(){vUv=uv;vP=textureMatrix*vec4(position,1.);vec4 w=modelMatrix*vec4(position,1.);vW=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}',
    fragmentShader: `uniform sampler2D tDiffuse,uR,uM;uniform bool uHasM;uniform vec3 uDeep,uSun;uniform float uS;varying vec4 vP;varying vec2 vUv;varying vec3 vW;
     void main(){float e=1./float(textureSize(uR,0).x);vec2 g=vec2(texture2D(uR,vUv+vec2(e,0.)).r-texture2D(uR,vUv-vec2(e,0.)).r,texture2D(uR,vUv+vec2(0.,e)).r-texture2D(uR,vUv-vec2(0.,e)).r)*uS;
      vec3 V=normalize(cameraPosition-vW),N=normalize(vec3(-g.x*5.,1.,g.y*5.));float f=.04+.96*pow(1.-max(dot(N,V),0.),5.);vec3 r=texture2D(tDiffuse,vP.xy/vP.w+clamp(g,-.05,.05)).rgb;float a=1.;if(uHasM)a=smoothstep(.42,.56,texture2D(uM,vUv).r);
      vec3 c=mix(uDeep,r,clamp(f*1.5+.28,0.,1.));c+=vec3(1.,.93,.8)*pow(max(dot(reflect(-V,N),uSun),0.),700.)*14.;gl_FragColor=vec4(c,a*.96);}` } });
  w.material.transparent = true; const before = w.onBeforeRender; w.onBeforeRender = function (...x) { w.material.uniforms.uR.value = ripples.texture; before.apply(this, x); }; return w;
}

// 8. VOLUMETRIC SMOKE --------------------------------------------------------------------------------------------------
// A ray-marched cloud inside a box. Puffs say where the smoke is, noise breaks it up, and a second short march lights it from the sun.
export function smokeVolume({ size = [8, 3, 5], puffs = 16, steps = 44, color = '#e9e6e2', density = 5.5 } = {}) {
  const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.BackSide, depthTest: false, uniforms: { p: { value: Array.from({ length: puffs }, () => new THREE.Vector4()) }, t: { value: 0 }, half_: { value: new THREE.Vector3(...size).multiplyScalar(0.5) }, sun: { value: new THREE.Vector3(0, 1, 0) }, sunC: { value: new THREE.Color('#ffe9cf').multiplyScalar(2.6) }, amb: { value: new THREE.Color('#8fa6bd') }, col: { value: new THREE.Color(color) }, den: { value: density }, tDepth: { value: null }, res: { value: new THREE.Vector2(1, 1) }, nf: { value: new THREE.Vector2(0.1, 500) } },
    vertexShader: 'varying vec3 o,v;void main(){o=(inverse(modelMatrix)*vec4(cameraPosition,1.)).xyz;v=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: `varying vec3 o,v;uniform vec4 p[${puffs}];uniform float t,den;uniform vec3 half_,sun,sunC,amb,col;uniform sampler2D tDepth;uniform vec2 res,nf;${NOISE}
     float D(vec3 q){float d=0.;for(int i=0;i<${puffs};i++)if(p[i].w>0.){vec3 k=(q-p[i].xyz)/p[i].w;d+=max(0.,1.-dot(k,k))*min(1.25,.62/p[i].w);}if(d<=0.)return 0.;float n=fbm(q*1.5+vec3(0.,-t*.45,0.));return max(0.,d*1.1-n*1.25+.12)*smoothstep(half_.y,half_.y*.55,q.y);}
     void main(){vec3 rd=normalize(v-o),a=(-half_-o)/rd,b=(half_-o)/rd,lo=min(a,b),hi=max(a,b);float n=max(max(lo.x,lo.y),max(lo.z,0.)),f=min(hi.x,min(hi.y,hi.z));if(f<=n)discard;
      float z=texture2D(tDepth,gl_FragCoord.xy/res).r;if(z>0.){float ze=nf.x*nf.y/(nf.y-z*(nf.y-nf.x));f=min(f,ze/max(-(viewMatrix*vec4(rd,0.)).z,1e-3));}if(f<=n)discard;   // stop at solid things
      float ds=(f-n)/float(${steps}),T=1.,x=n+ds*h33(vec3(gl_FragCoord.xy,t)).x;vec3 L=vec3(0.);float g=.55*pow(max(dot(rd,sun),0.),6.)*2.+.6;
      for(int i=0;i<${steps};i++){vec3 q=o+rd*x;float d=D(q);if(d>.01){float s=0.;for(int j=1;j<=4;j++)s+=D(q+sun*float(j)*.2);float li=exp(-s*.2*den*.42),k=exp(-d*den*ds);L+=T*(1.-k)*col*(sunC*li*g+amb*.55);T*=k;if(T<.02)break;}x+=ds;}
      gl_FragColor=vec4(L/max(1.-T,1e-3),1.-T);}` });
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(...size), m); mesh.userData.volume = true; mesh.frustumCulled = false; mesh.renderOrder = 10; return mesh;
}

// 9, 10, 11 live in the finishing pipeline: HEAT HAZE, GOD RAYS and PER-OBJECT MOTION BLUR, then bloom, lens and tone curve.
export const HAZE_LAYER = 11, MOVER_LAYER = 10;
export function hazeCone(length = 2.4, r0 = 0.12, r1 = 0.55) { // put behind an exhaust, over a fire or along hot asphalt. Points along +x.
  const g = new THREE.CylinderGeometry(r1, r0, length, 24, 8, true).translate(0, length / 2, 0).rotateZ(-Math.PI / 2); const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, depthTest: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { len: { value: length } },
    vertexShader: 'uniform float len;varying float k;varying vec3 n,p;void main(){k=position.x/len;n=normalize(normalMatrix*normal);vec4 q=modelViewMatrix*vec4(position,1.);p=q.xyz;gl_Position=projectionMatrix*q;}', fragmentShader: 'varying float k;varying vec3 n,p;void main(){float e=abs(dot(normalize(n),normalize(-p)));gl_FragColor=vec4(vec3(e*e*pow(1.-k,1.2)*smoothstep(0.,.06,k)),1.);}' });
  const mesh = new THREE.Mesh(g, m); mesh.layers.set(HAZE_LAYER); mesh.frustumCulled = false; return mesh;
}
export class Finisher {
  constructor(renderer, w, h, { samples = 4 } = {}) {
    this.r = renderer; const H = { type: THREE.HalfFloatType }; this.scene = new THREE.WebGLRenderTarget(w, h, { ...H, samples }); this.scene.depthTexture = new THREE.DepthTexture(w, h, THREE.FloatType); this.over = new THREE.WebGLRenderTarget(w, h, H); this.over2 = this.over.clone(); this.vel = new THREE.WebGLRenderTarget(w, h, { ...H, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); this.haze = new THREE.WebGLRenderTarget(w >> 1, h >> 1, H); this.rays = new THREE.WebGLRenderTarget(w >> 1, h >> 1, H); this.bl = [2, 4, 8, 16].map((k) => [0, 1].map(() => new THREE.WebGLRenderTarget(Math.max(1, (w / k) | 0), Math.max(1, (h / k) | 0), H)));
    this.w = w; this.h = h; this.movers = []; this.prev = new Map(); this.prevVP = null; this.on = { haze: true, rays: true, blur: true, bloom: true };
    const M = (u, f) => new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: Object.fromEntries(Object.entries(u).map(([k, v]) => [k, { value: v }])), vertexShader: QV, fragmentShader: 'varying vec2 vUv;' + f });
    this.velMat = new THREE.ShaderMaterial({ uniforms: { pm: { value: new THREE.Matrix4() }, z: { value: null }, res: { value: new THREE.Vector2(w, h) } }, vertexShader: 'uniform mat4 pm;varying vec4 a,b;void main(){vec4 q=vec4(position,1.);\n#ifdef USE_INSTANCING\nq=instanceMatrix*q;\n#endif\ngl_Position=projectionMatrix*modelViewMatrix*q;a=gl_Position;b=pm*q;}', fragmentShader: 'varying vec4 a,b;uniform sampler2D z;uniform vec2 res;void main(){if(gl_FragCoord.z>texture2D(z,gl_FragCoord.xy/res).r+2e-5)discard;gl_FragColor=vec4((a.xy/a.w-b.xy/b.w)*.5,1.,1.);}', side: THREE.DoubleSide });
    this.copy = M({ t: null }, 'uniform sampler2D t;void main(){gl_FragColor=texture2D(t,vUv);}');
    this.blurM = M({ t: null, v: null, z: null, inv: new THREE.Matrix4(), pvp: new THREE.Matrix4(), s: 0.5, on: 1, asp: w / h }, `uniform sampler2D t,v,z;uniform mat4 inv,pvp;uniform float s,on,asp;${NOISE}
      vec2 V(vec2 u){vec4 m=texture2D(v,u);if(m.b>.5)return m.xy;vec4 c=vec4(vec3(u,texture2D(z,u).r)*2.-1.,1.),w=inv*c;w/=w.w;vec4 q=pvp*w;return(c.xy-q.xy/q.w)*.5;}
      void main(){vec4 c=texture2D(t,vUv);if(on<.5){gl_FragColor=c;return;}vec2 d=V(vUv)*s;float l=length(d*vec2(asp,1.));d*=min(1.,.09/max(l,1e-5));if(l<.0006){gl_FragColor=c;return;}float j=h33(vec3(gl_FragCoord.xy,1.)).x-.5,own=texture2D(v,vUv).b;vec3 a=c.rgb;float n=1.;
       for(int i=0;i<20;i++){vec2 u=vUv+d*((float(i)+.5+j)/20.-.5);if(u.x<0.||u.y<0.||u.x>1.||u.y>1.)continue;float w=texture2D(v,u).b>.5==(own>.5)?1.:.0;a+=texture2D(t,u).rgb*w;n+=w;}   // never drag a sharp subject into the blur
       gl_FragColor=vec4(a/n,1.);}`);
    this.rayM = M({ t: null, z: null, sun: new THREE.Vector2(), k: 1, asp: w / h }, `uniform sampler2D t,z;uniform vec2 sun;uniform float k,asp;${NOISE}void main(){vec2 d=(sun-vUv)/56.;vec2 u=vUv+d*h33(vec3(gl_FragCoord.xy,3.)).x;float dec=1.;vec3 a=vec3(0.);for(int i=0;i<56;i++){if(u.x>=0.&&u.y>=0.&&u.x<=1.&&u.y<=1.){float sky=step(.99999,texture2D(z,u).r);vec2 q=(u-sun)*vec2(asp,1.);a+=max(min(texture2D(t,u).rgb,vec3(7.))-1.05,0.)*sky*exp(-dot(q,q)*20.)*dec;}dec*=.972;u+=d;}gl_FragColor=vec4(a/56.*k,1.);}`);
    this.downM = M({ t: null, first: 0, px: new THREE.Vector2() }, 'uniform sampler2D t;uniform float first;uniform vec2 px;void main(){vec3 c=vec3(0.);for(int x=-1;x<2;x+=2)for(int y=-1;y<2;y+=2)c+=min(texture2D(t,vUv+px*vec2(x,y)).rgb,vec3(30.));c*=.25;if(first>.5)c*=smoothstep(1.,2.4,max(c.r,max(c.g,c.b)));gl_FragColor=vec4(c,1.);}');
    this.gauss = M({ t: null, d: new THREE.Vector2() }, 'uniform sampler2D t;uniform vec2 d;void main(){vec3 c=texture2D(t,vUv).rgb*.2;float s=.2;for(int i=1;i<7;i++){float w=.2*exp(-float(i*i)/14.);c+=w*(texture2D(t,vUv+d*float(i)).rgb+texture2D(t,vUv-d*float(i)).rgb);s+=2.*w;}gl_FragColor=vec4(c/s,1.);}');
    this.out = M({ t: null, hz: null, ry: null, b0: null, b1: null, b2: null, b3: null, time: 0, exposure: 1, hazeK: 1, rayK: 1, bloomK: 0.10, vig: 0.28, grain: 0.012, sat: 1.14, contrast: 1.1, asp: w / h }, `uniform sampler2D t,hz,ry,b0,b1,b2,b3;uniform float time,exposure,hazeK,rayK,bloomK,vig,grain,asp,sat,contrast;${NOISE}
      vec3 aces(vec3 c){c=mat3(.59719,.076,.0284,.35458,.90834,.13383,.04823,.01566,.83777)*c;c=(c*(c+.0245786)-.000090537)/(c*(.983729*c+.4329510)+.238081);return clamp(mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602)*c,0.,1.);}
      void main(){float h=texture2D(hz,vUv).r*hazeK;vec2 q=vUv*vec2(asp,1.);vec2 o=vec2(vnoise(vec3(q*34.,time*5.))-.5,vnoise(vec3(q*34.+9.,time*5.+4.))-.5)+.5*vec2(vnoise(vec3(q*80.,time*9.))-.5,0.);vec2 u=vUv+o*h*.017;
       vec3 c=texture2D(t,u).rgb;c+=bloomK*(texture2D(b0,u).rgb+texture2D(b1,u).rgb+texture2D(b2,u).rgb+texture2D(b3,u).rgb);c+=texture2D(ry,vUv).rgb*rayK;c=aces(c*exposure*1.15);c=mix(c*12.92,1.055*pow(max(c,1e-5),vec3(1./2.4))-.055,step(.0031308,c));
       c=max(mix(vec3(dot(c,vec3(.2126,.7152,.0722))),c,sat),0.);c=clamp(mix(vec3(.42),c,contrast),0.,1.);vec2 e=vUv*2.-1.;c*=1.-vig*pow(dot(e,e)*.5,1.4);c+=(h33(vec3(gl_FragCoord.xy,floor(time*24.))).x-.5)*grain*2.;gl_FragColor=vec4(c,1.);}`);
  }
  track(object) { object.traverse((o) => o.isMesh && !o.userData.volume && o.layers.mask !== 1 << HAZE_LAYER && o.layers.enable(MOVER_LAYER)); this.movers.push(object); }
  // sun: world direction toward the sun. shutter: 0.5 is a 180-degree film shutter. Call once per frame, after moving things.
  render(scene, camera, { time = 0, sun = null, shutter = 0.5, exposure = 1, rays = 1, target = null } = {}) {
    const r = this.r, bg = scene.background, env = r.autoClear, vols = []; scene.updateMatrixWorld(); camera.updateMatrixWorld(); const vp = new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse), pvp = this.prevVP ?? vp.clone(), clearA = r.getClearAlpha(), clearC = r.getClearColor(new THREE.Color());
    scene.traverse((o) => { if (o.userData.volume && o.visible) { vols.push(o); o.visible = false; } }); r.setRenderTarget(this.scene); r.clear(); r.render(scene, camera);
    // see-through volumes go over the solid picture, using its depth
    this.copy.uniforms.t.value = this.scene.texture; blit(r, this.copy, this.over); r.setClearColor(0, 0); scene.background = null; const mask = camera.layers.mask, auto = r.shadowMap.autoUpdate; r.shadowMap.autoUpdate = false; r.autoClear = false;
    for (const o of vols) { o.visible = true; const u = o.material.uniforms; u.tDepth.value = this.scene.depthTexture; u.res.value.set(this.w, this.h); u.nf.value.set(camera.near, camera.far); u.t.value = time; if (sun) u.sun.value.copy(sun).transformDirection(new THREE.Matrix4().copy(o.matrixWorld).invert()); o.layers.enable(12); }
    if (vols.length) { camera.layers.set(12); r.setRenderTarget(this.over); r.render(scene, camera); }
    // motion of tracked objects; everything else is worked out from depth
    r.setRenderTarget(this.vel); r.clear(); if (this.on.blur) { camera.layers.set(MOVER_LAYER); const V = this.velMat; V.uniforms.z.value = this.scene.depthTexture; const keep = [];
      for (const root of this.movers) root.traverse((o) => { if (o.isMesh && o.layers.isEnabled(MOVER_LAYER)) { const old = o.onBeforeRender, pw = this.prev.get(o) ?? o.matrixWorld.clone(); keep.push([o, old]); o.onBeforeRender = () => { V.uniforms.pm.value.multiplyMatrices(pvp, pw); V.uniformsNeedUpdate = true; }; } });
      scene.overrideMaterial = V; r.render(scene, camera); scene.overrideMaterial = null; for (const [o, f] of keep) { o.onBeforeRender = f; this.prev.set(o, o.matrixWorld.clone()); } }
    r.setRenderTarget(this.haze); r.clear(); if (this.on.haze) { camera.layers.set(HAZE_LAYER); r.render(scene, camera); }
    camera.layers.mask = mask; scene.background = bg; r.autoClear = env; r.shadowMap.autoUpdate = auto; r.setClearColor(clearC, clearA);
    let u = this.blurM.uniforms; u.t.value = this.over.texture; u.v.value = this.vel.texture; u.z.value = this.scene.depthTexture; u.inv.value.copy(vp).invert(); u.pvp.value.copy(pvp); u.s.value = shutter; u.on.value = +this.on.blur; blit(r, this.blurM, this.over2);
    u = this.rayM.uniforms; u.k.value = 0; if (sun && this.on.rays) { const s = camera.position.clone().addScaledVector(sun, 1000).project(camera), f = camera.getWorldDirection(new THREE.Vector3()).dot(sun); u.sun.value.set(s.x * 0.5 + 0.5, s.y * 0.5 + 0.5); u.k.value = THREE.MathUtils.smoothstep(f, 0.25, 0.75) * rays; } u.t.value = this.scene.texture; u.z.value = this.scene.depthTexture; blit(r, this.rayM, this.rays);
    let src = this.over2; this.bl.forEach(([a, b], i) => { const d = this.downM.uniforms; d.t.value = src.texture; d.first.value = +(i === 0); d.px.value.set(0.5 / src.width, 0.5 / src.height); blit(r, this.downM, a); const g = this.gauss.uniforms; g.t.value = a.texture; g.d.value.set(1 / a.width, 0); blit(r, this.gauss, b); g.t.value = b.texture; g.d.value.set(0, 1 / a.height); blit(r, this.gauss, a); src = a; });
    u = this.out.uniforms; u.t.value = this.over2.texture; u.hz.value = this.haze.texture; u.ry.value = this.rays.texture; this.bl.forEach(([a], i) => (u['b' + i].value = a.texture)); u.time.value = time; u.exposure.value = exposure; u.bloomK.value = this.on.bloom ? 0.1 : 0; blit(r, this.out, target); this.prevVP = vp;
  }
}
