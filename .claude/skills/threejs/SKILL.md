---
name: threejs
description: Current three.js r186 (npm three@0.186.x) API for plain JavaScript/TypeScript scenes — WebGLRenderer setup, color management, loaders (GLTFLoader, HDRLoader, KTX2Loader, DRACOLoader, Meshopt), the animation loop with Timer, lights, shadows, post-processing, disposal, plus WebGPURenderer and TSL. Use whenever writing, reviewing or fixing three.js code that does not use React Three Fiber, or when the user mentions three.js, WebGL, WebGPU, TSL, GLB/glTF in the browser, or a Blender export shown on the web.
---

# three.js r186

Target: `three@0.186.x` (r186). Every import, class and method below was checked against the published package. If the project pins another version, read its `node_modules/three/package.json` first and treat anything marked "rNNN" accordingly.

Making it look real (reflections, wet roads, smoke, god rays, motion blur)? Use the `realtime-realism` skill with this one.

## Imports

```js
import * as THREE from 'three';                                   // core + WebGLRenderer
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';

// WebGPU / TSL entry points (do not mix with 'three' in the same file)
import * as THREE from 'three/webgpu';
import { Fn, uniform, color, uv, time } from 'three/tsl';
```

- `three/addons/*` maps to `examples/jsm/*`. Both work; prefer `three/addons`.
- `examples/js` (global scripts) no longer exists. Never use `<script src=".../examples/js/...">` or `THREE.OrbitControls`.
- In a plain HTML page use an import map:

```html
<script type="importmap">
{ "imports": {
  "three": "https://cdn.jsdelivr.net/npm/three@0.186.1/build/three.module.js",
  "three/addons/": "https://cdn.jsdelivr.net/npm/three@0.186.1/examples/jsm/",
  "three/webgpu": "https://cdn.jsdelivr.net/npm/three@0.186.1/build/three.webgpu.js",
  "three/tsl": "https://cdn.jsdelivr.net/npm/three@0.186.1/build/three.tsl.js"
} }
</script>
```

## Minimal WebGL scene

```js
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.toneMapping = THREE.ACESFilmicToneMapping;   // or AgXToneMapping / NeutralToneMapping
renderer.shadowMap.enabled = true;            // PCFShadowMap is the default type
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x111111);

const camera = new THREE.PerspectiveCamera(50, window.innerWidth / window.innerHeight, 0.1, 100);
camera.position.set(3, 2, 5);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;

scene.add(new THREE.HemisphereLight(0xffffff, 0x444444, 1.5));
const sun = new THREE.DirectionalLight(0xffffff, 3);
sun.position.set(5, 10, 5);
sun.castShadow = true;
scene.add(sun);

const mesh = new THREE.Mesh(
  new THREE.BoxGeometry(1, 1, 1),
  new THREE.MeshStandardMaterial({ color: 0xff5533, roughness: 0.4 })
);
mesh.castShadow = true;
scene.add(mesh);

const timer = new THREE.Timer();
timer.connect(document);              // pauses delta while the tab is hidden

renderer.setAnimationLoop((timestamp) => {
  timer.update(timestamp);
  const dt = timer.getDelta();        // seconds
  mesh.rotation.y += dt;
  controls.update(dt);
  renderer.render(scene, camera);
});

window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});
```

Use `renderer.setAnimationLoop` rather than a hand-rolled `requestAnimationFrame` loop: it is required for WebXR and for WebGPURenderer.

## Time: Timer, not Clock

`THREE.Clock` is deprecated since r183 and logs a warning when constructed. `THREE.Timer` is in core (`import { Timer } from 'three'`, not from addons).

| Clock (old) | Timer (current) |
|---|---|
| `clock.getDelta()` | `timer.update(timestamp); timer.getDelta()` |
| `clock.getElapsedTime()` | `timer.getElapsed()` |
| — | `timer.setTimescale(0.5)`, `timer.reset()`, `timer.connect(document)`, `timer.dispose()` |

Call `update()` exactly once per frame, before reading delta or elapsed.

## Color management

- `ColorManagement.enabled` is `true` and `renderer.outputColorSpace` is `SRGBColorSpace` by default. Don't set them again.
- Color textures you load yourself need `texture.colorSpace = THREE.SRGBColorSpace` (base color, emissive). Data textures (normal, roughness, metalness, AO) stay `NoColorSpace`. GLTFLoader sets this for you.
- `renderer.outputEncoding`, `texture.encoding`, `sRGBEncoding` and `LinearEncoding` were removed. Use `outputColorSpace` / `colorSpace`.
- Light intensities are physical (candela/lux-like). `renderer.physicallyCorrectLights` and `useLegacyLights` were removed. If a scene ported from old code looks dark, raise intensities (a directional light of around 2–4, a point light of tens to hundreds of candela with `decay = 2`).

## Loading models (GLB/glTF)

