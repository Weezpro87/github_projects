# SHOCKER — MPC Kit Collection

Made for Weez. Four original drum kits built from scratch for Akai MPC —
**Trap**, **Boom Bap**, **Lo-Fi**, and **Drill** — every sound synthesized,
not sampled, so nothing here is cleared from anyone else's record. Each kit
has its own folder, its own pad map, and its own starter patterns, so you can
pick a genre the same way you'd pick a subfolder.

## What's in the box

```
SHOCKER/
  Shocker_Academy.html        <- open this in any browser, works fully offline
  Shocker_Logo.png
  kit_index.json
  Trap/        BoomBap/        LoFi/        Drill/
    Samples/<category>/*.WAV  — 12 one-shots per genre, stereo 44.1kHz/16-bit
    Programs/SHOCKER_<GENRE>.xpm
    SHOCKER_<GENRE>_PADMAP.png — printable cheat sheet, pads A1–A12
  Templates/<Genre>/*.json    — the starter patterns, as plain reusable files
```

## Put it on a microSD card

1. Format the card **FAT32** (or exFAT on newer firmware) — Akai standalone
   units expect one of these.
2. Copy the whole `SHOCKER` folder to the card's root (or into your MPC's
   Expansions location if that's how you organize things).
3. Insert the card into your MPC.

## Loading it

**MPC standalone (One / Live / X / Key, etc.):**
Browse → Locations → your SD card → `SHOCKER` → pick a genre folder →
`Programs` → load the `.xpm`.

**MPC Beats / MPC desktop software:**
Point the file browser at the same folder and load the program the same
way — or just drag a `.WAV` from a genre's `Samples` folder straight onto a
pad.

**If a `.xpm` won't load:** MPC's program file format shifts across firmware
versions, so treat it as a head start, not a guarantee — these were built
from the documented structure but weren't tested against your exact
firmware. The `.WAV` one-shots always work: open a genre's `Samples` folder,
drag each file onto a pad in order, and use that genre's `PADMAP.png` as
your reference layout (print it, or keep it on a second screen).

## Shocker Academy (the tutorial)

`Shocker_Academy.html` is a self-contained interactive guide — no internet
needed, everything (including audio previews) is embedded in the file. Open
it on any computer:

- Click any pad to preview the sound.
- Build a beat in the 16-step sequencer, or flip the **Beat Assistant**
  toggle on for a genre-appropriate starter pattern and a tip explaining why
  it works. Toggle it off for a blank grid once you don't need the
  training wheels.
- Switch genres with the tabs at the top — each one loads its own kit,
  tempo, and lessons.
- The **Learn** section covers what defines each genre's drum programming,
  why the kick/808 are mono but the claps/hats are widened, and how to
  customize the kit yourself.

## The starter patterns are real files too

Every pattern the Beat Assistant can load also exists as a plain JSON file
under `Templates/<Genre>/`, independent of the tutorial — reusable in your
own scripts or as a reference while programming the same pattern by hand in
MPC.

## Customizing / regenerating

This whole pack is code, not recordings. `build_pack.py` synthesizes every
drum from scratch (kick/snare/hat/808/perc/fx), and `build_academy.py` reads
the result and builds the tutorial. Change the numbers (decay time, pitch,
drive, swing feel) in `build_pack.py` and re-run both scripts to get a new
variation — or swap your own artwork in for `Shocker_Logo.png` and the
`PADMAP.png` files; they're plain images, not baked into any sample.

— Built for Weez.
