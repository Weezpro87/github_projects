SD CARD LAYOUT — HOW TO KEEP MULTIPLE MODS AND SWITCH BETWEEN THEM
====================================================================

The MPC Sample's stock firmware looks for a folder named exactly "autorun"
at the root of the SD card. Only one folder can have that exact name at a
time — so switching mods is just a rename, nothing more.

Keep every autorun-style mod in its own folder at the card root, named
"autorun-<mod name>" when it's parked (inactive). Whichever one you want
to run, rename it to exactly "autorun". If another one is already live,
rename that one back to "autorun-<its name>" first (you can't have two
folders both named "autorun" at once).

Card root layout:

  /
  |-- SHOCKER/                  <- the Shocker kit pack. Always here, always
  |                                browsable, regardless of which (if any)
  |                                autorun mod is active below. This is
  |                                content, not an autorun mod, so it never
  |                                competes for the "autorun" name.
  |
  |-- autorun-sampqol/          <- SampQOL OS, parked. Get the real contents
  |                                of this folder from the official release:
  |                                https://github.com/snarebes/SampQOL-OS/releases
  |                                (download the whole zip, don't piece it
  |                                together file by file — see note below).
  |
  |-- autorun-shocker-splash/   <- "SHOCKER — Weez Pop": a real, original
  |                                autorun mod (see mpc-sample-mod/ for its
  |                                source, docs and verification). Shows a
  |                                custom boot splash, then hands off to the
  |                                stock app automatically. SD-card only, no
  |                                SSH or computer needed to use it.
  |
  |-- autorun/                  <- THE LIVE ONE. Whichever folder above is
  |                                currently renamed to exactly this is what
  |                                runs on next boot. Empty/absent = stock
  |                                firmware only.
  |
  |-- mpcqol.conf                <- SampQOL's own settings file. Leave this
                                   at the card ROOT (not inside any autorun
                                   folder) so your settings survive when you
                                   update or swap SampQOL's folder.

TO SWITCH:
  1. If "autorun" currently exists, rename it back to "autorun-<name>"
     (whatever it was before).
  2. Rename the mod you want ("autorun-sampqol", etc.) to exactly "autorun".
  3. Power cycle the MPC Sample.

ADDING A FUTURE MOD:
  Drop its folder in as "autorun-<name>" next to the others. Same rename
  trick applies — no other setup needed.

CARD REQUIREMENTS (confirmed, not guessed — from verified device research):
  - The card must be formatted exFAT.
  - The card must already have an "MPC-Sample" folder on it — meaning the
    MPC itself has to have read/used this card at least once BEFORE you add
    any autorun folder. If your card has never been in the MPC, insert it
    with no autorun folder first, let the MPC see it, then add the mod.
  - Only one folder on the whole card may be named "autorun" at once.
  This directly explains an earlier "card doesn't show up at all" problem:
  it's very likely the card hadn't been initialized by the MPC yet.

HONESTY NOTE ON "autorun-shocker-splash":
  SampQOL's own autorun.json/autorun.check files are still not something
  I've reproduced — that part of SampQOL's internals stays unconfirmed, and
  this mod doesn't depend on them at all. It uses a different, independently
  verified approach: a splash image whose exact byte format was cross-checked
  against another project's independent decoder (see mpc-sample-mod/tools/
  verify_splash_format.py — it passes), and an autorun.sh built from safety
  patterns documented and used elsewhere on this exact device. The one piece
  that's genuinely untested is a physical first boot — watch it the first
  time, per mpc-sample-mod/README.md.
