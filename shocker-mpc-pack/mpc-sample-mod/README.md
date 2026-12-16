# SHOCKER — Weez Pop · Akai MPC Sample Mod

Real, from-scratch additions for the Akai MPC Sample (AC50/AZ07), built on
verified community research and Akai's own official plugin SDK rather than
guesswork.

Four plugins, built with Akai's official MPC Plugin SDK — real sound-shaping
tools for daily production, not cosmetics — plus a personalized boot splash:

- **[SHOCKER FX](plugins/SHOCKER%20FX/)** — a 3-mode character effect (Dirty /
  Warm / Clean).
- **[SHOCKER MOD](plugins/SHOCKER%20MOD/)** — an LFO-driven filter / tremolo /
  auto-pan effect. Grounded in real research: MPC Sample owners, in forum
  threads and reviews, specifically ask for basic modulation (LFOs) — the
  stock effects have none.
- **[SHOCKER STUTTER](plugins/SHOCKER%20STUTTER/)** — a tempo-synced
  buffer-repeat/glitch effect. A Trap/Drill production staple that's in
  neither the stock effects nor other community mods for this device.
- **[SHOCKER PUMP](plugins/SHOCKER%20PUMP/)** — a tempo-synced pump/duck
  effect, with a self-sidechain "Follow" mode. Real sidechain compression
  isn't possible on this device's single-bus effect slots (confirmed from
  the SDK itself) — this is the actual substitute, not a broken promise.
- A personalized "SHOCKER — WEEZ POP" boot splash (SD-card autorun, no SSH,
  no root shell needed).

## What's verified vs. not

| Piece | Status |
| --- | --- |
| **SHOCKER FX, SHOCKER MOD, SHOCKER STUTTER, SHOCKER PUMP** (all 4 plugins) | **Built and tested, PASS.** Official SDK build + validator: 0 errors, each. The SDK's own VST2 host simulator (`host_sim`): 20/20 checks passed, 0 warnings, across 5+ random seeds **per plugin** (420 checks total across all 4) — load sequence, block-size changes, parameter sweep, state save/restore, in-place processing, NaN/Inf/clipping/denormal checks. See each plugin's own README. **Not yet run on physical or emulated hardware** — recommended next step: the QEMU emulator (below), then real hardware. |
| Splash image byte format (320×240, raw XRGB8888) | **Verified** — matches an independent reference decoder byte-for-byte. See `tools/verify_splash_format.py`. |
| `autorun.check` (the splash package's integrity hash) | **Verified** — computed with the documented formula (`sha256(autorun.json + autorun.sh + salt)`), cross-checked 400/400 times against an independent shell implementation. See `tools/stress_test_autorun_check.py`. |
| `autorun.json` | Written to the documented schema (`docs/CUSTOM_FIRMWARE.md` in the emulator project), silent (`askQuestion: false`). |
| Splash `autorun.sh`'s logic (stop app → write frame → wait → restart app) | Written from the same patterns proven elsewhere on this device (stopping/starting `ac50.service`, RAM-only, always restores stock via a trap). **Not yet run on physical or emulated hardware.** |
| Live per-frame screen theming (recoloring the whole UI, not just a splash) | **Not attempted here.** The community guide this is built on shipped it, but only after supervised on-device testing this project deliberately isn't doing. See "What's next" below. |

**Recommended next step before real hardware:** test this package in the free
QEMU-based emulator first — `python3 lab.py autorun PKG.zip` runs an SD
autorun package exactly as the real firmware would, with zero risk to your
actual unit. See "Testing in the emulator" below.

## Install — the plugins (SHOCKER FX, MOD, STUTTER, PUMP)

Same steps for all four — install one or all of them side by side, each gets
its own folder under `VST2 Plugins`:

1. On the MPC Sample: **MIDI Config** → **Dev Enhancements (Beta)** section →
   turn on **Dev Enhancements (Beta)**, then **Custom Plug-In Support**.
2. Connect via USB-C, and from the **Project** screen enter **SD Card
   Access** mode — the card mounts as a drive on your computer.
3. Copy `plugins/<Name>/build/Weez Pop - VST - <Name>/` onto the SD card
   into a folder named exactly `VST2 Plugins` at the card's root (create it
   if it's not there; copy each plugin's folder into it).
4. Eject the card on the computer first, then exit SD Card Access mode on
   the MPC.
5. Add one as an insert or Input FX — look for **SHOCKER FX** / **SHOCKER
   MOD** / **SHOCKER STUTTER** / **SHOCKER PUMP** in the FX Select list.

Full details, the knob layout, and the DSP design for each are in that
plugin's own README (`plugins/SHOCKER FX/README.md`,
`plugins/SHOCKER MOD/README.md`, `plugins/SHOCKER STUTTER/README.md`,
`plugins/SHOCKER PUMP/README.md`).

## Install — SHOCKER splash — firmware 1.4.x (this is you — confirmed)

Firmware 1.4 has its own **official** Akai feature for this, simpler than
1.3.0.12's: no folder, no hash file, just a script at the card root.

