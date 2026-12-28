---
name: slop-check
description: Review an AI-generated video clip, frame or still image (including reference and start-frame images) for "slop" (whatever gives the generation away) in three levels fixed from the bottom up: 1 Integrity (morphing, broken physics, size drift, contact that doesn't happen), 2 Logic (cause and effect breaks), 3 Cinema (blocking, acting, framing, light, a generic AI look). Use when the person shares a generated clip or still and asks if it's good, why it looks fake or AI, what to fix, or whether to regenerate; also before approving a take in the ai-film-workflow.
---

# Slop check

Slop is whatever gives the generation away. It has depth, and you fix it from the bottom up: without level 1, directing doesn't matter. Never polish light or framing on a take that morphs.

## 1. Look at the take

For a clip, make a timestamped contact sheet and read it (and the clip's own frames around anything suspicious):

```bash
.claude/skills/slop-check/scripts/review_sheet.sh clip.mp4            # clip_review.png, 12 frames
.claude/skills/slop-check/scripts/review_sheet.sh clip.mp4 out.png 24 # more frames for fast action
```

For fast moments, pull single frames: `ffmpeg -ss 3.2 -i clip.mp4 -frames:v 1 f.png`. Compare against the shot's prompt, map and references when they exist.

For a still (a character reference, a start frame, a frame pulled from a clip), also run the measurable checks, then look at it yourself:

```bash
python3 .claude/skills/slop-check/scripts/image_tells.py still.png    # needs Pillow and numpy
```

It measures depth (real film frames score 30x and up; deep-focus AI frames 5-12x), neon colour and blown highlights. Treat its numbers as hints; the eye decides.

## 2. Check the three levels, in order

**Level 1 · Integrity: does it hold together physically?**
- Morphing: faces, hands, clothes or props change shape or identity between frames.
- Broken physics: one object passes through another; a jump that never lands or hangs in the air; liquids, cloth or hair that move wrong.
- Size drift: a person or prop grows or shrinks; the set's scale changes.
- Contact that doesn't happen: a hand closes near the record but not on it; feet slide or float; a punch lands on air.

**Level 2 · Logic: does cause lead to effect?**
- A hit leaves no trace; a spill, a wound or damage is forgotten a beat later.
- Light comes from nowhere: no source in the set explains it, or it changes direction between cuts.
- Objects or people appear, vanish or swap places; the anchor moves; continuity with the previous shot's end state breaks.

**Level 3 · Cinema: it's whole, but do you believe it?**
- Blocking: people stand where nobody would, too far apart to interact, facing nothing.
- Acting: dead eyes, a performance that doesn't match the line or its delivery note.
- Framing: centred and flat with no foreground or background, no depth, no reason for the lens.
- Light: unmotivated, flat or everywhere at once.
- A generic look, the AI tells: neon signs and cyberpunk colourways, god rays, glossy plastic skin, everything glowing, over-sharpened detail. These read as AI even in a high-quality image. A real-looking frame has motivated light, a subject in the foreground and something behind, and skin with texture; it looks like a still from a movie.

## Stills: what gives the image away

Check every reference and start-frame image before it goes into a video model, because the video inherits its look. Six tells:

| Tell | What it looks like | Fix |
|---|---|---|
| **Flat fill** | Light from nowhere: everything evenly lit, no shadow side, no source in the set | Name a motivated key light (a window, a practical lamp, the sun) and its side; ask for a shadow side |
| **Waxy skin** | Smooth, shiny skin; **no catchlight** in the eyes | Ask for natural skin texture, pores, a catchlight from the key light; avoid "flawless", "beautiful skin" |
| **Oversharpening** | Halos along edges, hair and lashes too crisp | Ask for a real lens, softer edges, slight film grain; don't upscale with heavy sharpening |
| **Mush** | Fine detail (crowds, hands, text, foliage) melts into noise | Fewer, larger background elements; push crowds out of focus on purpose; fix with a texture-preserving editor |
| **No depth** | Everything in focus, which is not how a real camera shoots | Name a lens and aperture (50 mm, f/1.8), a foreground and background, focus on the subject |
| **CG / game look** | Plastic, stock, neon, cyberpunk | Unless the piece is meant to look CG: real materials, restrained grade, a frame that could be from a film |

## Each image model leaves its own mark

Learn the mark of the model you use and prompt against it. From the workshop:

- **GPT Image**: crisp lashes and hair edges, contrast pushed up, a warm cast over the skin, detail that reads sharper than a real lens. Counter with softer edges, lower contrast, neutral skin tone, film grain.
- **Nano Banana**: flat, even light with no direction, rubbery cheeks, pores that repeat like a texture, a face that drifts toward a generic one. Counter with a directional key light and strong identity references; check the face against the reference every generation.
- The workshop's team generates stills with **Soul** (Higgsfield), which gives a cinematic image by default, and edits them with **Seedream**, which keeps textures intact through edits.

When a still shows a model's mark, fix it in the still before animating it. A clean start frame is the cheapest slop fix there is.

## 3. Report

Give a verdict per level, lowest failing level first, with timestamps:

```
Level 1 Integrity: FAIL. 0:03.8 her right hand merges with the record sleeve; 0:06 the jukebox shrinks.
Level 2 Logic: (not checked until level 1 passes)
Level 3 Cinema: (not checked until level 1 passes)
Verdict: regenerate.
```

If level 1 passes, check level 2; if level 2 passes, check level 3. Name what works too, briefly.

## 4. Fix from the bottom up

| Failing level | Fix |
|---|---|
| 1 Integrity | Regenerate, don't direct. Simplify the action (one action per range), shorten the clip, give a cleaner reference, use a previz (blender-previz) or start frame so the model doesn't invent motion. Trim around a short glitch if the rest is clean. |
| 2 Logic | Write the consequence into the prompt: the cause in Action, the result in the next range and in End state ("the glass stays cracked", "the cut on his cheek stays visible"). Name the light's source in Light. Carry the previous shot's end state into Start. |
| 3 Cinema | Direct it with shot-prompt: blocking relative to the anchor, a context shot, a lens and a reason for it, foreground and background layers, motivated practical light, a delivery note for the acting. Strip the AI tells from the prompt and the references: no neon or cyberpunk unless the story needs it, no god rays, ask for natural skin texture and a filmic, restrained grade. |

Change one level's fix at a time, regenerate, and check again from level 1.
