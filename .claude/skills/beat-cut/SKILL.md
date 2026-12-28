---
name: beat-cut
description: Edit AI-generated clips into a scene or music video cut to the beat: measure a reference film's cutting rhythm, plan coverage (wides, close-ups, inserts) and pace, then assemble a rough cut where every cut lands on a beat of the track, with optional cinema letterbox. Use when the person has generated clips to edit, wants a rough cut, a music video edit, a trailer cut, cuts on the beat, or asks how fast to cut or which shots to get.
---

# Beat cut

The finished short shown at the end of the workshop runs 86 seconds in 66 shots, 1.3 seconds a shot on average. It opens slower (about 2 seconds a shot), then settles around 1.1 seconds through the action. No generated clip is used whole: each one gives its best second or two. Cutting short also cuts away the frames where slop creeps in.

## 1. Learn the rhythm from a reference (optional)

Any film, trailer or music video whose pace you like:

```bash
python3 .claude/skills/beat-cut/scripts/cut_rhythm.py reference.mp4 --bpm 90
```

It lists every shot's length in seconds and in beats at your BPM, and the average shot length per quarter, so you can see the pace build. Flashes shorter than 0.4 s are merged. If it finds too few cuts (shots that look alike, such as previz), lower the sensitivity with `--threshold 0.1` or `0.05`.

At 90 BPM the workshop film is about 3 beats a shot in its first quarter and under 2 beats after that.

## 2. Plan coverage before generating

A scene that cuts well needs different shot sizes of the same moment. The workshop film rotates through:

- **Establishing wide**: the whole set, the light source in frame (the sun over the arena wall).
- **Hero shot**: the character backlit against the light, low angle.
- **Extreme close-ups**: eyes, lips, a wound: emotion and texture.
- **Inserts**: feet in the sand, a blade landing, a hand on a prop: they sell contact and cause and effect.
- **Action wides**: the full move, readable bodies.
- **Reaction close-ups** and a **closing two-shot**.

One palette and one light source across every shot (red dust, warm backlight) makes 66 separate generations feel like one film. Write the palette and the light into every shot's Light line.

For each story beat, generate at least a wide, a close-up and an insert. Generate 5-10 s clips and plan to use 1-3 s of each.

## 3. Pace it to the track

Pace with the music: hold longer shots (3-4 beats) in the intro and quiet parts, cut faster (1-2 beats) when the drums come in or the action peaks, and land the biggest moments on the downbeat of a bar. A pattern that works: wide 4 beats, close-up 2, insert 1, close-up 2, wide 4. Cut on movement: start the next shot in the middle of an action so the eye follows it across the cut.

## 4. Assemble the rough cut

Write `cut.json` next to the clips:

```json
{
  "bpm": 90, "music": "track.wav", "music_start": 0.0,
  "letterbox": 2.39, "width": 1920, "fps": 24,
  "clips": [
    {"file": "S01_shot01_take2.mp4", "in": 2.0, "beats": 4},
    {"file": "S01_shot03_take1.mp4", "in": 0.8, "beats": 2},
    {"file": "S01_shot02_take3.mp4", "in": 3.1, "beats": 1}
  ]
}
```

```bash
python3 .claude/skills/beat-cut/scripts/rough_cut.py cut.json rough.mp4
```

- `in` is where the shot starts inside the clip. Use 2.0 to skip a context shot, or pick the moment where the action is clean (check it with slop-check's `review_sheet.sh`).
- `beats` is how long the shot stays on screen. Every cut lands on a beat.
- `letterbox` frames the picture at 2.39:1 (or 2.0, 1.85) inside a 16:9 frame with black bars. Leave it out for full frame; use `"width": 1080` with no letterbox and vertical clips for Reels and TikTok only after cropping the clips to 9:16.
- `music_start` lines the cut up with a section of the track, such as the drop.
- It prints the timeline with every cut time and warns when a clip is too short for its beats (the last frame is held).

Then finish in iMovie or Logic Pro: fine-tune cuts, add sound design (whooshes, impacts on the inserts) and grade everything to the one palette.
