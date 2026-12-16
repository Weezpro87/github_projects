---
name: shot-prompt
description: Turn a loose shot idea into a structured, timestamped prompt for a reference-based AI video model (Seedance, Kling, Veo, Runway, Luma and similar). Use when asked to write a video prompt, a shot prompt, a shot list, or prompts for a music video, film scene, promo or reel, especially when the request tags characters, sets or props with @names.
---

# Shot prompt

The person describes a shot in a sentence or two. You write the prompt the video model follows beat by beat. Write it in short, flat lines. A video model reads it as instructions, not as prose.

## First: the four things the request must give

Before writing, check that the request contains these four. They are all the person has to say; everything else (placement detail, camera, light, end state) is yours to add.

| Input | Example | If it is missing |
|---|---|---|
| **Model + length** | "Seedance 2.5, one shot, 10 seconds" | Ask which model. Default the length to that model's usual clip length and say so. |
| **Who + where** | "@Nisa at the @Jukebox in the @Bar" | Ask. Without tagged characters and a place, the model invents them and nothing stays consistent. |
| **What happens** | "She slides a record in" | Ask. One or two visible actions is enough. |
| **The line** | "It's an archive. A planet loses — its record ends up here." Quiet, unhurried | Optional. No line means no Line section. A line without a delivery note: pick a delivery that fits and say which. |

Ask only for what is missing, in one short message, then write the prompt. Name the model in your answer and fit the prompt to it: keep within its clip length, and use its own reference syntax if it differs from @tags.

When the person is new to this, show them the four as a fill-in card they can reuse:

```
Model + length: ______, one shot, __ seconds
Who + where:    @______ at the @______ in the @______
What happens:   ______
The line:       "______"  (delivery: ______)
```

## The seven sections, always in this order

```
References. @Name is <who>: face, body, costume and voice. @Set is the <place>. @Prop is the <object>.
Start. <Where everyone and everything is in the first frame.>
Action, 0:00–0:0X. <What happens, one visible beat per range.>
Line, 0:0X–0:0Y. <Delivery>: "<exact words>"
Camera. <Shot size>, <angle>, <lens> mm, <height>, <movement>.
Light. <Key source>, <colour temperature>, <atmosphere>.
End state. <The final frame: positions, expression, what the camera holds on.>
```

1. **References.** Bind every @tag in the request to what its reference image carries. A character's tag carries face, body, costume and voice. A set or prop tag carries only itself. A map (shot-map skill) or previz video (blender-previz skill) gets its own line saying what it controls: `@Map is the top-down plan: the camera follows the dashed line.` Never invent a tag the person did not give; describe untagged things in words.
2. **Start.** The blocking: where every subject and prop is in frame 1, relative to the set and to the anchor (the one fixed object, such as the jukebox or the red box). Say who is in front of or behind what ("behind the bar, facing her across it"), not just "in the bar". Models put people in the wrong place when the set is unusual; this line is what fixes it.
3. **Action.** Timestamped ranges in `M:SS.s` form. Each range holds actions a camera can see (turns, reads, slides, nods), not feelings. Ranges must not overlap with each other unless an action and a line genuinely happen together.
4. **Line.** Delivery first (quiet and unhurried, sharp, laughing), then the exact words in quotes, unchanged from the request. Allow about 2.5 words per second of speech plus breaths. If the words do not fit the time, say so and offer a longer shot or a cut line; do not silently trim them.
5. **Camera.** Shot size (extreme wide, wide, medium, medium close-up, close-up, extreme close-up), angle (frontal, three-quarter, profile, overhead, low, high), lens in mm (24 wide and dramatic, 35 natural, 50 intimate, 85 portrait compression), height (eye level, chest, floor) and one movement (static, slow drift in, push in, pull back, pan, orbit, handheld). One movement per shot.
6. **Light.** Where the light comes from, its colour and its mood: practical lamps, a window, golden hour, haze, film grain. Every light needs a source the audience could point to in the set (motivated light). Keep it consistent across shots of the same scene.
7. **End state.** The last frame, described like the Start. It lets the next shot begin exactly where this one ends.

## Context shot (for hard blocking)

When the model keeps putting people in the wrong place, or the set is unusual, spend the first 2 seconds on a wide establishing view that shows everyone in position, then cut to the shot you want:

```
Action, 0:00–0:02. Context: high wide shot of the whole <set>, everyone still in place: <blocking>.
Action, 0:02–0:0X. Cut to <the real shot>.
```

The first 2 seconds are not usable footage; they teach the model who sits where. Trim them afterwards with `.claude/skills/ai-film-workflow/scripts/trim_context.sh clip.mp4`. Add the 2 seconds to the clip length, and tell the person you did.

## Rules

- The total of the timestamps equals the requested shot length. Default to the model's usual clip length (5 or 10 seconds) when none is given, and say which you chose.
- Keep the person's words, tags and tone. Add only what the model needs: placement, timing, camera, light.
- Name the anchor in Start and End state of every shot in a scene, so the set stays the same.
- Avoid the looks that give AI away (see the slop-check skill): no neon signs or cyberpunk colourways, god rays, glossy plastic skin or everything glowing, unless the story asks for them. Ask for depth instead: a subject in the foreground, something behind, natural skin texture, a restrained filmic grade.
- One clear action per range, with real contact ("her fingers close on the sleeve"), so the model has less to morph.
- Write consequences through: if something breaks, spills or wounds, it stays that way in the later ranges and in End state.
- No camera jargon the request contradicts, no extra characters, no text on screen unless asked.
- Real people: only the person themself or characters they created. No celebrities, no famous characters, no logos or brands that are not theirs.

## Several shots (a shot list or a scene)

1. Number the shots and give each its own seven-section prompt.
2. Each shot's Start repeats the previous shot's End state, unless the cut is meant to jump.
3. Keep References and Light identical across shots in one scene so faces, sets and mood stay consistent.
4. Vary the Camera between shots (wide, then medium close-up, then insert) the way an editor would cut.

## Revising

When the person says what came out wrong, change only the section that caused it: timing goes in Action or Line, framing in Camera, mood in Light, drift between shots in Start and End state. Show the changed lines.

## Example

Request: "Write a 10-second shot. @Nisa stands at the @Jukebox in the @Bar. She slides a record in and says: 'It's an archive. A planet loses — its record ends up here.' Quiet, unhurried."

```
References. @Nisa is Nisa: face, body, costume and voice. @Bar is the bar. @Jukebox is the jukebox.
Start. Nisa stands at the jukebox by the bar wall, one record in her hands.
Action, 0:00–0:01.5. She turns the record, reads the label, slides it into the slot.
Line, 0:01.5–0:07. Quiet and unhurried: "It's an archive. A planet loses — its record ends up here."
Camera. Medium close-up, three-quarter, 50 mm, eye level, slow drift in.
Light. Warm amber glow from the jukebox, dim bar behind her, light haze.
End state. 0:07–0:10. She rests one hand on the jukebox and looks at the turning record; the camera holds.
```
