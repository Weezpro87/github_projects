# Test SHOCKER in the MPC Sample emulator first

Before anything goes on the real MPC's card, run it in
[virtual-mpc-sample](https://github.com/orrpunk-art/virtual-mpc-sample): a
free, open-source QEMU emulator of the MPC Sample made by a community
developer (not Akai). It boots Akai's own firmware, unchanged, and runs SD
card autoruns the same way the real unit does. Nothing here can touch your
real MPC.

`shocker_lab.py` wraps it so testing the SHOCKER card is a few commands.

> **Status:** these scripts are written against the emulator's docs and
> code (commit `f7087b9`, 2026-12-05), and the parts that don't need the
> emulator (`check`, `card`) are tested. The full run has **not** been done
> yet — it needs your firmware file and your Mac. Your first run is the
> first real test.

## One-time setup (Mac)

1. Install the tools:
   ```
   brew install qemu
   ```
   plus [Docker Desktop](https://www.docker.com/products/docker-desktop/)
   (only used to build the emulator). Python 3 and SSH are already on macOS.
2. From this folder:
   ```
   python3 shocker_lab.py check
   python3 shocker_lab.py setup
   ```
   `setup` clones the emulator to `~/virtual-mpc-sample` and stops to ask
   for the firmware.
3. **Firmware.** Your MPC runs 1.4.x, so use `MPCSAMPLE-1.4.0.8-update.img`.
   The emulator's README links Akai's updater manifest
   (`https://imb-web-az0x-updates.s3.amazonaws.com/mpc-sample/mpc-sample.version.json`),
   which lists the download. Save the file to
   `~/virtual-mpc-sample/firmware/1.4.0.8/MPCSAMPLE-1.4.0.8-update.img`.
   It is Akai's file, so it never goes in this repo.
4. Run `python3 shocker_lab.py setup` again. The first build takes about
   15 minutes (the kernel); after that it's quick.

## Each test session

Use **Terminal.app** (the emulator's docs measured timing problems when
QEMU is started from inside other apps).

```
python3 shocker_lab.py run
```

Open <http://127.0.0.1:8765/> — that's the virtual MPC. Click once for
sound. **First time only:** on the virtual MPC press SHIFT + PAD 8 (MIDI
Config) and turn on **Dev Enhancements (Beta)** and **Custom Plug-In
Support**, same as on the real one.

Then in a second Terminal window:

| What you want to test | Command |
| --- | --- |
| The card as it ships (splash, plugins, kits; theme off) | `python3 shocker_lab.py test` |
| Theme, safe step (runs, screen stays stock, logs timing) | `python3 shocker_lab.py test --theme measure` |
| Theme on (gold screen) | `python3 shocker_lab.py test --theme on` |
| Theme on, record red turned gold too | `python3 shocker_lab.py test --theme on --keep-red 0` |
| Look again at logs + take a screenshot | `python3 shocker_lab.py results` |
| Fast loop while changing theme code (skips the card) | `python3 shocker_lab.py quick-theme` / `--off` |

`test` builds a card zip from `../SD_CARD_READY` (in `out/`), powers the
virtual MPC off, puts the card in, powers on, presses **Yes** on the
autorun prompt, waits, then prints:

- the emulator's autorun runner lines (did the script run at all),
- whether the app is running and how many times it restarted,
- the theme drop-in and the theme's own log (`/run/shocker-theme/theme.log`),
- `shocker.log` from the card,
- a screenshot of the virtual screen into `out/`.

Also check by hand in the browser: the splash shows for ~3 s, the plugins
appear at the bottom of FX Select (SHOCKER FX / MOD / STUTTER), and the kits
load from SHOCKER > Trap etc.

## What counts as a pass

- `test`: splash seen, app running, `restarts: 0`, plugins listed.
- `test --theme measure`: same, plus `theme.log` has `frames=... avg=...ms`
  lines and **no** `turning theme OFF` line.
- `test --theme on`: the screenshot is gold, app running, `restarts: 0`,
  `shocker.log` says `app healthy after 15 s`.

If something fails, the log says which step. Send Claude the output of
`python3 shocker_lab.py results`.

Only after the emulator passes: real hardware, theme on `measure` first,
watching the first boot.

## Stop / reset

```
cd ~/virtual-mpc-sample
MPC_FIRMWARE=1.4.0.8 python3 lab.py stop     # saves and shuts down
MPC_FIRMWARE=1.4.0.8 python3 lab.py reset    # next start from a clean MPC
```

## Limits of the emulator

From its own docs: it uses QEMU's virtual display, MIDI and audio, not the
real hardware's kernel, USB audio or exact timing. A pass here is strong
evidence, not a guarantee — the real unit still gets a watched first boot.
