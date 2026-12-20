# SHOCKER — Weez Pop · Akai MPC Sample Mod

Real, from-scratch additions for the Akai MPC Sample (AC50/AZ07), built on
verified community research and Akai's own official plugin SDK rather than
guesswork.

Three plugins, built with Akai's official MPC Plugin SDK — real sound-shaping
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
- A personalized "SHOCKER — WEEZ POP" boot splash (SD-card autorun, no SSH,
  no root shell needed).
- **[SHOCKER GOLD](theme/)** — an optional whole-screen gold/black theme for
  every stock screen. Ships **off**; see its README before turning it on.

## What's verified vs. not

| Piece | Status |
| --- | --- |
| **SHOCKER FX, SHOCKER MOD, SHOCKER STUTTER** (all 3 plugins) | **Built and tested, PASS.** Official SDK build + validator: 0 errors, each. The SDK's own VST2 host simulator (`host_sim`): 20/20 checks passed, 0 warnings, across 5 different random seeds **per plugin** (300 checks total across all 3) — load sequence, block-size changes, parameter sweep, state save/restore, in-place processing, NaN/Inf/clipping/denormal checks. See each plugin's own README. The shipped ARM32 and ARM64 files also pass `host_sim` under `qemu-arm` / `qemu-aarch64` (`tools/safe_test.py`, below). **Not yet run on the full MPC emulator or real hardware** — recommended next step: the QEMU emulator (below), then real hardware. |
| Splash image byte format (320×240, raw XRGB8888) | **Verified** — matches an independent reference decoder byte-for-byte. See `tools/verify_splash_format.py`. |
| `autorun.check` (the splash package's integrity hash) | **Verified** — computed with the documented formula (`sha256(autorun.json + autorun.sh + salt)`), cross-checked 400/400 times against an independent shell implementation. See `tools/stress_test_autorun_check.py`. |
| `autorun.json` | Written to the documented schema (`docs/CUSTOM_FIRMWARE.md` in the emulator project), silent (`askQuestion: false`). |
| Splash `autorun.sh`'s logic (stop app → write frame → wait → restart app) | Written from the same patterns proven elsewhere on this device (stopping/starting `ac50.service`, RAM-only, always restores stock via a trap). **Not yet run on physical or emulated hardware.** |
| **SHOCKER GOLD** whole-screen theme ([theme/](theme/)) | **Built and host-tested, PASS** (colour math 598 checks, display hook 58 checks, ARM64 library loads under `qemu-aarch64`, `autorun.sh` 27 checks under sh/dash/BusyBox). **Not yet run in the full emulator or on hardware. Ships off** (`shocker-theme/theme.conf`: `mode=off`). |

**Recommended next step before real hardware:** test this package in the free
QEMU-based emulator first — `python3 lab.py autorun PKG.zip` runs an SD
autorun package exactly as the real firmware would, with zero risk to your
actual unit. See "Testing in the emulator" below.

## Install — the plugins (SHOCKER FX, MOD, STUTTER)

Same steps for all three — install one or all of them side by side, each gets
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
   MOD** / **SHOCKER STUTTER** in the FX Select list.

Full details, the knob layout, and the DSP design for each are in that
plugin's own README (`plugins/SHOCKER FX/README.md`,
`plugins/SHOCKER MOD/README.md`, `plugins/SHOCKER STUTTER/README.md`).

## Install — SHOCKER splash — firmware 1.4.x (this is you — confirmed)

Firmware 1.4 has its own **official** Akai feature for this, simpler than
1.3.0.12's: no folder, no hash file, just a script at the card root.

1. On the MPC: **SHIFT + PAD 8** (MIDI Config) → turn on **Dev Enhancements
   (Beta)**. This is what makes the device look for and offer to run an
   autorun script at all on 1.4.x.
2. Copy everything in `fw1.4-root/` — `autorun.sh`, `shocker_splash.raw`
   and the `shocker-theme/` folder — straight onto the microSD card's
   **root** (not inside any folder). The theme folder ships turned off and
   does nothing until you change `shocker-theme/theme.conf`
   (see [theme/README.md](theme/README.md)).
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

