---
name: shot-map
description: Draw a top-down shot map (clock face, location, anchor object, character blocking, dashed camera path) to give an AI video model as a reference image, so it follows a camera move that text prompts keep getting wrong. Use when a shot needs a specific camera path, orbit or move around a set, when characters must stand in particular places, or when the person mentions a map, floor plan, overhead plan, blocking diagram or camera path.
---

# Shot map

Video models are bad at following a camera move written in words and good at following a picture of it. Draw the move from above, then give that map to the model as a reference with the shot prompt. In the workshop this came from, one map got a camera path that 40 text-only tries could not.

## 1. Fill in a shot file

Ask for, or read from a location image the person gives, the set's shape and the one object that anchors it. Write a `shot.json`:

```json
{
  "title": "Shot 3 · Arena orbit",
  "location": {"name": "Round arena, tiered crowd", "shape": "circle", "size_m": 30},
  "anchor": {"name": "Zikki's box", "clock": 1.5, "dist": 0.55, "rotation": 25},
  "characters": [{"name": "Zikki", "clock": 1.5, "dist": 0.42, "facing": "center"}],
  "camera": {
    "direction": "ccw",
    "path": [{"clock": 5, "dist": 1.12}, {"clock": 3, "dist": 1.12}, {"clock": 1, "dist": 0.85}, {"clock": 11, "dist": 0.5}],
    "height": "low, about 1.5 m", "lens_mm": 24, "seconds": 8, "end_look": "the arena"
  },
  "context_shot": false
}
```

- **Positions** are a clock hour and a distance. 12 is the top of the map, 3 is right. Distance 0 is the centre, 1 is the edge of the set, above 1 is outside it (stands, walls).
- **Anchor**: one distinctive object that stays put in every shot (a red box, the jukebox, the MPC). It gives the model, and the viewer, a fixed point, so the set stays the same across shots. Name it in every prompt.
- **Characters**: where each person stands and which way they face (`"center"` or a clock hour). This is the blocking.
- **Camera path**: waypoints in order. `direction` is `cw` or `ccw` around the set. Between waypoints the path arcs around the centre.
- **shape** is `circle` or `rect`. `size_m` is the set's width in metres (used by blender-previz).

Turn a spoken move into waypoints: "starts at 5 o'clock, goes around the arena, behind the box, then looks into the arena" becomes 5 → 3 → 1 (behind the box at 1:30) → 11, counter-clockwise, ending inside and looking at the centre.

## 2. Draw it

```bash
python3 .claude/skills/shot-map/scripts/shot_map.py shot.json map.png
```

Needs Python 3 and Pillow (`pip install pillow`). Look at the map before using it: the start, the direction, and where the camera ends must match what the person described. A hand-drawn sketch on paper works too, photographed and used the same way.

## 3. Use it

Upload `map.png` to the video model as a reference image alongside the set and character references. In the shot prompt (see the shot-prompt skill) add a References line: `@Map is the top-down plan: the camera follows the dashed line from Camera start.` Keep the camera wording consistent with the map: start position, direction, end target.

For a motion reference instead of a still, run the same `shot.json` through the blender-previz skill.
