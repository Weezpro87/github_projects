---
name: react-three-fiber
description: Current React Three Fiber 9.8 (@react-three/fiber) and drei 10.7 (@react-three/drei) API on three r186 and React 19 — Canvas setup, useFrame/useThree, loading GLB with useGLTF, environment lighting, instancing, performance, TypeScript, and running R3F on WebGPURenderer with TSL. Use whenever writing or fixing three.js code inside React, Next.js or Vite React apps, or when the user mentions R3F, drei, <Canvas>, useFrame or react-three.
---

# React Three Fiber 9.8 + drei 10.7

Targets: `@react-three/fiber@9.8.x`, `@react-three/drei@10.7.x`, `three@0.186.x`, `react@>=19 <19.4` (R3F 9.8's peer range). R3F 9 requires React 19. R3F 8 was the React 18 line, so don't mix their docs.

```bash
npm i three@0.186 @react-three/fiber@9.8 @react-three/drei@10.7 react@19.2 react-dom@19.2
npm i -D @types/three@0.186
```

For the plain three.js API used inside components (color management, loaders, Timer, HDRLoader, TSL), follow the `threejs` skill too.

## Minimal app

```tsx
import { Canvas, useFrame } from '@react-three/fiber';
import { OrbitControls, Environment, ContactShadows } from '@react-three/drei';
import { useRef } from 'react';
import * as THREE from 'three';

function Spinner() {
  const ref = useRef<THREE.Mesh>(null!);
  useFrame((_state, delta) => {
    ref.current.rotation.y += delta;      // mutate refs; never setState per frame
  });
  return (
    <mesh ref={ref} castShadow>
      <boxGeometry args={[1, 1, 1]} />
      <meshStandardMaterial color="#ff5533" roughness={0.4} />
    </mesh>
  );
}

export default function App() {
  return (
    <Canvas shadows="percentage" dpr={[1, 2]} camera={{ position: [3, 2, 5], fov: 50 }}>
      <Environment preset="studio" />
      <directionalLight position={[5, 10, 5]} intensity={3} castShadow />
      <Spinner />
      <ContactShadows position={[0, -0.5, 0]} opacity={0.5} blur={2} />
      <OrbitControls makeDefault enableDamping />
    </Canvas>
  );
}
```

`<Canvas>` fills its parent. Give the parent a size (`#root { width: 100vw; height: 100vh }`), or the canvas is 0 px tall.

Use `shadows="percentage"` rather than bare `shadows`. Bare `shadows` (and `"soft"`) asks for `PCFSoftShadowMap`, which three r186 deprecated. You'd get a warning and PCF anyway. Soften PCF shadows with `shadow-radius={4}` on the light. `"variance"` (VSM) is the other soft option.

Defaults you don't need to set: antialias on, `outputColorSpace = SRGBColorSpace`, `ACESFilmicToneMapping`, a pixel ratio from `dpr`. `flat` turns tone mapping off and `linear` turns sRGB output off. Use them only on purpose.

## Hooks

| Hook | Use |
|---|---|
| `useFrame((state, delta, xrFrame) => …, priority?)` | Per-frame logic. Use `delta` for motion. A non-zero priority takes over rendering, so you must call `state.gl.render(state.scene, state.camera)` yourself. |
| `useThree((s) => s.camera)` | Read the renderer (`gl`), `scene`, `camera`, `size`, `viewport`, `invalidate`. Pass a selector so the component doesn't re-render on every change. |
| `useLoader(Loader, url, ext?)` | Suspends until loaded and caches by URL. Wrap in `<Suspense>`. |
| `useGraph(object)` | `{ nodes, materials }` lookup for a loaded scene |
| `extend({ MyClass })` | Register a custom/addon class so `<myClass />` works as JSX |

### Time inside R3F

R3F 9.8 still creates its own `THREE.Clock` (`state.clock`). With three r183+ this logs one "Clock … deprecated" warning from R3F itself. That's expected and not your bug. In components:

- use `delta` (2nd `useFrame` argument) for frame-rate-independent motion
- use `state.clock.elapsedTime` for elapsed seconds
- don't `new THREE.Clock()` yourself; if you need your own time source, use `new THREE.Timer()` (see the `threejs` skill)

## Loading GLB models

```tsx
import { useGLTF, useAnimations } from '@react-three/drei';
import { Suspense, useEffect } from 'react';

function Model({ url }: { url: string }) {
  const { scene, animations } = useGLTF(url);  // Draco handled automatically (decoder from CDN)
  const { actions } = useAnimations(animations, scene);
  useEffect(() => { actions[Object.keys(actions)[0]]?.play(); }, [actions]);
  return <primitive object={scene} />;
}
useGLTF.preload('/models/robot.glb');

<Suspense fallback={null}><Model url="/models/robot.glb" /></Suspense>
```

- `useGLTF(url, useDraco?, useMeshopt?)`. Draco and Meshopt are on by default. `useGLTF.setDecoderPath('/draco/')` self-hosts the decoder.
- `<primitive object={scene} />` mounts the cached scene, so mounting the same model twice moves it. For copies use drei's `<Clone object={scene} />`, or generate a JSX component per model with `npx gltfjsx model.glb --transform --types` (it also runs glTF-Transform compression).
- Show a loading bar with drei's `<Loader />` (DOM overlay, outside `<Canvas>`) or `useProgress()`.
- Optimize big Blender exports with the `gltf-transform` skill before shipping them.

## Environment and HDR

- `<Environment preset="city|studio|sunset|dawn|night|warehouse|forest|apartment|park|lobby" />` is fine for prototypes, but presets download from a CDN. Ship your own file for production: `<Environment files="/env/studio.hdr" />`. drei loads `.hdr` with three-stdlib's loader, so you won't get three's `RGBELoader` deprecation warning.
- Loading HDR yourself: `useLoader(HDRLoader, '/env/studio.hdr')` with `HDRLoader` from `three/addons/loaders/HDRLoader.js`. Not `RGBELoader`.
- `background`, `backgroundBlurriness`, `environmentIntensity` are props on `<Environment>`.

## Performance

- Render on demand for static scenes: `<Canvas frameloop="demand">`, then call `invalidate()` after changes (drei controls do this for you).
- Many copies: `<Instances>`/`<Instance>` from drei, or `<instancedMesh args={[geometry, material, count]}>` with `setMatrixAt` in an effect.
- Use `<PerformanceMonitor>` with `dpr` state to lower resolution on slow devices. `<AdaptiveDpr pixelated />` drops resolution while the camera moves. `<Bvh>` speeds up raycasting on heavy meshes.
- Don't create geometries, materials or vectors inside `useFrame`, and don't call `setState` from it. Reuse objects (`const v = useMemo(() => new THREE.Vector3(), [])`).
- R3F disposes geometries and materials it created when they unmount. Objects you pass with `<primitive>` are not disposed, so dispose them yourself if they're unique.

## Post-processing

For WebGLRenderer, use `@react-three/postprocessing` (`<EffectComposer><Bloom /></EffectComposer>`). It's a separate package, so check its version against your R3F before installing. On WebGPU use a TSL `RenderPipeline` (below), not that package.

## TypeScript

R3F 9 types JSX elements through the `ThreeElements` interface. Custom classes registered with `extend` need module augmentation:

```ts
import { extend, type ThreeElement } from '@react-three/fiber';
import { MyMaterial } from './MyMaterial';
extend({ MyMaterial });
declare module '@react-three/fiber' {
  interface ThreeElements { myMaterial: ThreeElement<typeof MyMaterial> }
}
```

`JSX.IntrinsicElements` augmentation (the R3F 8 way) and the `Object3DNode`/`MaterialNode` helper types are gone.

## WebGPU and TSL in R3F

`gl` accepts an async factory, so R3F can run on `WebGPURenderer`:

```tsx
import * as THREE from 'three/webgpu';
import { Canvas, extend, type ThreeToJSXElements } from '@react-three/fiber';
import { color, mix, uv, time, sin } from 'three/tsl';
import { useMemo } from 'react';

declare module '@react-three/fiber' {
  interface ThreeElements extends ThreeToJSXElements<typeof THREE> {}
}
extend(THREE as any);    // register the three/webgpu classes (node materials etc.) as JSX

function Glow() {
  const material = useMemo(() => {
    const m = new THREE.MeshStandardNodeMaterial();
    m.colorNode = mix(color('#ff3366'), color('#33ccff'), sin(time.add(uv().y.mul(6))).mul(0.5).add(0.5));
    return m;
  }, []);
  return (
    <mesh material={material}>
      <torusKnotGeometry args={[1, 0.3, 200, 32]} />
    </mesh>
  );
}

export default function App() {
  return (
    <Canvas
      shadows="percentage"          // or {{ enabled: false, type: THREE.PCFShadowMap }} for no shadows
      gl={async (props) => {
        const renderer = new THREE.WebGPURenderer(props as any);
        await renderer.init();
        return renderer;
      }}
    >
      <directionalLight position={[3, 3, 3]} intensity={3} />
      <Glow />
    </Canvas>
  );
}
```

- Always pass `shadows`, even with no shadows: `"percentage"`, or `{{ enabled: false, type: THREE.PCFShadowMap }}`. R3F 9.8 sets `PCFSoftShadowMap` whenever `shadows` is a boolean, *including the default `false`*, and WebGPURenderer on r186 warns about that on every app.
- In a WebGPU app, import from `three/webgpu` everywhere, components included, not from `three`.
- `ShaderMaterial`, `onBeforeCompile` and `@react-three/postprocessing` don't work on WebGPURenderer. Use TSL node materials and a `RenderPipeline` driven from `useFrame(({ gl, scene, camera }) => pipeline.render(), 1)` (priority 1 takes over rendering).
- Many drei helpers that rely on custom GLSL (`MeshTransmissionMaterial`, `MeshReflectorMaterial`, `shaderMaterial`, some shadow helpers) are WebGL-only. Check them before you choose WebGPU for a project that depends on them.

## Common mistakes

| Don't write | Write instead |
|---|---|
| R3F 8 docs or `react@18` with R3F 9 | R3F 9.8 needs `react >=19 <19.4` |
| `declare global { namespace JSX { interface IntrinsicElements … } }` | Augment `ThreeElements` in `@react-three/fiber` |
| `setState` inside `useFrame` | Mutate refs; use `delta` |
| `new THREE.Vector3()` inside `useFrame` | `useMemo` once, reuse |
| `new THREE.Clock()` in a component | `delta` / `state.clock.elapsedTime`, or `THREE.Timer` |
| `useLoader(RGBELoader, …)` | `useLoader(HDRLoader, …)` or `<Environment files>` |
| `<Canvas shadows>` / `shadows="soft"` on three r186 | `shadows="percentage"` + `shadow-radius` on the light |
| `<Canvas>` in a parent with no height | Give the parent an explicit size |
| `<primitive object={scene} />` twice with one model | `<Clone object={scene} />` or gltfjsx |
| Shipping `Environment preset` in production | Self-hosted `files="/env/x.hdr"` |
| `gl={{ outputEncoding: sRGBEncoding }}` | Nothing; sRGB output is the default |
| Mixing `three` and `three/webgpu` imports | One entry point per app |
| `@react-three/postprocessing` with WebGPU | TSL `RenderPipeline` |