## Safe test on your computer (run this after every change)

One command rebuilds the three plugins from `src/` and checks the whole
card, with nothing touching your MPC:

```
python3 tools/safe_test.py                 # Linux: everything
sh tools/safe_test_docker.sh               # Mac: everything, inside Docker
```

It ends with `Result: PASS` or `Result: FAIL` and lists what failed. It
takes about 3 minutes (the first run also downloads Akai's SDK and its
compiler into `.safe-test/`, which git ignores).

| Step | What it proves |
| --- | --- |
| **build** | Each plugin still builds from source with [Akai's MPC Plugin SDK](https://github.com/inmusic-software/mpc-plugin-builder-sdk) (pinned commit), for your computer, ARM32 and ARM64, and passes the SDK's validator. Built in a scratch copy: the committed `build/` folders are never touched. |
| **params** | The committed build has the same knobs as the source, so a code change that was never rebuilt gets caught. |
| **host-sim** | The SDK's MPC host simulator loads each plugin like the MPC does and checks the audio (NaN, clipping, denormals, state save/restore, block sizes), 5 random seeds each. |
| **elf** | The `.so` files that go on the card are the right chip type, have the plugin entry point and need glibc 2.31 or older. |
| **qemu** | The **exact ARM32 and ARM64 files on the card** run inside an ARM copy of the host simulator under `qemu-arm` / `qemu-aarch64`: the real device code on an emulated ARM chip, through the same checks. |
| **card** | Every copy on `SD_CARD_READY` matches its source (plugins, splash, theme library, `autorun.sh`), the theme library matches its `.sha256`, `autorun.check` hashes recompute, every `autorun.sh` parses under sh/dash/bash, and the theme **ships off**. |
| **splash** | The splash pixel format and `autorun.check` stress tests from `tools/`. |
| **theme** | SHOCKER GOLD's own tests, its ARM64 tests and the `LD_PRELOAD` smoke test under `qemu-aarch64`. |

Options: `--no-build` checks only what's committed (fast, no download),
`--verbose` shows every command's output, `--strict` turns a missing tool
into a failure instead of a skip. Linux needs `qemu-user`,
`g++-aarch64-linux-gnu`, `g++-arm-linux-gnueabihf`, `make`, `dash` and
`python3-pil`; on a Mac, Docker Desktop is enough (`brew install qemu`
doesn't include the ARM user-mode runners this needs).

GitHub runs the same thing with `--strict` on every push and pull request
that changes `shocker-mpc-pack/` (`.github/workflows/shocker-mpc-mod.yml`).

**What this can't catch:** it never boots Akai's firmware, so it can't
prove the MPC Sample's own plugin host, screen or `ac50.service` behave
the same way. That's the next step below.

## Testing in the emulator (recommended, do this first)

Everything for this now lives in [`../emulator/`](../emulator/README.md):
`shocker_lab.py` sets up the free QEMU-based
[virtual-mpc-sample](https://github.com/orrpunk-art/virtual-mpc-sample)
emulator on firmware 1.4.0.8 and runs the whole SHOCKER card in it
(splash, plugins, kits, and the theme in `off`, `measure` or `on`), then
collects the logs and a screenshot. You supply your own copy of Akai's
firmware file; it never goes in this repo.

```
cd ../emulator
python3 shocker_lab.py check
python3 shocker_lab.py setup
python3 shocker_lab.py run                  # then, in another window:
python3 shocker_lab.py test --theme measure
```

If it works cleanly in the emulator, that's real evidence (not a guess) that
it'll behave the same on your actual unit.

## The SHOCKER GOLD theme

The live whole-screen theme that used to be listed here as "next" is built:
see [`theme/README.md`](theme/README.md). It uses the shadow-copy method
another modder proved on real hardware (see Sources), keeps every failure
falling back to the stock screen, and ships turned off. Order of testing:
emulator `measure` → emulator `on` → hardware `measure` (watch it) →
hardware `on`.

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
