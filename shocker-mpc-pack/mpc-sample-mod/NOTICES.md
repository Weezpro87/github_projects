# Third-party notices

## plugins/SHOCKER FX/, plugins/SHOCKER MOD/, plugins/SHOCKER STUTTER/

All three built with Akai's official MPC Plugin SDK:
https://github.com/inmusic-software/mpc-plugin-builder-sdk (check that
repository's own LICENSE for its terms). The SDK's framework headers
(`framework/`) and build tooling are used as provided and not modified;
each plugin's `src/*.cpp`, `plugin.json` and `ui.json` are original work
written for that plugin.

## tools/splash_raw_reference.py

Unmodified copy of `scripts/splash_raw.py` from
https://github.com/orrpunk-art/virtual-mpc-sample, used only to cross-check
`tools/make_splash.py`'s output (see `tools/verify_splash_format.py`). Not
shipped to the SD card — development/verification use only.

License: MIT, copyright (c) 2026 orrpunk-art. Full text in
`tools/VIRTUAL_MPC_SAMPLE_LICENSE.txt`.

## autorun.json schema and the autorun.check formula

The `autorun.json` schema and the `autorun.check` formula
(`sha256(autorun.json + autorun.sh + salt)`, salt value included) are
documented in `docs/CUSTOM_FIRMWARE.md` of
https://github.com/orrpunk-art/virtual-mpc-sample (MIT). No code was copied;
`tools/make_autorun_check.py` and `code/splash/autorun.json` here are
original, written to that documented format.

## Patterns referenced (not copied) from Daniel-Hillman/mpc-sample-agent-mod-guide

`code/splash/autorun.sh`'s structure (stop the stock `ac50.service`, run a
RAM/device-local operation, always restart the stock service via a trap/
ExecStopPost-equivalent) follows the same approach documented in that
project's `code/device/run_in_ram.sh` and `code/device/restore_stock.sh`,
and its `docs/SAFETY.md`. No code from that repository is copied here;
this is an independent script written to the same proven pattern.

https://github.com/Daniel-Hillman/mpc-sample-agent-mod-guide — see that
repo's own LICENSE and LICENSE-DOCS.md for its terms.

## Everything else in this folder

Original work, written for this project: `tools/make_splash.py`,
`tools/build_splash_art.py`, `tools/verify_splash_format.py`,
`code/splash/autorun.sh`, `code/splash/shocker_splash.raw` (generated from
original artwork), and this file.

## theme/ (SHOCKER GOLD)

All code in `theme/src/`, `theme/tests/`, `theme/sdcard/` and
`theme/tools/make_theme_preview.py` is original. The method (shadow-copy the
stock app's frame, recolour the copy, flip the copy) follows the description
in `docs/techniques/03-colours.md` of
https://github.com/Daniel-Hillman/mpc-sample-agent-mod-guide; the stock app's
display calls are as documented in `docs/MPC_SAMPLE_VIRTUAL_LAB_ARCHITECTURE.md`
of https://github.com/orrpunk-art/virtual-mpc-sample. No code was copied.

`theme/tools/preview_inputs/screen-*.png` are unmodified copies of
`docs/img/screen-*.png` from https://github.com/orrpunk-art/virtual-mpc-sample
(MIT, copyright (c) 2026 orrpunk-art; full text in
`tools/VIRTUAL_MPC_SAMPLE_LICENSE.txt`). Used only to render
`theme/tools/theme_preview.png`; not shipped to the SD card.

## ../emulator/

`shocker_lab.py` is original; it drives the separately cloned
virtual-mpc-sample (MIT) through its own `lab.py` and `scripts/qmp.py`. No
emulator code or Akai firmware is included in this repo.
