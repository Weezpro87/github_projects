# SHOCKER STUTTER

A tempo-synced buffer-repeat / glitch effect for Akai MPC standalone hardware, by
Weez Pop — a Trap/Drill production staple that isn't in the MPC Sample's stock
effect set, built as a real official Knob FX plugin.

## What it does

Each cycle (Division × Repeats, locked to the host tempo) splits into equal
slots. The first slot passes audio through untouched while recording it; every
slot after that replays the recording instead of fresh input — the classic
stutter sound — with an optional per-repeat fade (Decay), reverse, and a short
crossfade at each slot boundary (Smooth) to keep it click-free.

3 built-in presets: **Trap Chop** (tight 16th-note chop), **Drill Glitch**
(1/8 with more repeats and reverse), **Subtle Roll** (gentler, lower mix).

## The 6 knobs (3 normal + 3 under SHIFT)

| | Normal | SHIFT |
|---|---|---|
| Knob 1 | **Division** — the note length of each repeat slot | **Smooth** — crossfade at each slot boundary |
| Knob 2 | **Repeats** — how many slots per cycle (1–8) | **Decay** — how much each repeat fades |
| Knob 3 | **Mix** — dry/wet | **Reverse** — play captured slots backward |

## Why this exists

A buffer-repeat/stutter effect is a staple of modern hip-hop/trap and drill
production. It's absent from the MPC Sample's stock effects, and not something
community OS mods for this device provide either — this fills that gap
directly, tied to the same genres as the rest of the Shocker kit.

## Verification status

Built and validated with `tools/build.py` (native + arm32 + arm64, 0 errors) and
tested with the SDK's own VST2 host simulator (`host_sim`, transport playing at
120 BPM): **20/20 checks passed, 0 warnings, across 5 different random seeds**
(100 checks total — load sequence, block-size changes, parameter sweep, state
save/restore, in-place processing, silence, NaN/Inf/clipping/denormal checks,
timing). Not yet run on physical or emulated hardware.

## Install

1. MPC Sample: **MIDI Config** → **Dev Enhancements (Beta)** → turn on **Dev
   Enhancements (Beta)** and **Custom Plug-In Support**.
2. Connect via USB-C, enter **SD Card Access** mode from the **Project** screen.
3. Copy `build/Weez Pop - VST - SHOCKER STUTTER/` into a folder named exactly
   `VST2 Plugins` at the SD card's root.
4. Eject on the computer, exit SD Card Access mode on the MPC.
5. Add it as an insert or Input FX — look for **SHOCKER STUTTER** in FX Select.

## Build it yourself

```
python tools/build.py "plugins/SHOCKER STUTTER"     # from the SDK root
python tools/package.py "plugins/SHOCKER STUTTER"   # -> dist/shocker-stutter-1.0.0-mpc.zip
```

## Project layout

- `plugin.json` — manifest and the knob/SHIFT-knob mapping.
- `src/SHOCKERSTUTTER.cpp` — the DSP and parameters.
- `ui.json` — on-screen layout for MPCs with a plugin screen (ignored by the MPC
  Sample, which only exposes the 6 knob parameters).
- `build/` — the deployable folder and the native test build used by `host_sim`.
- `dist/` — the shareable zip.
