# SHOCKER FX

A 3-mode character effect for Akai MPC standalone hardware — **Dirty / Warm / Clean** —
built by Weez Pop with Akai's official MPC Plugin SDK, for the MPC Sample's Knob FX
(firmware 1.4+, Dev Enhancements → Custom Plug-In Support) and for the bigger MPC line
as a regular insert effect.

## What it does

One effect, three characters, switchable on the fly:

- **Dirty** — driven, asymmetric saturation with a bitcrush-style Texture control.
  Built for the Trap/Drill side of the Shocker kit — aggressive, in-your-face.
- **Warm** — tape-style soft saturation, a gentle lowpass, a slow amplitude wobble and
  a breath of noise. Built for the Boom Bap/Lo-Fi side — dusty, nostalgic.
- **Clean** — light saturation plus a high-frequency "exciter" sheen. Stays close to
  transparent even at high Drive — the gold/black luxury side of the brand.

## The 6 knobs (3 normal + 3 under SHIFT)

| | Normal | SHIFT |
|---|---|---|
| Knob 1 | **Drive** — how hard the character is pushed | **Mode** — Dirty / Warm / Clean |
| Knob 2 | **Tone** — darker ↔ brighter tilt | **Texture** — mode-dependent: grit (Dirty), wobble+hiss (Warm), sheen (Clean) |
| Knob 3 | **Mix** — dry/wet | **Output** — trim, ±12 dB |

Three built-in presets (Dirty / Warm / Clean) give a rock-solid starting point per
character; Drive/Tone/Texture/Output are still yours to tweak from there.

## Verification status

| Check | Result |
| --- | --- |
| `tools/build.py` (native + arm32 + arm64 cross-compile, `validate.py`) | **PASS** — 0 errors, 0 warnings. Knob/SHIFT-knob mapping confirmed against the built binary's actual parameter list. |
| `host_sim test` (the SDK's VST2 host simulator — load sequence, block-size changes, 200-call random parameter sweep, state save/restore, in-place processing, silence, NaN/Inf/clipping/denormal checks, CPU timing) | **PASS, 20/20, 0 warnings** across 5 different random seeds (1, 42, 1234, 7777, 99999) — 100 checks total, 0 failures. |
| Real MPC Sample hardware | **Not yet tested.** Recommended next step: the free QEMU-based emulator (`orrpunk-art/virtual-mpc-sample`) before real hardware — see `../../README.md` → "Testing in the emulator". |

host_sim simulates the MPC's own plugin-host behavior (exact load sequence, parameter
quirks, block-size changes) and checks real rendered audio for NaN/Inf, clipping and
denormals — it is a genuine functional test, not just a compile check. It cannot
measure the real ARM CPU's performance or catch anything specific to the physical
screen/panel, which is why real-hardware (or emulator) testing is still the
recommended next step.

## Install

1. On the MPC Sample: **MIDI Config** → **Dev Enhancements (Beta)** → turn on
   **Dev Enhancements (Beta)** and **Custom Plug-In Support**.
2. Connect via USB-C, enter **SD Card Access** mode from the **Project** screen.
3. Copy the whole `build/Weez Pop - VST - SHOCKER FX/` folder into a folder named
   exactly `VST2 Plugins` at the SD card's root (create it if it isn't there).
4. Eject on the computer, exit SD Card Access mode on the MPC.
5. Add it as an insert or Input FX — it's listed as **SHOCKER FX** at the bottom of
   the FX Select list.

## Build it yourself

```
python tools/build.py "plugins/SHOCKER FX"     # from the SDK root
python tools/package.py "plugins/SHOCKER FX"   # -> dist/shocker-fx-1.0.0-mpc.zip
```

## Project layout

- `plugin.json` — manifest: name, manufacturer, uid, and the knob/SHIFT-knob mapping.
- `src/SHOCKERFX.cpp` — the DSP and parameters.
- `ui.json` — the on-screen layout for MPCs that have a plugin screen (ignored by the
  MPC Sample, which only exposes the 6 knob parameters).
- `build/` — the deployable `Weez Pop - VST - SHOCKER FX/` folder (what goes in
  `VST2 Plugins`) and the native test build used by `host_sim`.
- `dist/` — the shareable zip from `package.py`.
