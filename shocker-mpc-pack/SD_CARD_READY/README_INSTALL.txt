SHOCKER by WEEZ POP: READY FOR YOUR MICRO SD CARD
(Akai MPC Sample, firmware 1.4.x)
=================================================

The files in this zip go STRAIGHT onto the root (top level) of your microSD
card. Don't put them inside another folder.

WHAT'S IN HERE
--------------
VST2 Plugins/              the 3 Shocker plugins, built and ready to use
  Weez Pop - VST - SHOCKER FX/        3-mode character effect (Dirty/Warm/Clean)
  Weez Pop - VST - SHOCKER MOD/       LFO filter / tremolo / auto-pan
  Weez Pop - VST - SHOCKER STUTTER/   tempo-synced stutter / glitch

autorun.sh                 shows the "SHOCKER, WEEZ POP" boot splash for about
shocker_splash.raw         3 seconds, then starts the normal MPC app

shocker-theme/             OPTIONAL gold & black colours for the whole MPC
                           screen. Ships turned OFF. See STEP 7.

SHOCKER/                   the kit pack: Trap, Boom Bap, Lo-Fi and Drill
                           programs (.xpm) with 12 samples each, pad maps,
                           pattern templates, and Shocker_Academy.html
                           (open that one on your computer, it's a tutorial)

README_INSTALL.txt         this file

STEP 1: TURN ON PLUGIN SUPPORT ON THE MPC (one time only)
---------------------------------------------------------
1. Hold SHIFT and press PAD 8 to open MIDI Config.
2. Scroll to the bottom and find "Dev Enhancements (Beta)".
3. Turn ON "Dev Enhancements (Beta)".
4. Turn ON "Custom Plug-In Support". This is what makes the MPC look inside
   the "VST2 Plugins" folder.

STEP 2: GET THE CARD READY
--------------------------
1. Use a microSD card formatted exFAT.
2. Put the card in the MPC with nothing from this zip on it yet and power on,
   so the MPC reads the card and sets up its own folders on it first.
3. Power off and put the card in your computer (or connect the MPC over USB-C
   and choose SD Card Access from the Project screen).

STEP 3: COPY THE FILES
----------------------
1. Unzip this zip on your computer.
2. Copy EVERYTHING that came out of it onto the card's root. When you're done,
   the top level of the card should show:
       VST2 Plugins
       SHOCKER
       autorun.sh
       shocker_splash.raw
       shocker-theme
       README_INSTALL.txt
   (plus whatever folders the MPC already made).
   If there's already a "VST2 Plugins" folder on the card, just drop the three
   "Weez Pop - VST - ..." folders inside it.
3. Eject the card properly on the computer, then put it back in the MPC.

STEP 4: FIRST BOOT
------------------
- Because autorun.sh is on the card, the MPC will ASK you whether to run the
  script when it reads the card (that's Akai's own safety prompt). Say yes to
  see the SHOCKER splash. Say no and everything else still works.
- The splash shows for about 3 seconds, then the normal MPC app comes up.
  This splash has never been run on a real MPC yet, so watch this first boot.
  If anything looks wrong, pull the card out and power on without it. That
  always brings the MPC back to stock, nothing is changed inside it.

STEP 5: USE THE PLUGINS
-----------------------
Add an insert effect or Input FX on any track and scroll to the bottom of the
FX Select list: you'll see SHOCKER FX, SHOCKER MOD and SHOCKER STUTTER.
Each plugin has 3 knobs, plus 3 more when you hold SHIFT:

  SHOCKER FX        Drive / Tone / Mix        SHIFT: Mode / Texture / Output
  SHOCKER MOD       Rate / Depth / Target     SHIFT: Shape / Mix / Width
  SHOCKER STUTTER   Division / Repeats / Mix  SHIFT: Smooth / Decay / Reverse

STEP 6: LOAD THE KITS
---------------------
Browse to SHOCKER > (Trap, BoomBap, LoFi or Drill) > Programs and load the
.xpm file. The PADMAP picture in each kit folder shows what's on each pad.

STEP 7 (OPTIONAL): SHOCKER GOLD SCREEN THEME
--------------------------------------------
Makes every MPC screen gold and black. It has been tested on a computer and
in an ARM emulator, but NOT yet on a real MPC, so it ships turned off.
Best order: try it in the MPC emulator first (emulator/README.md in the
project), then here.

1. On your computer, open shocker-theme/theme.conf on the card in TextEdit.
2. Change  mode=off  to  mode=measure  and save. Boot the MPC and say yes to
   the prompt. The screen stays normal; this is the safe first run. After it,
   shocker.log on the card should say "app healthy after 15 s".
3. Change it to  mode=on  and boot again. Watch it: the screen should come
   up gold and black.
4. If anything looks wrong: pull the card and power on. That's stock again.
   The script also removes the theme by itself if the MPC app stops or
   restarts within 15 seconds, and writes why into shocker.log.

To turn it off: set  mode=off  again (or delete the shocker-theme folder).

IF SOMETHING DOESN'T SHOW UP
----------------------------
- Plugins missing from FX Select: check that "Custom Plug-In Support" is ON
  (not just Dev Enhancements), and that the folder is called exactly
  "VST2 Plugins" and sits at the card's root, not inside another folder.
- Splash doesn't show: not a problem, the plugins don't need it. You can
  delete autorun.sh and shocker_splash.raw and everything else still works.
- Card doesn't show up at all: make sure it's exFAT and that the MPC read it
  once before you added files (Step 2). Power on without the card to get back
  to stock any time.

TO REMOVE
---------
Delete the three "Weez Pop - VST - ..." folders, the SHOCKER folder,
the shocker-theme folder, autorun.sh and shocker_splash.raw from the card. Or turn Dev Enhancements off.

ABOUT TESTING
-------------
All 3 plugins were built with Akai's official MPC Plugin SDK and passed its
VST2 host simulator: 20/20 checks, 0 warnings, across 5 random seeds each.
They have not yet been run on a physical MPC, so this install is the first
real-hardware test.

Built for Weez Pop.
