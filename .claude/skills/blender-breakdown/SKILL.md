---
name: blender-breakdown
description: Build a finished, realistic Blender scene in eight layers from Python (blockout, modeling, base color, textures, materials, lighting, fx, storm, post) and turn it into a vertical "from this, to this" breakdown reel cut to a beat. Use when making a Blender scene, environment, 3D still, looping background, music visual or cover art with code, when a render looks flat, plastic or fake, when asked for rain, steam, wet ground, lightning or night lighting, or for a making-of, before/after or process video of 3D work.
---

# Blender breakdown

One scene, one locked camera, one layer added at a time. Learned from a study of [a reel by @creativegonzalo](https://www.instagram.com/reel/DhlRmdwABgx/) (a jungle waterfall, made with Claude, Blender and free Poly Haven assets, no AI video model). Use the method, not the scene: build the person's own idea.

The reel shows the results of each step but not its settings or prompts. The step order, captions and timings below were read off the video; the Blender settings are this skill's own.

## Run it

Needs ffmpeg and `pip install bpy numpy pillow` (`bpy` needs the Python version it is built for), or the Blender app for the renders.

```bash
S=.claude/skills/blender-breakdown/scripts
python3 $S/polyhaven.py search models boombox crate              # find free CC0 assets
python3 $S/polyhaven.py get assets/ boombox brick_wall_10        # download them
python3 $S/stages.py scene.py assets/ out/ --only 20 --width 360 --height 640 --samples 16   # preview, about 30 s on 4 CPU cores
python3 $S/stages.py scene.py assets/ out/                       # final frames and out/scene.blend
python3 $S/reveal.py plan.json out/ reel.mp4 --bpm 125           # the video
```

On a Mac: `/Applications/Blender.app/Contents/MacOS/Blender --background --python $S/stages.py -- scene.py assets/ out/ --gpu`. For full quality there, add `--width 1080 --height 1920 --samples 128`.

Start from `examples/blender-breakdown/alley.py` (a 90s graffiti alley) and its `plan.json`. A scene file defines `build(kit)`; author only the **finished** look. `stages.py` derives every earlier stage by swapping materials and lights, so the layers always line up.

## The eight layers

| Stage | What it adds | What makes it work |
|---|---|---|
| 0 Blockout | Chunky low-poly, loud toy colours, odd-coloured sky | The "from this". It must look naive, or the finish has nothing to beat. Set `toy=` colours |
| 1 Modeling | All the geometry in grey clay | Judge silhouette and depth here. If clay is boring, textures will not save it |
| 2 Base color | One flat colour per piece | Checks the palette: big shapes must separate by colour alone |
| 3 Textures | Real surfaces, no shine | Texture scale in real metres. Wrong scale is the top cause of "looks like a miniature" |
| 4 Materials | Roughness, bump, wetness, reflections | The biggest jump towards real. Water on the ground doubles your light for free |
| 5 Lighting | Daylight off, the real light on | Cool moon from behind, one warm lamp on the hero, a small accent. Mostly dark |
| 6 FX | The hero's movement: falling water, steam | Something must move, even with a locked camera |
| 7 Storm | Rain, lightning | Lightning is hard peak, dip, second peak, gone in 0.4 s. It shows off the wet materials |
| 8 Post | Bloom, contrast, vignette, grain | Small amounts. Glow comes only from the highlights |

Compose in three depths: something dark and out of focus near the lens (leaves, a cable), the hero in the middle, a lit wall or sky behind. Lead to the hero with the ground (the reel's pool, the alley's puddles).

## Order of work

1. Agree on the place, the hero object, the time of day and what moves. One sentence each.
2. Search Poly Haven for hero props and textures. Use boxes and tubes for the rest.
3. Write `scene.py`; preview all stages small; look at the sheet and fix. Expect two or three rounds:
   - **Clay first**, then palette, then light. Do not tune light over a bad layout.
   - **Metal is black at night?** It shows what it reflects. Put a soft area light behind the camera.
   - **Steam hides the hero?** Lower `density`; it should read as wisps.
   - **Daylight stages murky?** They have their own exposure in `apply_stage`; do not brighten the night to fix them.
4. Render the final frames in the background. Then make the video.

## Kit reference (`stages.py`)

- `k.surface(name, texture, scale, tint, wet, puddles, metallic, emission, toy)`: a finished material. `scale` is metres per tile.
- `k.box`, `k.tube`, `k.model(asset, at, rot_z, scale, only=[...])`: geometry. `detail=True` hides it from the blockout.
- `k.camera(at, look_at, lens, focus, fstop)`: call it before `k.steam`, whose puffs face the camera.
- `k.light(kind, ...)`: on from stage 5. `NIGHT` in the scene file is the sky colour and strength.
- `k.steam`, `k.rain`, `k.lightning`: all loop perfectly over `--frames`.
- Anything you make by hand: `k.tag(obj, detail=False, fx=0)`, or it will show in every stage and never change material. `fx=6` or `7` makes it appear at that stage.
- `--animate-all` renders every stage as a loop, for a moving camera or wind. The reel does this (its leaves sway in every step); it costs far more render time.

## The video

Timing read off the reel: a hit lands about every 1.92 s, which is one bar at 125 BPM. One step per bar.

| When (125 BPM) | Beat |
|---|---|
| 0.0 | Finished shot at frame one: split screen, "From this / to this." No intro |
| 2.9 | "How? In 8 steps." Sound drops out |
| 3.8 | Steps, one a bar. The new stage wipes in from the left in about half a second, then holds |
| 19.2 | "to this." alone over the finished shot |
| 21.1 | Credit, with the asset source |
| 22.6 | Split screen again and a question with numbered answers: "Which step changed it most?" It earns comments, and it matches the opening so the reel loops |

Sound carries it: a boom on every wipe, near silence for the early steps, and rain that rises as the weather layers arrive. `reveal.py` makes a placeholder. For the person's own beat, use `--audio track.wav --bpm 90` with the first downbeat at 0:00; the steps then land on their bars.

`plan.json` holds the words: `bpm`, `push_in`, `opening`, `steps` (each with `stage`, `title`, `sub`), `credit`, `question`, and optionally `font`. Drop or reorder steps freely. Keep subs under about 30 characters. Only claim "no AI video model" when it is true, and credit the asset source.
