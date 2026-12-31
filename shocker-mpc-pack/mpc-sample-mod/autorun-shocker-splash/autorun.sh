#!/bin/sh
# SHOCKER -- Weez Pop: one-shot custom boot splash for the Akai MPC Sample.
#
# What this does, in order:
#   1. Stops the stock app so nothing else owns the screen.
#   2. Writes the splash image straight to the framebuffer device.
#   3. Waits a few seconds.
#   4. Restarts the stock app -- guaranteed by the trap below, even if a step
#      above fails or the script is killed early.
#
# What this never does: write to the SD card's own content, to internal
# storage, or to any boot/system partition. The only device file touched is
# the live framebuffer (/dev/fb0), and only for the few seconds this script
# runs. Removing the SD card, or renaming this mod's folder away from
# "autorun", returns the unit to stock with nothing changed.
#
# Status: built and verified at the file-format level (the splash image's
# byte layout matches an independent reference decoder for this device --
# see tools/verify_splash_format.py). NOT yet run on physical hardware.
# Watch the first boot after installing this.

DIR="$(cd "$(dirname "$0")" && pwd)"
LOG="$DIR/shocker.log"
log() { echo "$(date '+%F %T') $1" >> "$LOG" 2>/dev/null; }

FB=/dev/fb0
SPLASH="$DIR/shocker_splash.raw"

if [ ! -e "$FB" ] || [ ! -f "$SPLASH" ]; then
    log "shocker splash: missing $FB or $SPLASH -- skipping, stock boots untouched"
    exit 0
fi

# However this script ends (normal exit, error, or signal), make sure the
# stock app is left running.
trap 'systemctl start ac50.service 2>/dev/null; log "shocker splash: stock app restarted"' EXIT

log "shocker splash: stopping stock app for the splash window"
systemctl stop ac50.service 2>/dev/null

if cat "$SPLASH" > "$FB" 2>/dev/null; then
    log "shocker splash: wrote splash to $FB"
else
    log "shocker splash: write to $FB failed -- continuing to restart stock"
fi

sleep 3
