# github_projects

## AI film workflow: maps, blocking, previz and context shots

These skills come from the techniques in Higgsfield AI's filmmaking workshop. They keep sets, characters and camera moves consistent when you make a scene with AI video models.

| Skill | What it does |
|---|---|
| `/ai-film-workflow` | The whole process, step by step: references and an anchor object, shot list, map, blocking, previz, prompt, generate, trim, edit in iMovie |
| `/shot-map` | Draws a top-down map of a shot (clock face, anchor, who stands where, dashed camera path) to upload as a reference. Camera moves that text prompts keep getting wrong |
| `/blender-previz` | Builds a grey blockout in Blender from the same shot file and renders a reference video. Opens as a `.blend` you can adjust |
| `/shot-prompt` | Writes the timestamped prompt. Now includes blocking, the anchor and the 2-second context shot, and steers away from looks that give AI away |
| `/slop-check` | Reviews a generated take or still image in three levels, fixed from the bottom up: integrity (morphing, physics), logic (cause and effect), cinema (blocking, acting, framing, light, generic AI look). Makes a timestamped contact sheet of the clip so problems are named by the second. Checks stills for the six image tells and each image model's mark, and measures depth and neon |
| `/beat-cut` | Measures a reference film's cut rhythm, plans coverage, and assembles a rough cut where every cut lands on your track's beat, with optional 2.39:1 letterbox |

One `shot.json` drives both the map and the previz:

```bash
python3 .claude/skills/shot-map/scripts/shot_map.py shot.json map.png
blender --background --python .claude/skills/blender-previz/scripts/previz.py -- shot.json previz/
.claude/skills/slop-check/scripts/review_sheet.sh clip.mp4             # contact sheet for reviewing a take
.claude/skills/ai-film-workflow/scripts/trim_context.sh clip.mp4      # cut off the 2-second context shot
python3 .claude/skills/slop-check/scripts/image_tells.py still.png     # depth, neon and blown highlights in a still
python3 .claude/skills/beat-cut/scripts/cut_rhythm.py ref.mp4 --bpm 90 # how fast a film you like cuts
python3 .claude/skills/beat-cut/scripts/rough_cut.py cut.json rough.mp4 # clips cut to the beat
```

**Sample:** [`examples/ai-film-workflow`](examples/ai-film-workflow) recreates the workshop's arena orbit: [`arena-shot.json`](examples/ai-film-workflow/arena-shot.json), its [map](examples/ai-film-workflow/arena-map.png) and [`previz/previz.mp4`](examples/ai-film-workflow/previz/previz.mp4), 2 seconds of context shot followed by an 8-second orbit.

## Finished Blender scenes in eight layers: `/blender-breakdown`

