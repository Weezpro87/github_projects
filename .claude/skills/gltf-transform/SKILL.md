---
name: gltf-transform
description: glTF-Transform 4.5 (@gltf-transform/core, /functions, /extensions, /cli) for inspecting and optimizing GLB/glTF files before they go to three.js or React Three Fiber — Meshopt/Draco geometry compression, WebP/KTX2 texture compression, resizing, pruning, joining, simplifying, plus the decoder setup each output needs. Use when a model (often a Blender export) is too big or slow on the web, or when the user mentions glTF-Transform, gltf-transform, gltfjsx --transform, Draco, Meshopt, KTX2 or "optimize my GLB".
---

# glTF-Transform 4.5

Target: `@gltf-transform/*@4.5.x`. All packages in a project must share the same version.

## Quick path: the CLI

```bash
npx @gltf-transform/cli@4.5 inspect model.glb                    # sizes, draw calls, textures, extensions
npx @gltf-transform/cli@4.5 optimize model.glb model.opt.glb \
  --compress meshopt \
  --texture-compress webp \
  --texture-size 2048
```

`optimize` runs dedup, instance, palette, flatten, join, weld, simplify, resample, prune, sparse, texture resize/compress and geometry compression. Useful switches:

| Flag | Values | Notes |
|---|---|---|
| `--compress` | `meshopt` (default), `draco`, `quantize`, `false` | Meshopt also compresses animation and decodes fast. Draco often makes static meshes smaller but decodes slower. |
| `--texture-compress` | `webp`, `avif`, `ktx2`, `auto`, `false` | WebP/AVIF shrink the download. KTX2 shrinks GPU memory (needs `KTX2Loader`). |
| `--texture-size` | px, default 2048 | 1024 is usually enough on phones |
| `--simplify` / `--simplify-error` | bool / fraction | Lossy. Turn it off for hard-surface models whose edges must stay crisp. |
| `--join`, `--flatten`, `--instance`, `--palette` | bool | Turn off `--join`/`--flatten` if code needs to find individual named nodes |

Single steps: `meshopt`, `draco`, `webp`, `uastc`, `etc1s`, `resize`, `dedup`, `prune`, `simplify`, `center`. Run `npx @gltf-transform/cli@4.5 <command> --help` for the options. KTX2 (`uastc`, `etc1s`, `--texture-compress ktx2`) needs the KTX-Software `ktx` binary on PATH.

## Scripted pipeline (Node)

```js
// optimize.mjs   node optimize.mjs in.glb out.glb
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, prune, weld, resample, textureCompress, meshopt, instance } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import sharp from 'sharp';

await MeshoptEncoder.ready;
await MeshoptDecoder.ready;

const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });

const [input, output] = process.argv.slice(2);
const document = await io.read(input);

await document.transform(
  dedup(),
  instance(),
  weld(),
  resample(),
  prune(),
  textureCompress({ encoder: sharp, targetFormat: 'webp', resize: [2048, 2048] }),
  meshopt({ encoder: MeshoptEncoder, level: 'medium' }),
);

await io.write(output, document);
```

```bash
npm i -D @gltf-transform/core@4.5 @gltf-transform/extensions@4.5 @gltf-transform/functions@4.5 meshoptimizer sharp
```

- Register `ALL_EXTENSIONS`, or files using KHR_materials_*, KHR_texture_transform, etc. lose that data on write.
- For Draco instead of Meshopt: `import draco3d from 'draco3dgltf'`, register `'draco3d.encoder': await draco3d.createEncoderModule()` and `'draco3d.decoder': await draco3d.createDecoderModule()`, then use `draco()` in place of `meshopt()`.
- `inspect(document)` returns the same report as the CLI, so you can check a budget in CI.
- Lossy steps (`simplify`, `quantize`, texture compression) belong at the end. Keep the untouched Blender export as your source file.

## Loading the result

What you compress decides what the loader needs:

| Output contains | three.js | R3F / drei |
|---|---|---|
| `EXT_meshopt_compression` | `loader.setMeshoptDecoder(MeshoptDecoder)` from `three/addons/libs/meshopt_decoder.module.js` | `useGLTF` handles it (default on) |
| `KHR_draco_mesh_compression` | `loader.setDRACOLoader(new DRACOLoader().setDecoderPath(...))` | `useGLTF` handles it (default on) |
| `KHR_texture_basisu` (KTX2) | `loader.setKTX2Loader(new KTX2Loader().setTranscoderPath(...).detectSupport(renderer))` | `useGLTF(url, true, true, (l) => l.setKTX2Loader(ktx2))` |
| `EXT_texture_webp` / `EXT_texture_avif` | Nothing extra (browser decodes) | Nothing extra |
| `KHR_mesh_quantization` | Nothing extra | Nothing extra |

Full loader setup is in the `threejs` skill.

## From Blender

1. Apply scale/rotation (Ctrl+A › All Transforms) and name the objects you'll reference in code.
2. Bake procedural materials and textures. Only Principled BSDF with image textures survives export.
3. File › Export › glTF 2.0 › format **glTF Binary (.glb)**. Turn on +Y Up and Apply Modifiers. Turn on Animation only if needed.
4. Leave Blender's own Draco compression off and compress with glTF-Transform afterwards. It's one pipeline that's easier to reproduce and gives you Meshopt and texture compression too.
5. `inspect` → `optimize` → check it in a viewer (three.js editor, or `gltf.report`) → ship.

## gltfjsx

`npx gltfjsx model.glb --transform --types` runs a glTF-Transform pipeline (Draco, WebP, resize 1024) **and** writes a typed React component. Use it for R3F when you want JSX access to individual nodes. Use the CLI above when you need control over each step.

## WebGPU and TSL

glTF-Transform output is renderer-agnostic. The same GLB loads in `WebGPURenderer`:

- Import `GLTFLoader`, `DRACOLoader`, `KTX2Loader` from `three/addons/...` as usual. Build the scene with `three/webgpu` classes.
- `KTX2Loader.detectSupport(renderer)` accepts a `WebGPURenderer`. Call it after `await renderer.init()` so the backend's compressed-format support is known.
- Imported `MeshStandardMaterial`/`MeshPhysicalMaterial` are converted to node materials automatically. To add TSL effects, assign nodes (`material.colorNode = …`) or swap in a `MeshStandardNodeMaterial` after loading.

## Common mistakes

| Don't | Do |
|---|---|
| Mix glTF-Transform package versions | Pin every `@gltf-transform/*` to the same 4.5.x |
| `new NodeIO()` without registering extensions | `.registerExtensions(ALL_EXTENSIONS)` |
| Meshopt-compress but no `setMeshoptDecoder` in three.js | Match the decoders to the output (table above) |
| `--simplify` on hard-surface or architectural models | `--simplify false` |
| `--join`/`--flatten` when code looks up nodes by name | Turn them off for those files |
| Re-optimize an already optimized GLB repeatedly | Keep the original export, optimize from it |
| 4K textures on mobile | `--texture-size 1024` or 2048 |
| Blender Draco export + glTF-Transform Draco again | One compression step, in glTF-Transform |