1. On the MPC: **SHIFT + PAD 8** (MIDI Config) → turn on **Dev Enhancements
   (Beta)**. This is what makes the device look for and offer to run an
   autorun script at all on 1.4.x.
2. Copy both files from `fw1.4-root/` — `autorun.sh` and
   `shocker_splash.raw` — straight onto the microSD card's **root** (not
   inside any folder).
3. Insert the card, power cycle. The firmware should prompt you to confirm
   running it (per Akai's own Dev Enhancements flow).
4. Watch the first boot — see "Watch the first boot" below.

To remove: delete `autorun.sh` from the card root, or turn Dev Enhancements
back off.

## Install — SHOCKER splash — firmware 1.3.0.12 (not your device, kept for reference)

1. Copy the `code/splash/` folder onto your microSD card's root, and rename
   it to exactly `autorun` (see `../MODS_README.txt` at the repo root for
   how this coexists with other mods like SampQOL — only one folder can be
   named `autorun` at a time).
2. Power cycle the MPC Sample with the card in.
3. **Watch the first boot.** You should see the SHOCKER splash for about
   3 seconds, then the stock app starts normally. If anything looks wrong
   (stuck screen, no sound after boot), remove the SD card and power on
   again — that always returns the unit to stock, untouched.
4. If it works, it'll do the same thing on every boot from then on.

To turn it off: rename `autorun` back to something else (e.g.
`autorun-shocker-splash`), or drop an empty file named `DISABLE_MODS` at
the card's top level.

## Why it's built this way

Every unsafe thing a boot-time mod could do is something this one
deliberately avoids:

- **No writes to protected storage.** The only device file touched is the
  live framebuffer (`/dev/fb0`), and only for a few seconds. Nothing here
  touches the root filesystem, the boot partitions, or `/factory` — those
  are signed/verified on this device, and a mistake there can stop it
  booting. This mod never goes near them.
- **Sequential, not concurrent.** The stock app is stopped *before* the
  splash is drawn, and restarted *after* — this mod never fights the stock
  app for the screen while it's running, which is where a community
  project researching this device actually got a freeze during
  development (see Sources).
- **Guaranteed restore.** A shell `trap` restarts the stock app no matter
  how the script ends — normal completion, a failed write, or a kill
  signal.

## Testing in the emulator (recommended, do this first)

[orrpunk-art/virtual-mpc-sample](https://github.com/orrpunk-art/virtual-mpc-sample)
is a free, open-source, QEMU-based emulator of the real MPC Sample, built by
a third-party community project (not Akai). It runs the stock firmware
unmodified and can load an SD autorun package exactly the way a real unit
would — zero risk to your actual hardware.

1. Install QEMU 9+, Docker, Python 3.9+, and an SSH client on a computer.
2. Clone it: `git clone https://github.com/orrpunk-art/virtual-mpc-sample`
3. Get your own copy of `MPCSAMPLE-1.3.0.12-update.img` from Akai's own MPC
   Sample firmware downloads, and put it at
   `firmware/Firmware/MPCSAMPLE-1.3.0.12-update.img` inside the cloned repo
   (the project's README explains exactly where this comes from — it is
   never included in the repo itself, and isn't included here either).
4. Build and run it:
   ```
   python3 lab.py build
   python3 lab.py run
   ```
5. Zip this mod's `autorun-shocker-splash/` folder, then:
   ```
   python3 lab.py autorun shocker-splash.zip --yes
   ```
   Open http://127.0.0.1:8765/ to watch it happen in the browser.

If it works cleanly in the emulator, that's real evidence (not a guess) that
it'll behave the same on your actual unit.

## What's next (needs supervised testing, not done yet)

A live, whole-screen color theme (matching Shocker's gold/black look,
applied to every stock screen, not just a splash) has been **proven
possible** by another modder on real hardware — see Sources — using a
shadow-copy-the-frame-and-recolor technique. It needs short, supervised
test sessions on the actual unit to verify timing and screen-ownership
safety, which this project is intentionally not doing right now. If that
changes, `docs/` has the safety protocol to follow, and the color-math
side of it (which doesn't need the device at all) can be built and fully
host-tested in advance.

## Sources

This mod is built using patterns and tools documented by:

- [Daniel-Hillman/mpc-sample-agent-mod-guide](https://github.com/Daniel-Hillman/mpc-sample-agent-mod-guide) —
  the safety rules, device findings, and the "stop app / run in RAM / restart
  app" pattern this mod's `autorun.sh` follows.
- [orrpunk-art/virtual-mpc-sample](https://github.com/orrpunk-art/virtual-mpc-sample) —
  `tools/splash_raw_reference.py` here is a copy of its MIT-licensed
  `scripts/splash_raw.py`, used to confirm this mod's splash converter
  produces the exact right byte format.

Neither project is copied wholesale; see `NOTICES.md` for exact file-level
credit. This mod contains no Akai firmware, boot images, or keys, and isn't
affiliated with or endorsed by Akai Professional / inMusic Brands.
