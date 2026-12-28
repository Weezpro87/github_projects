---
name: blender-previz
description: Build a grey previz blockout in Blender from a shot.json (set, anchor box, mannequin characters, animated camera) and render it to a reference video for an AI video model, so the generation copies the motion and placement instead of guessing from words. Use when asked for previz, a blockout, an animatic, a motion reference or reference video, or when a camera move or character placement is too complex to describe in a prompt.
---

# Blender previz

What words cannot describe, a video shows. A rough grey blockout with the right camera move and the right placement is a stronger input than any paragraph. Give the render to a video model that takes a reference video (motion or camera reference), then let the model paint the real look on top.

## Run it

It reads the same `shot.json` as the shot-map skill.

```bash
# With the Blender app (Mac: /Applications/Blender.app/Contents/MacOS/Blender)
blender --background --python .claude/skills/blender-previz/scripts/previz.py -- shot.json previz/

# Or with the bpy module (pip install bpy; it needs the Python version bpy is built for)
python3 .claude/skills/blender-previz/scripts/previz.py shot.json previz/
```

It writes:

- `previz/previz.blend`: the scene. Open it in Blender to move characters, change the camera path or swap a mannequin for a real model.
- `previz/previz.mp4`: the reference video, 960×540 at 24 fps. Needs `ffmpeg` on the PATH; without it the frames stay in `previz/frames/`.

What it builds: a floor and stepped tiers (round sets) or a floor (`rect`), a red box for the anchor, a blue mannequin for each character with a red nose showing which way they face, a sun, and a camera that follows the path while turning from the anchor towards `end_look`.

With `"context_shot": true` it starts with 2 seconds of a still, high, wide view of the whole set, then cuts into the move. That is the context-shot technique: the model learns who stands where, and you trim those 2 seconds off afterwards.

On a Mac or any machine with a graphics card it renders with Workbench in seconds. On a server without one it falls back to a CPU render, which is much slower. Set `PREVIZ_ENGINE=CYCLES` or `PREVIZ_ENGINE=WORKBENCH` to choose.

## Adjusting it in Blender

- Move a character: select the blue body, press G, then Z to lock height if needed.
- Re-time the move: in the Timeline, drag the camera's keyframes; the first one after the context shot is the cut.
- Lens: select the camera, Object Data Properties, Focal Length.
- Re-render: Render → Render Animation, or run the script again after editing `shot.json`.

## Using the output

Upload `previz.mp4` as the motion or camera reference and the character, set and anchor images as references. In the shot prompt, say what the reference is for: `@Previz is the camera move and the placement; match its framing and timing, replace the grey shapes with @Nisa, @Bar and @Jukebox.`

Prop ID sheets work the same way: a still of the real props laid out and labelled gives the model the exact objects to use.
