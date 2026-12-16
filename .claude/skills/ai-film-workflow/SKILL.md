---
name: ai-film-workflow
description: The end-to-end workflow for making a scene with AI video models (Seedance, Kling, Veo, Runway, Higgsfield and similar) so characters, sets and camera moves stay consistent: references and an anchor, a shot map per shot, blocking, Blender previz, a 2-second context shot, the structured shot prompt, generation, a slop check, trimming and editing. Use when planning or producing an AI music video, short film, scene, trailer or promo with more than one shot, or when the person asks how to keep AI shots consistent or controllable.
---

# AI film workflow

Run these steps in order for each scene. Steps 3 to 5 are for shots that need them; a simple shot can go from step 2 straight to step 6.

## 1. References and anchor (once per scene)

- One clean reference image per character (face, body, costume), per set and per key prop. Tag each: `@Weez`, `@Studio`, `@MPC`.
- Choose the **anchor**: one distinctive object that never moves in the set (a red box, the jukebox, the MPC on the desk). Every shot's prompt names it, so the model rebuilds the same room each time.
- For props that must be exact, make a **prop ID sheet**: a single image of the props laid out and labelled.

## 2. Shot list

Write the scene as numbered shots. Each shot gets the four inputs the shot-prompt skill asks for, plus a note on how hard its camera move or blocking is:

```
Shot 2 · Model + length: Seedance 2.5, 10 s
         Who + where:    @Nisa at the @Jukebox in the @Bar
         What happens:   She slides a record in
         The line:       "It's an archive. A planet loses — its record ends up here." Quiet, unhurried
         Hard parts:     none (or: orbit → map; bartender placement → blocking / context shot)
```

Each shot ends where the next begins.

## 3. Shot map: hard camera moves (shot-map skill)

For orbits, moves around the set or any path the model gets wrong from text: describe the move in clock terms, fill in `shot.json`, draw `map.png` and check it. The map becomes a reference image for that shot.

## 4. Blocking

Decide who stands where before generating, relative to the set and the anchor: "behind the bar, facing her across it". Put it in the shot's `characters` in `shot.json` (it shows on the map) and in the prompt's Start line. If the model still puts people in the wrong place, make a first still of the shot with an image model in which everyone is in place, and start the video from that frame.

## 5. Previz: motion words cannot carry (blender-previz skill)

When a still map is not enough (complex moves, timing, several people moving), run the same `shot.json` through Blender for a grey blockout video, adjust it in Blender if needed, and give `previz.mp4` as the motion or camera reference.

## 6. Shot prompt (shot-prompt skill)

Write the seven-section prompt: References (including `@Map` or `@Previz` if used), Start (the blocking), Action, Line, Camera, Light, End state. If the blocking is hard, add the **2-second context shot**: the first 2 seconds are a wide, still establishing view of everyone in place, then a cut into the real shot.

## 7. Generate and review (slop-check skill)

Generate, then run the slop check on the take, bottom up: Level 1 Integrity (morphing, broken physics, size drift, missed contact), then Level 2 Logic (cause and effect, where the light comes from, continuity with the last shot), then Level 3 Cinema (blocking, acting, framing, light, generic AI look). Also check it against the plan: is everyone where the blocking says, does the camera follow the map, is the anchor there, does the end frame match the next shot's start? Fix only the lowest failing level, regenerate, and check again. Without level 1, directing doesn't matter.

## 8. Trim and edit

- Cut a context shot off: `.claude/skills/ai-film-workflow/scripts/trim_context.sh clip.mp4` (writes `clip_trimmed.mp4`; add a number of seconds as the third argument if it is not 2).
- Name clips `S01_shot03_take2.mp4` so they sort in order.
- Cut the scene in iMovie or Logic Pro (for music videos, lay the track first and cut to the beat), then grade so the shots match.

## Checklist per shot

- [ ] References tagged, anchor named
- [ ] Map drawn and checked (if the camera moves around the set)
- [ ] Blocking written relative to the anchor
- [ ] Previz rendered (if the motion is complex)
- [ ] Prompt timestamps add up to the clip length (plus 2 s for a context shot)
- [ ] Slop check passed: integrity, logic, cinema
- [ ] Context shot trimmed
- [ ] End frame matches the next shot's start
