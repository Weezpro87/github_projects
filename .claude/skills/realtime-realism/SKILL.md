---
name: realtime-realism
description: Eleven graphics techniques that turn a flat three.js scene into one that looks real, as a tested library with a working demo - procedural modeling, clearcoat flake paint, dynamic reflections, parallax occlusion mapping, leaf translucency, cascaded shadows, ripple simulation, volumetric smoke, heat haze, god rays and per-object motion blur. Use for any 3D game, product shot, brand film, music video or web scene built in code; when a render looks flat, plastic, grey or like "boxes on a road"; or when someone asks for realistic cars, roads, water, trees, smoke, fire, chrome, sunlight or speed. Works live in a game and frame by frame in a film.
---

# Realtime realism

`scripts/realism.js` holds all eleven, for three.js `0.186.x` with `WebGLRenderer`. `assets/demo.html` is a street that uses every one: read it for working setups. Load the `threejs` skill too for the current API.

## Choose, then build in this order

Don't switch everything on. Name what the shot is about, then spend there. Order matters, because each layer hides mistakes in the one before it:

1. **Shape.** Silhouette first. No shader rescues a box.
2. **Light.** One sun with a clear direction, sky light, cascaded shadows. Fix a flat picture here, not with effects.
3. **Material.** Roughness variety, reflections, depth in the ground.
4. **Air.** Smoke, haze, god rays, fog.
5. **Lens.** Motion blur, bloom, tone curve, grain. Always last, always subtle.

| # | Technique | Call | Use it for | Gives it away when |
|---|---|---|---|---|
| 1 | Procedural modeling | `loft(stations)`, `tree(seed, leaf, bark)`, seeded `rng` | Cars, bottles, instruments, props, streets, forests | Every copy is identical: vary seed, scale and turn |
| 2 | Clearcoat flake paint | `flakePaint({ color })` | Cars, helmets, guitars, sneakers, title belts | Flakes are visible from far away |
| 3 | Dynamic reflections | `new LiveReflections()`, `.update(renderer, scene, obj)` | Any shiny hero object that moves | The object reflects itself, or the wrong place |
| 4 | Parallax occlusion mapping | `parallax(material, height, { depth })`, `crackedAsphalt()` | Roads, brick, graffiti walls, ring mats, stone | Depth over about 0.1, or seen edge-on: use real geometry |
| 5 | Leaf translucency | `translucent(material)` | Leaves, paper, cloth, curtains, ears | Neon colour: darken the base first |
| 6 | Cascaded shadow maps | `new CascadedSun(scene, camera)`, `.apply(scene)`, `.update()` | Any outdoor scene | A lit material that skipped `apply()` glows several times too bright |
| 7 | Ripple simulation | `new Ripples()`, `.drop()`, `.step()`, `rippleWater()` | Puddles, pools, ink, a bass drop shaking water | Strength over about 0.3 turns it to noise |
| 8 | Volumetric smoke | `smokeVolume({ size, puffs })` | Tyre smoke, stage fog, ring entrances | It never thins out: grow each puff as it ages |
| 9 | Heat haze | `hazeCone()` + `Finisher` | Exhausts, fire, amps, summer asphalt | You notice the wobble before the heat |
| 10 | God rays | `Finisher` with `sun` | Sun through trees, windows, doors, arenas | The whole frame goes foggy: something must block the sun |
| 11 | Per-object motion blur | `Finisher.track(obj)`, `shutter` | Speed, punches, spins, whip pans | The hero smears: track it, and move the camera with it |

## Minimum setup

```js
import * as R from './realism.js';
const sun = new R.CascadedSun(scene, camera, { direction: toSun.clone().negate() });
sun.apply(scene);                               // after all materials exist, and again for new ones
const live = new R.LiveReflections(256), fin = new R.Finisher(renderer, width, height);
fin.track(hero);                                // everything untracked is treated as a still world

// every frame, after moving things
sun.update();
live.update(renderer, scene, hero);             // in a game, every 2 to 4 frames
fin.render(scene, camera, { time, sun: toSun, shutter: 0.5 });   // replaces renderer.render; does tone mapping and sRGB
```

- The sky must be drawn with `depthWrite: false`, so the god rays can tell open air from things.
- Editing a built-in material? Use `patch(material, name, fn)`. Setting `onBeforeCompile` yourself wipes out the others.
- `Finisher` does its own tone curve. Leave `renderer.toneMapping` off and don't add an `OutputPass`.

## Films and games

- **Film:** every frame is a function of time. Pass `time` in and never read a clock. The ripple simulation has memory, so step it from zero with a fixed time step for each frame. For motion blur, set the pose one frame earlier, then the current one: see `draw()` in the demo. `scripts/clip.mjs` renders frames in parallel.
- **Game:** aim for 16 ms. Cut in this order: smoke `steps`, reflection size and how often it updates, cascades from 4 to 3, parallax `steps`, shadow map size. Test on the slowest phone you support. Only software rendering was measured here, so check real frame rates yourself.
- **Beat-driven work:** feed the music in. Kick to `ripples.drop()`, bass to the smoke's puff size, snare to `shutter` or `exposure`.

## Bugs already paid for

- **Metals go black with cascaded shadows.** The CSM add-on in three 0.186.1 replaces the lighting code with an older copy that never sets `material.dfg`. `realism.js` repairs it on import. If you use `CSM` on its own, you need that fix.
- **A shape looks see-through or lit from inside.** Its triangles are wound backwards.
- **An effect's switch does nothing.** `userData` keeps the uniform, so set `.value`, not the uniform itself.

## Prove it before showing it

```bash
npm i three@0.186.1   # plus Playwright with Chromium; assets/before-after.jpg shows what to expect
node .claude/skills/realtime-realism/scripts/shots.mjs node_modules/three out/             # all eleven, on and off
node .claude/skills/realtime-realism/scripts/shots.mjs node_modules/three out/ paint,smoke # just these
```

It fails if a technique errors or changes nothing. A pass means it runs, not that it looks good. **Open the on and off pictures and look**, then ask: what is this shot about, where does the eye go first, and which effect would nobody miss? Remove that one.