[`.claude/skills/blender-breakdown`](.claude/skills/blender-breakdown/SKILL.md) builds a realistic Blender scene from Python one layer at a time (blockout, modeling, base color, textures, materials, lighting, fx, storm, post), then cuts the layers into a vertical "from this, to this" reel with one step per bar of your beat. You write only the finished scene; the earlier looks are derived from it. It downloads free CC0 models and textures from [Poly Haven](https://polyhaven.com).

**Sample:** [`examples/blender-breakdown`](examples/blender-breakdown) is a 90s graffiti alley: [`alley.py`](examples/blender-breakdown/alley.py), its captions in [`plan.json`](examples/blender-breakdown/plan.json), and the [finished reel](examples/blender-breakdown/alley.mp4). Change the word on the wall with `TAG=YOURNAME`.

## Shot prompts for AI video: `/shot-prompt`

`.claude/skills/shot-prompt` takes four things from you (model and length, who and where, what happens, the line and how it's said) and turns them into a timestamped prompt for reference-based video models such as Seedance, Kling, Veo, Runway and Luma. Every prompt has seven sections in the same order: **References** (what each @tag stands for), **Start** (the first frame), **Action** (timed beats), **Line** (delivery, then the exact words), **Camera** (shot size, angle, lens, movement), **Light** and **End state** (the last frame, so the next shot can start there). It also writes shot lists that carry over from one shot to the next, and changes only the section that went wrong when you revise.

Try: `/shot-prompt 8 seconds. @Weez at the @MPC in the @Studio, finger-drums a beat, nods, leans back. Late night, warm.`

## Video skills: Remotion

`.claude/skills/remotion-*` holds [Remotion's official agent skills](https://github.com/remotion-dev/skills) (v4.0.548, commit `10b5cd0`), copied unchanged. With them Claude Code can make videos as React code: create a project, animate, add captions and audio, preview in Remotion Studio, and render to MP4.

| Skill | Use it for |
|---|---|
| `/remotion-create` | Start a new video project |
| `/remotion-markup` | Animation, text, images, audio, effects, transitions, 3D |
| `/remotion-studio` | Live preview in the browser |
| `/remotion-render` | Export MP4, a still image or a timeline |
| `/remotion-captions` | Transcribe and animate subtitles |
| `/remotion-best-practices` | Not sure which one? This one routes to the rest |

The others are `remotion-docs`, `remotion-elements`, `remotion-interactivity`, `remotion-maps`, `remotion-multimedia`, `remotion-saas`, `remotion-upgrade` and `remotion-license`.

Before they were added, every file was read for unsafe commands or data access. None were found. The only keys are blank placeholders for the optional map services.

**License:** Remotion is free for individuals and teams of up to 3 people. Bigger companies need a [company license](https://www.remotion.dev/docs/license). The full license text is in [`.claude/skills/LICENSE-remotion.md`](.claude/skills/LICENSE-remotion.md), and [`.claude/skills/THIRD_PARTY_NOTICES.md`](.claude/skills/THIRD_PARTY_NOTICES.md) lists where every copied skill came from.

**Sample:** [`examples/remotion-beat-tape`](examples/remotion-beat-tape) is a 5-second, 1080×1080 beat-tape promo made with these skills: a springing title and bars pulsing at 90 BPM. [Watch `promo.mp4`](examples/remotion-beat-tape/promo.mp4). To edit it:

```bash
cd examples/remotion-beat-tape
npm install
npx remotion studio                                    # live preview
npx remotion render BeatTapePromo out/promo.mp4        # export
```

Change the title or tagline in `src/Composition.tsx` (`defaultProps`), or straight in Studio.

**15-second promo:** [`examples/beat-tape-promo-15s`](examples/beat-tape-promo-15s) is a vertical 1080×1920 promo for Reels, TikTok and Shorts with four scenes (intro, title, tracklist, out now). It plays over Weez's own navy-and-gold painting with a slow camera drift, and the gold veins and spectrum bars react to the real audio. It uses a placeholder beat until you drop in your own track. [Watch `promo-15s.mp4`](examples/beat-tape-promo-15s/promo-15s.mp4).

## Video skills: HyperFrames

Nine skills from [HeyGen's HyperFrames](https://github.com/heygen-com/hyperframes) (Apache-2.0), copied unchanged into `.claude/skills/`. HyperFrames writes each video as HTML + GSAP, then renders it to MP4. It does the same job as Remotion, with no React.

| Skill | What it's for |
|---|---|
| `/hyperframes` | Start here: make, edit or render any video |
| `/hyperframes-cli` | Scaffold, check, preview, render |
| `/hyperframes-registry` | About 450 ready-made titles, transitions, captions and overlays |
| `/media-use` | Music, SFX, voiceover, transcripts, color grades (some need a HeyGen or Google key) |
| `/remotion-to-hyperframes` | Port a Remotion video (like the beat tape promo) over |
| `/reverse-any-video` | Rebuild a video file as an editable project |
| `/style-sampling` | New episode in one of five explainer styles |
| `/slideshow` | Live presentation decks |
| `/figma` | Bring Figma designs into a video |

**Telemetry is off** in this repo: `.claude/settings.json` sets `HYPERFRAMES_NO_TELEMETRY=1` and `DO_NOT_TRACK=1`. Source commit and license: `.claude/skills/hyperframes/UPSTREAM.md`.

**Sample:** [`examples/hyperframes-sample`](examples/hyperframes-sample) is a 6-second vertical "Weez Beat Tapes" clip over Weez's painting. [Watch `sample.mp4`](examples/hyperframes-sample/sample.mp4).

## Video skills: claude-shorts

`/shorts` ([AgriciDaniel/claude-shorts](https://github.com/AgriciDaniel/claude-shorts), MIT) turns a long video into vertical Shorts, Reels and TikToks with animated captions. It transcribes the video, Claude picks and scores the best 15–55 s moments, and you choose which to keep and a caption style (bold, bounce or clean). Then it crops to 9:16 (following your face), renders the captions with Remotion, and exports YouTube, TikTok and Instagram versions.

**Setup on a new machine:** `bash .claude/skills/shorts/setup.sh` (needs ffmpeg and jq; on a Mac, `brew install ffmpeg jq`). A few small fixes were needed for current versions of the tools; they're listed in `.claude/skills/shorts/UPSTREAM.md`.

**Sample:** [`examples/shorts-sample`](examples/shorts-sample) is a test run on a 90-second studio talk. [Watch `short_01_tiktok.mp4`](examples/shorts-sample/short_01_tiktok.mp4).

## Motion cloning: MotionClone

[`.claude/skills/motionclone`](.claude/skills/motionclone/SKILL.md) teaches Claude Code to set up and run [MotionClone](https://github.com/LPengYang/MotionClone) (ICLR 2025). MotionClone copies the camera move or a subject's motion from a reference video onto new AI-generated clips, from text, an image or a sketch.

- **Needs an NVIDIA GPU** (CUDA 11.8). It won't run on a Mac, so use a cloud GPU or a PC with an NVIDIA card.
- Output is about 2 seconds per clip at 512×512 (Stable Diffusion 1.5 + AnimateDiff). Good for b-roll and textures that you upscale.
- MotionClone has **no license**, so its code isn't copied here. The skill clones it from upstream at a pinned commit, deletes the compiled `.pyc` files, and downloads models only from their official Hugging Face repos.
- The skill also fixes upstream gotchas: a dead model link, a misnamed adapter file, a ~45 GB download cut to ~6 GB, a misspelled prompt key that silently drops the quality prompt, and a stale motion cache.

## Three.js Skills for Claude Code

Skill files that give Claude Code current, verified knowledge of three.js, so the code it writes runs on the release you actually install.

The skills target **three.js r186** (`three@0.186.x`), **React Three Fiber 9.8** with **drei 10.7**, and **glTF-Transform 4.5**. Rendering examples use `WebGLRenderer`, directly or through React Three Fiber. The WebGPU and TSL section in every skill covers `WebGPURenderer`.

| Skill | Use it for |
|---|---|
| [`threejs`](.claude/skills/threejs/SKILL.md) | Plain three.js: renderer, color management, loaders, `Timer`, `HDRLoader`, post-processing, disposal, WebGPU + TSL |
| [`react-three-fiber`](.claude/skills/react-three-fiber/SKILL.md) | R3F + drei in React 19: `<Canvas>`, hooks, `useGLTF`, environments, performance, TypeScript, R3F on WebGPU |
| [`gltf-transform`](.claude/skills/gltf-transform/SKILL.md) | Shrinking GLB/glTF files (Blender exports): Meshopt, Draco, WebP/KTX2, and the loader setup each one needs |

### Why

Claude Code knows three.js from its training data, which mixes many releases. A lot changed between r160 and r186:

- `RGBELoader` became `HDRLoader` (r180)
- `Clock` gave way to `Timer` (r183)
- `PostProcessing` became `RenderPipeline` (r183)
- `renderAsync()` was deprecated in favor of `await renderer.init()` + `render()` (r181)
- `PCFSoftShadowMap` was deprecated and falls back to `PCFShadowMap` (r186)
- WebGL 1 support is gone (r163)
- the three.js docs now point to `WebGPURenderer` with TSL for custom shaders and materials

These skills give Claude Code the current API, working examples, and a **Common mistakes** table of the outdated patterns models still reach for.

### Install

Claude Code picks up skills from `.claude/skills/` in a project, or from `~/.claude/skills/` for all your projects.

```bash
# one project
cp -r .claude/skills/* /path/to/your-project/.claude/skills/

# every project
mkdir -p ~/.claude/skills && cp -r .claude/skills/* ~/.claude/skills/
```

Claude loads a skill on its own when the task matches its description: three.js code, an R3F component, or "optimize my GLB". You can also call one by name, e.g. `/threejs`.

### How it was verified

Every API in the skills was checked against the published npm packages (`three@0.186.1`, `@react-three/fiber@9.8.2`, `@react-three/drei@10.7.9`, `@gltf-transform/*@4.5.1`). The `tests/` folder runs the skills' own examples:

- type-checks the R3F examples with TypeScript
- runs the glTF-Transform script on a generated model
- renders the plain three.js, WebGPU/TSL (WebGL 2 fallback), R3F, and R3F-on-WebGPU examples in headless Chromium
- fails if three.js logs any warning or error

```bash
cd tests
npm install
npx playwright install chromium     # or: export CHROMIUM_PATH=/path/to/chromium
npm test
```

One warning is allowed: React Three Fiber 9.8 creates a `THREE.Clock` internally, so three r186 logs a Clock deprecation from inside R3F. It isn't from your code.

The WebGPU backend itself was not exercised here. Headless Chromium has no stable WebGPU device, so the WebGPU examples run on `WebGPURenderer`'s WebGL 2 fallback (`forceWebGL`). To see the real WebGPU path, run `npm run fixtures`, serve the `tests` folder (for example `npx serve .`), and open `/pages/webgpu.html` in a desktop Chrome, Edge or Safari.

### Updating to a newer three.js

When you move to r187 or later, bump the versions in `tests/package.json` and run `npm test`. New deprecation warnings show up as failures and tell you which skill lines to update. Deprecated three.js APIs carry a `@deprecated, rNNN` comment in `node_modules/three/src`.
