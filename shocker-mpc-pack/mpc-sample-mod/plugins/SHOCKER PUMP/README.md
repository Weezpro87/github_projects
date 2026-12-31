# SHOCKER PUMP

A tempo-synced pump/duck effect for Akai MPC standalone hardware, by Weez Pop —
the real substitute for sidechain compression on a device where true sidechain
is not possible (see "Why this exists" below), built as an official Knob FX
plugin.

## What it does

Ducks the gain, then recovers it on a shaped curve, in one of two modes:

- **Synced** — ducks on a beat-grid retrigger (choose the division: 1/64 up to
  2 bars), the classic "pumping" sound.
- **Follow** — self-sidechain: ducks off the plugin's *own* input transients
  (no external key signal needed) — tightens low end right after every hit.

4 recovery curve shapes (Classic, Pluck, Smooth, Stab) and 3 built-in presets
(Classic Pump, Tight Glue, Transient Duck).

## The 6 knobs (3 normal + 3 under SHIFT)

| | Normal | SHIFT |
|---|---|---|
| Knob 1 | **Division** — 1/64 to 2 bars (Synced mode) | **Attack** — 1–200 ms, duck-in time |
| Knob 2 | **Depth** — 0–100%, how deep the duck goes | **Release** — 20–1000 ms, recovery time |
| Knob 3 | **Curve** — Classic/Pluck/Smooth/Stab | **Mode** — Synced / Follow |

## Why this exists

MPC Sample effect plugins are fixed to one stereo input and one stereo output
(confirmed from the official SDK's plugin-info fields — there is no separate
sidechain bus an effect can be keyed from). So a real keyed sidechain
compressor is not possible on this device, in this mod or any other. The
practical substitute every producer actually reaches for on closed
effect-chain gear is a tempo-synced pump (the LFOTool/Kickstart approach) —
that's Synced mode here. Follow mode goes one step further: it ducks off the
plugin's own transients, which gets most of the "glue" feel of sidechain
compression with no key input at all. This directly answers the "no
sidechain compression" item in the real MPC Sample owner wishlist research
behind this whole pack — as a plugin that actually works within what the
hardware allows, not a promise it can't keep.

## Verification status

Built and validated with `tools/build.py` (native + arm32 + arm64, 0 errors)
and tested with the SDK's own VST2 host simulator (`host_sim`): **20/20
checks passed, 0 warnings, across 5 different random seeds, plus one extra
run with the transport not playing** (120 checks total — load sequence,
block-size changes, a 200-call random parameter sweep that exercises both
modes and all 4 curves, state save/restore, in-place processing, silence,
NaN/Inf/clipping/denormal checks, timing). Not yet run on physical or
emulated hardware.

## Install

1. MPC Sample: **MIDI Config** → **Dev Enhancements (Beta)** → turn on **Dev
   Enhancements (Beta)** and **Custom Plug-In Support**.
2. Connect via USB-C, enter **SD Card Access** mode from the **Project**
   screen.
3. Copy `build/Weez Pop - VST - SHOCKER PUMP/` into a folder named exactly
   `VST2 Plugins` at the SD card's root.
4. Eject on the computer, exit SD Card Access mode on the MPC.
5. Add it as an insert or Input FX — look for **SHOCKER PUMP** in FX Select.

## Build it yourself

```
python tools/build.py "plugins/SHOCKER PUMP"     # from the SDK root
python tools/package.py "plugins/SHOCKER PUMP"   # -> dist/shocker-pump-1.0.0-mpc.zip
```

## Project layout

- `plugin.json` — manifest and the knob/SHIFT-knob mapping.
- `src/SHOCKERPUMP.cpp` — the DSP and parameters.
- `ui.json` — on-screen layout for MPCs with a plugin screen (ignored by the
  MPC Sample, which only exposes the 6 knob parameters).
- `build/` — the deployable folder and the native test build used by
  `host_sim`.
- `dist/` — the shareable zip.