```js
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

const draco = new DRACOLoader().setDecoderPath('https://cdn.jsdelivr.net/npm/three@0.186.1/examples/jsm/libs/draco/gltf/');
const ktx2 = new KTX2Loader()
  .setTranscoderPath('https://cdn.jsdelivr.net/npm/three@0.186.1/examples/jsm/libs/basis/')
  .detectSupport(renderer);            // needs the renderer, call after creating it

const loader = new GLTFLoader()
  .setDRACOLoader(draco)
  .setKTX2Loader(ktx2)
  .setMeshoptDecoder(MeshoptDecoder);

const gltf = await loader.loadAsync('/models/scene.glb');
scene.add(gltf.scene);

// Animations
const mixer = new THREE.AnimationMixer(gltf.scene);
gltf.animations.forEach((clip) => mixer.clipAction(clip).play());
// in the loop: mixer.update(dt);
```

- Use `loadAsync` with `await`; there's no need to wrap `load` in a Promise.
- Only attach the Draco/KTX2/Meshopt helpers the file needs. They're harmless otherwise, but each decoder downloads on first use.
- Shadows on imported meshes: `gltf.scene.traverse((o) => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; } });`
- Exporting from Blender: File › Export › glTF 2.0, format "glTF Binary (.glb)", +Y Up on, Apply Modifiers on. Principled BSDF maps straight to `MeshStandardMaterial`/`MeshPhysicalMaterial`. Blender's light watts don't convert 1:1, so rebuild lighting in three.js or tune intensities after import. Shrink the file with the `gltf-transform` skill.

## Environment lighting (HDR)

`RGBELoader` was renamed to `HDRLoader` in r180. The old name still exists as a deprecated subclass that warns.

```js
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';

const hdr = await new HDRLoader().loadAsync('/env/studio.hdr');
hdr.mapping = THREE.EquirectangularReflectionMapping;
scene.environment = hdr;           // lights PBR materials
scene.background = hdr;            // optional
scene.backgroundBlurriness = 0.3;  // optional
scene.environmentIntensity = 1;
```

Other environment sources: `EXRLoader`, `UltraHDRLoader` (gain-map JPEG, much smaller), or a procedural `RoomEnvironment` via `PMREMGenerator`:

```js
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
```

## Performance

- Many copies of one mesh → `InstancedMesh` (set `setMatrixAt`, then `instanceMatrix.needsUpdate = true`). Many different meshes sharing a material → `BatchedMesh`.
- Merge static geometry with `mergeGeometries` from `three/addons/utils/BufferGeometryUtils.js`. It was called `mergeBufferGeometries` before r151; that name is gone.
- Shadows: `PCFSoftShadowMap` is deprecated in r186 and falls back to `PCFShadowMap` with a warning. Keep the default `PCFShadowMap` and soften with `light.shadow.radius`, or use `VSMShadowMap`.
- Cap the pixel ratio at 2. Turn shadows on only for lights and meshes that need them. Shadow-casting directional lights need a tight `shadow.camera` box.
- `renderer.info.render.calls` / `.triangles` tell you the draw-call and triangle count.

## Disposal

GPU memory is not garbage collected. When removing objects for good:

```js
function disposeObject(root) {
  root.traverse((o) => {
    if (o.geometry) o.geometry.dispose();
    if (o.material) {
      for (const m of Array.isArray(o.material) ? o.material : [o.material]) {
        for (const v of Object.values(m)) if (v && v.isTexture) v.dispose();
        m.dispose();
      }
    }
  });
  root.removeFromParent();
}
// tearing down the whole app:
renderer.setAnimationLoop(null);
controls.dispose();
renderer.dispose();
```

## Post-processing on WebGLRenderer

`EffectComposer` is still the WebGL path. End the chain with `OutputPass`, which does tone mapping and sRGB conversion. Without it the image looks washed out or too dark.

```js
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

const composer = new EffectComposer(renderer);
composer.addPass(new RenderPass(scene, camera));
composer.addPass(new UnrealBloomPass(new THREE.Vector2(innerWidth, innerHeight), 0.6, 0.4, 0.85));
composer.addPass(new OutputPass());
// loop: composer.render();   resize: composer.setSize(w, h);
```

## WebGPU and TSL

The three.js docs point new work, and LLMs, at `WebGPURenderer` with TSL (three.js Shading Language) for custom shaders and materials. `WebGPURenderer` falls back to a WebGL 2 backend automatically when WebGPU isn't available, so one code path covers both.

```js
import * as THREE from 'three/webgpu';
import { Fn, uniform, uv, time, sin, mix, color, positionLocal, normalLocal, pass } from 'three/tsl';
import { bloom } from 'three/addons/tsl/display/BloomNode.js';

const renderer = new THREE.WebGPURenderer({ antialias: true });   // { forceWebGL: true } to test the fallback
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setSize(innerWidth, innerHeight);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
document.body.appendChild(renderer.domElement);
await renderer.init();                                           // before the first render / compute

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(50, innerWidth / innerHeight, 0.1, 100);
camera.position.z = 4;

// A TSL material: node properties replace GLSL strings
const tint = uniform(color(0xff3366));
const material = new THREE.MeshStandardNodeMaterial({ roughness: 0.3 });
material.colorNode = mix(tint, color(0x33ccff), uv().y);
material.positionNode = Fn(() => {
  const wave = sin(positionLocal.y.mul(4).add(time.mul(2))).mul(0.1);
  return positionLocal.add(normalLocal.mul(wave));
})();
scene.add(new THREE.Mesh(new THREE.TorusKnotGeometry(1, 0.3, 200, 32), material));
scene.add(new THREE.DirectionalLight(0xffffff, 3));

// Post-processing: RenderPipeline (was PostProcessing before r183)
const pipeline = new THREE.RenderPipeline(renderer);
const scenePass = pass(scene, camera);
const sceneColor = scenePass.getTextureNode('output');
pipeline.outputNode = sceneColor.add(bloom(sceneColor, 0.6, 0.4, 0.8));

renderer.setAnimationLoop(() => pipeline.render());
// tint.value.set(0x00ff00)  ← update a uniform from JS
```

