# SHOCKER GOLD — whole-screen gold/black theme

Turns every stock MPC Sample screen gold and black, to match the SHOCKER
look (the same `#C9A25A` gold as the plugin skins). Black stays black, white
text becomes pale gold, greys become shades of gold. Strong reds (record,
clip) stay red unless you turn that off.

![Stock vs SHOCKER GOLD](tools/theme_preview.png)

The preview above is made by running the theme's **own C code** on real
320×240 stock screens (`tools/make_theme_preview.py`), so it is exactly
what the theme does to each pixel.

## Status — read this first

| Piece | Status |
| --- | --- |
| Colour math (`src/shocker_color.c`) | **Tested on a computer, PASS.** 598 checks: black stays black, white → pale gold, every shade gold-toned, brightness order kept, contrast (white text 18.6:1, light grey 11.3:1, gold 8.8:1 — all above the 4.5:1 rule), reds kept, row padding untouched. Same tests also pass as ARM64 binaries under `qemu-aarch64`. |
| Screen hook (`src/shocker_theme.c`) | **Tested on a computer, PASS.** 58 checks against a fake display: shows a gold copy, never writes the app's own buffer, never redraws the buffer on screen, `measure` keeps stock, `off` does nothing, odd formats stay stock, and every failure (refused flip, unmappable buffer, no memory) falls back to the stock screen. |
| Device library (`dist/libshocker_theme.so`) | **Built for ARM64, loads, PASS.** Needs nothing newer than glibc 2.17. Loaded with `LD_PRELOAD` into a stand-in app under `qemu-aarch64`: it hooks libdrm and fails closed on a fake display. |
| `autorun.sh` (splash + theme) | **Tested on a computer, PASS.** 27 checks with a fake `systemctl`, under `sh`, `dash` and BusyBox: off by default, hash check, crash-loop rollback, dead-app rollback, `DISABLE_MODS`, Windows line endings in `theme.conf`. |
| Full MPC emulator (virtual-mpc-sample) | **NOT RUN YET.** Needs your firmware file and a Mac/PC run. See `../../emulator/README.md`. |
| Real MPC Sample | **NOT RUN YET.** Ships **off**. |

What's not known until the emulator/hardware run: whether firmware 1.4's
app draws through the `drmModeAddFB`/`drmModePageFlip` path the emulator
project mapped on 1.3.0.12, and whether 1.4's autorun runner lets a script
run ~20 seconds. If either is different, the theme simply does nothing (it
falls back to stock), and `shocker.log` on the card says why.

## How it works

The stock app draws each screen into a display buffer, then asks the
display to show it ("page flip"). The theme library rides along inside the
app (`LD_PRELOAD`) and catches that request: it copies the frame into a
buffer of its own, recolours the copy, and shows the copy instead. This is
the "shadow copy" method the community guide documents as working on real
hardware for its own themes (see Sources). Recolouring one frame takes well
under a millisecond, and the app only redraws when the screen changes.

The app's own buffers are never written, so its partial redraws stay
correct. Nothing is written to the MPC's storage: the library is copied to
RAM (`/run`) at boot, and a power-off wipes it.

## Install on the card (firmware 1.4.x)

It's already in `SD_CARD_READY/` — the card-root files are:

```
autorun.sh                         splash + theme starter (replaces the old one)
shocker_splash.raw                 boot splash picture
shocker-theme/theme.conf           settings — the only file you edit
shocker-theme/libshocker_theme.so  the theme
shocker-theme/libshocker_theme.so.sha256
```

1. Copy those to the card root (Dev Enhancements on, same as the splash).
2. Open `shocker-theme/theme.conf` in TextEdit and change `mode=off`:
   - **first boot: `mode=measure`** — the theme runs but the screen stays
     stock. Afterwards, `shocker.log` on the card shows the frame timing.
   - **then: `mode=on`** — gold.
3. Power on, say yes to the autorun prompt, and **watch it**. You'll see the
   splash, then the app. With `mode=on` the screen comes up gold.

To go back to stock: set `mode=off`, or drop an empty `DISABLE_MODS` file
on the card root, or just pull the card and power on.

**Automatic safety net:** for 15 seconds after the app starts, `autorun.sh`
watches it. If the app isn't running, or had to restart, the theme is
removed and the app restarted stock for the rest of that power-on, and
`shocker.log` says so.

## Build and test it yourself

```
make all       # host tests + ARM64 library + ARM64 tests under qemu-aarch64 + preload smoke
make dist      # same, then copy the library to dist/ with its SHA-256
make sdcard    # dist + copy theme and autorun.sh into SD_CARD_READY/ and fw1.4-root/
make preview   # regenerate tools/theme_preview.png
```

Needs `gcc`, `make`, Python 3 with Pillow, and for the ARM parts
`aarch64-linux-gnu-gcc` and `qemu-aarch64` (Debian/Ubuntu:
`gcc-aarch64-linux-gnu qemu-user`). On a Mac, the emulator's own Docker
image has the cross compiler:

```
docker run --rm -v "$PWD":/w -w /w mpclab-tools make device CROSS=aarch64-linux-gnu-
```

Change `theme.conf` freely: `autorun.sh`'s hash check covers the library
only. If you rebuild the library, run `make sdcard` so the `.sha256` matches.

## Sources

- [Daniel-Hillman/mpc-sample-agent-mod-guide](https://github.com/Daniel-Hillman/mpc-sample-agent-mod-guide),
  `docs/techniques/03-colours.md` — the shadow-copy method, the measured
  320×240 display and ~0.19 ms frame cost, and the safety checklist
  (measure first, short supervised windows, fail to stock).
- [orrpunk-art/virtual-mpc-sample](https://github.com/orrpunk-art/virtual-mpc-sample)
  (MIT) — `docs/MPC_SAMPLE_VIRTUAL_LAB_ARCHITECTURE.md` documents the stock
  app's display path (libdrm KMS dumb buffers, `drmModeAddFB`,
  `drmModeSetCrtc`, `drmModePageFlip`); `docs/CUSTOM_FIRMWARE.md` the
  `/run` drop-in pattern. The three stock screens in
  `tools/preview_inputs/` come from its `docs/img/`.

No code was copied from either project. See `../NOTICES.md`.
