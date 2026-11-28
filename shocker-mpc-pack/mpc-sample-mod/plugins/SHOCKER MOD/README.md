# SHOCKER MOD

An LFO-driven filter / tremolo / auto-pan effect for Akai MPC standalone hardware, by
Weez Pop — the basic modulation real MPC Sample owners have asked for (see "Why this
exists" below), built as an official Knob FX plugin.

## What it does

One LFO, three destinations, selectable live:

- **Filter** — the LFO sweeps a resonant lowpass (auto-wah / auto-filter).
- **Tremolo** — the LFO modulates amplitude.
- **Pan** — the LFO auto-pans across the stereo field.

5 LFO shapes (Sine, Triangle, Saw, Square, Sample & Hold), a Width control that
offsets the right channel's phase for stereo motion (Filter/Tremolo), and 3
built-in presets (Auto-Filter, Tremolo, Auto-Pan).

## The 6 knobs (3 normal + 3 under SHIFT)

| | Normal | SHIFT |
|---|---|---|
| Knob 1 | **Rate** — 0.05–15 Hz | **Shape** — Sine/Triangle/Saw/Square/S&H |
| Knob 2 | **Depth** — how strongly it modulates | **Mix** — dry/wet |
| Knob 3 | **Target** — Filter / Tremolo / Pan | **Width** — stereo phase offset, 0–180° |

## Why this exists

Real MPC Sample owners, in forum threads and reviews, have specifically asked for
basic modulation (LFOs) — there is none in the stock effect set. This fills that
gap directly, as a real plugin rather than a workaround.

## Verification status

Built and validated with `tools/build.py` (native + arm32 + arm64, 0 errors) and
tested with the SDK's own VST2 host simulator (`host_sim`): **20/20 checks passed,
0 warnings, across 5 different random seeds** (100 checks total — load sequence,
block-size changes, parameter sweep, state save/restore, in-place processing,
silence, NaN/Inf/clipping/denormal checks, timing). Not yet run on physical or
emulated hardware.

## Install

1. MPC Sample: **MIDI Config** → **Dev Enhancements (Beta)** → turn on **Dev
   Enhancements (Beta)** and **Custom Plug-In Support**.
2. Connect via USB-C, enter **SD Card Access** mode from the **Project** screen.
3. Copy `build/Weez Pop - VST - SHOCKER MOD/` into a folder named exactly
   `VST2 Plugins` at the SD card's root.
4. Eject on the computer, exit SD Card Access mode on the MPC.
5. Add it as an insert or Input FX — look for **SHOCKER MOD** in FX Select.

## Build it yourself

```
python tools/build.py "plugins/SHOCKER MOD"     # from the SDK root
python tools/package.py "plugins/SHOCKER MOD"   # -> dist/shocker-mod-1.0.0-mpc.zip
```

## Project layout

- `plugin.json` — manifest and the knob/SHIFT-knob mapping.
- `src/SHOCKERMOD.cpp` — the DSP and parameters.
- `ui.json` — on-screen layout for MPCs with a plugin screen (ignored by the MPC
  Sample, which only exposes the 6 knob parameters).
- `build/` — the deployable folder and the native test build used by `host_sim`.
- `dist/` — the shareable zip.