Rules for the WebGPU path:

- Import everything from `three/webgpu` and `three/tsl`. Don't mix `import * as THREE from 'three'` into the same scene: you'd get two copies of the classes and `instanceof` checks fail.
- Use `await renderer.init()` once, then plain `render()`. `renderAsync()` is deprecated (r181). Compute: `renderer.compute(node)` after init, or `await renderer.computeAsync(node)`.
- Regular materials (`MeshStandardMaterial`, etc.) work and are converted to node materials. Use the `*NodeMaterial` classes when you set `colorNode`, `positionNode`, `normalNode`, `emissiveNode`, `opacityNode`, `fragmentNode`, etc.
- `ShaderMaterial`, `RawShaderMaterial` and `material.onBeforeCompile` are **not supported** by WebGPURenderer. Port GLSL to TSL with `Fn`, or keep that scene on WebGLRenderer.
- `EffectComposer` passes don't work with WebGPURenderer. Use `RenderPipeline` with nodes from `three/addons/tsl/display/` (`bloom`, `fxaa`, `smaa`, `ao` (GTAONode), `dof`, `ssr`, `traa`, `outline`, `film`, `rgbShift`, …).
- `RenderPipeline` applies tone mapping and the output color space for you (`outputColorTransform = true`). Don't add your own sRGB conversion at the end.
- GPU particles and simulations: `instancedArray(count, 'vec3')` for storage buffers, `Fn(() => { ... })().compute(count)` for kernels, `instanceIndex` to address elements.
- Common TSL building blocks: `uniform`, `attribute`, `varying`, `texture`, `uv`, `time`, `deltaTime`, `screenUV`, `positionLocal/World`, `normalLocal/World`, `mix`, `step`, `smoothstep`, `sin`, `hash`, `mx_noise_float`, `If`, `Loop`, `vec2/3/4`, `float`, `color`. Method chaining: `a.mul(b).add(c)`.

## Common mistakes (outdated patterns models still produce)

| Don't write | Write instead | Since |
|---|---|---|
| `new RGBELoader()` | `new HDRLoader()` from `loaders/HDRLoader.js` | r180 |
| `new THREE.Clock()` | `new THREE.Timer()` + `timer.update(ts)` each frame | r183 |
| `new THREE.PostProcessing(renderer)` | `new THREE.RenderPipeline(renderer)` | r183 |
| `await renderer.renderAsync(...)` | `await renderer.init()` once, then `renderer.render(...)` | r181 |
| `WebGLRenderer({ context: gl1 })`, WebGL 1 fallbacks, `renderer.capabilities.isWebGL2` checks | WebGL 2 only | r163 |
| `renderer.outputEncoding = sRGBEncoding` | `renderer.outputColorSpace = SRGBColorSpace` (already the default) | r152 / removed r162 |
| `texture.encoding = sRGBEncoding` | `texture.colorSpace = SRGBColorSpace` | r152 / removed r162 |
| `renderer.physicallyCorrectLights = true`, `useLegacyLights` | Delete it; physical lighting is the only mode | removed r165 |
| `renderer.shadowMap.type = PCFSoftShadowMap` | `PCFShadowMap` (default) + `light.shadow.radius`, or `VSMShadowMap` | r186 |
| `THREE.Geometry`, `Face3` | `BufferGeometry` | r125 |
| `mergeBufferGeometries` | `mergeGeometries` | r151 |
| `import ... from 'three/examples/js/...'`, `THREE.OrbitControls` | `three/addons/...` ES modules | r148 |
| `ShaderMaterial` / `onBeforeCompile` with WebGPURenderer | TSL node materials | — |
| `EffectComposer` with WebGPURenderer | `RenderPipeline` + `pass()` + TSL display nodes | — |
| `import * as THREE from 'three'` alongside `three/webgpu` | One entry point per app: `three/webgpu` | — |
| `requestAnimationFrame(loop)` with WebGPU/WebXR | `renderer.setAnimationLoop(loop)` | — |
| Forgetting `OutputPass` after `EffectComposer` | Always add `OutputPass` last | r154 |

When unsure whether an API exists in the installed version, grep `node_modules/three/src` or `node_modules/three/examples/jsm` before using it. Deprecated APIs keep a `@deprecated, rNNN` comment next to their `console.warn`.
