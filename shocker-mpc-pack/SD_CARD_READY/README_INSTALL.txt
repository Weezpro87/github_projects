SHOCKER — READY FOR YOUR MICRO SD CARD (MPC Sample, firmware 1.4.x)
=====================================================================

This folder's contents go STRAIGHT onto your microSD card's root — don't
rename or nest this folder itself, copy what's INSIDE it.

WHAT'S IN HERE
--------------
VST2 Plugins/            <- the 4 Shocker plugins, pre-built and ready
  Weez Pop - VST - SHOCKER FX/        3-mode character effect (Dirty/Warm/Clean)
  Weez Pop - VST - SHOCKER MOD/       LFO filter / tremolo / auto-pan
  Weez Pop - VST - SHOCKER STUTTER/   tempo-synced buffer-repeat / glitch
  Weez Pop - VST - SHOCKER PUMP/      tempo-synced pump/duck (+ self-sidechain)

autorun.sh                <- shows the "SHOCKER — WEEZ POP" boot splash,
shocker_splash.raw            then hands off to the stock app automatically

SHOCKER/                  <- the sample/kit pack (Trap, Boom Bap, Lo-Fi,
                              Drill) + Shocker_Academy.html tutorial

ONE-TIME SETUP ON THE MPC (do this before anything shows up)
-------------------------------------------------------------
1. MIDI Config (hold SHIFT + press PAD 8) → find "Dev Enhancements (Beta)".
2. Turn ON "Dev Enhancements (Beta)".
3. Turn ON "Custom Plug-In Support" (this is what makes the MPC actually
   look inside VST2 Plugins and list what it finds).

COPY IT TO THE CARD
--------------------
1. Format the microSD card exFAT if it isn't already.
2. Insert it into the MPC with NO Shocker files on it yet, power on, and
   let the MPC read/initialize the card once (confirms it works and that
   the MPC has written its own folder structure to it first).
3. Power off, take the card out, put it in your computer.
4. Copy everything INSIDE this SD_CARD_READY folder to the card's root —
   you should end up with VST2 Plugins, autorun.sh, shocker_splash.raw and
   SHOCKER all sitting directly at the top level of the card, not inside
   another folder.
5. Eject properly, insert into the MPC, power on.

WHAT HAPPENS ON FIRST BOOT
---------------------------
- The SHOCKER splash should show for about 3 seconds, then the stock app
  starts normally. (This is the one piece that hasn't been tested on real
  hardware yet — watch this first boot. If anything looks wrong, pull the
  card and power on without it: that's always safe and changes nothing.)
- The 4 plugins don't need the splash or autorun to work — once Custom
  Plug-In Support is on, they just show up: add an insert or Input FX on
  any track, and look for SHOCKER FX / SHOCKER MOD / SHOCKER STUTTER /
  SHOCKER PUMP at the bottom of the FX Select list.

IF SOMETHING DOESN'T SHOW UP
------------------------------
- Plugins missing from FX Select: double check "Custom Plug-In Support" is
  actually ON (not just Dev Enhancements), and that the folder is named
  exactly "VST2 Plugins" at the card's ROOT, not inside another folder.
- Splash doesn't appear: not fatal — the plugins work independently of it.
  Delete autorun.sh and shocker_splash.raw from the card and everything
  else still works exactly the same.
- Nothing shows up at all: remove the card, power on without it (always
  returns to stock, untouched), and tell me exactly what you saw.

Every plugin was built with Akai's own official MPC Plugin SDK and passed
20/20 checks with 0 warnings in its VST2 host simulator, across 5+ random
seeds each (420 checks total, 0 failures) — see each plugin's own README
in the main project repo for the full verification details. None of this
has been run on physical or emulated hardware yet, so this first install
is the real first test.

ABOUT SHOCKER PUMP SPECIFICALLY: true sidechain compression (ducking keyed
off a different track) isn't possible on MPC Sample's effect slots at all —
confirmed from the official SDK, effects only get one stereo in/out, no
separate sidechain bus. SHOCKER PUMP is the real substitute: "Synced" mode
pumps on the beat grid (the classic sidechain-pump sound), "Follow" mode
ducks off its own input's transients (self-sidechain, no key signal
needed). Switch modes on SHIFT + Knob 3.

— Built for Weez Pop.
