#!/bin/sh
# SHOCKER -- Weez Pop: boot splash + optional SHOCKER GOLD screen theme
# for the Akai MPC Sample (firmware 1.4.x, card-root autorun.sh).
#
# What this does, in order:
#   1. Stops the stock app so nothing else owns the screen.
#   2. Shows the SHOCKER splash for about 3 seconds (if shocker_splash.raw
#      is on the card).
#   3. If shocker-theme/theme.conf says mode=on or mode=measure: copies the
#      theme library into RAM (/run), checks its SHA-256, and tells the
#      stock app to load it -- through a systemd drop-in that lives in /run
#      only, so it is gone after every power-off.
#   4. Starts the stock app (guaranteed by the trap below, even on errors).
#   5. Theme only: watches the app for 15 seconds. If it is not running, or
#      restarted, the theme is removed and the stock app started again
#      without it, for the rest of this power-on.
#
# What this never does: write to internal storage or any boot/system
# partition. Device files touched: the framebuffer (/dev/fb0) for the
# splash, and /run (RAM). Logs go to shocker.log on the card.
#
# Status: splash byte format verified; theme host-tested and ARM-emulator
# tested. NEITHER has been run on a physical MPC Sample or the full MPC
# emulator yet. Watch the first boot. Card out + power on = stock.

DIR="$(cd "$(dirname "$0")" && pwd)"
LOG="$DIR/shocker.log"
log() { echo "$(date '+%F %T') $1" >> "$LOG" 2>/dev/null; }

# (The SHOCKER_TEST_* overrides exist only for tests/test_autorun.sh.)
FB="${SHOCKER_TEST_FB:-/dev/fb0}"
SPLASH="$DIR/shocker_splash.raw"
THEME_DIR="$DIR/shocker-theme"
RUN="${SHOCKER_TEST_RUN:-/run/shocker-theme}"
DROPIN_DIR="${SHOCKER_TEST_DROPIN_DIR:-/run/systemd/system/ac50.service.d}"
DROPIN="$DROPIN_DIR/shocker-theme.conf"
THEME_ARMED=0

conf_get() {
    sed -n "s/^[[:space:]]*$1[[:space:]]*=[[:space:]]*//p" "$THEME_DIR/theme.conf" 2>/dev/null \
        | tr -d ' \r\t' | tail -n 1
}

theme_remove() {
    mkdir -p "$RUN" 2>/dev/null
    : > "$RUN/disabled" 2>/dev/null
    rm -f "$DROPIN" 2>/dev/null
    systemctl daemon-reload 2>/dev/null
    log "shocker theme: removed ($1) -- stock colours until next power-on"
}

theme_setup() {
    [ -f "$THEME_DIR/theme.conf" ] || return 0
    MODE="$(conf_get mode)"
    KEEP_RED="$(conf_get keep_red)"
    case "$MODE" in
        on|measure) ;;
        *) log "shocker theme: mode=${MODE:-off}, not used"; return 0 ;;
    esac
    [ "$KEEP_RED" = 0 ] || KEEP_RED=1
    if [ -e "$DIR/DISABLE_MODS" ]; then
        log "shocker theme: DISABLE_MODS on card, not used"; return 0
    fi
    if [ -e "$RUN/disabled" ]; then
        log "shocker theme: was rolled back earlier this power-on, not used"; return 0
    fi
    LIB="$THEME_DIR/libshocker_theme.so"
    [ -f "$LIB" ] || { log "shocker theme: $LIB missing"; return 0; }

    mkdir -p "$RUN" "$DROPIN_DIR" || { log "shocker theme: cannot create /run dirs"; return 0; }
    cp "$LIB" "$RUN/libshocker_theme.so" || { log "shocker theme: copy to RAM failed"; return 0; }

    WANT="$(cut -d' ' -f1 "$THEME_DIR/libshocker_theme.so.sha256" 2>/dev/null)"
    if command -v sha256sum >/dev/null 2>&1; then
        GOT="$(sha256sum "$RUN/libshocker_theme.so" | cut -d' ' -f1)"
        if [ -z "$WANT" ] || [ "$GOT" != "$WANT" ]; then
            log "shocker theme: SHA-256 mismatch (got $GOT want $WANT), not used"
            rm -f "$RUN/libshocker_theme.so"
            return 0
        fi
    else
        log "shocker theme: no sha256sum on device, skipping the hash check"
    fi

    printf '[Service]\nEnvironment=LD_PRELOAD=%s\nEnvironment=SHOCKER_THEME_MODE=%s\nEnvironment=SHOCKER_THEME_KEEP_RED=%s\n' \
        "$RUN/libshocker_theme.so" "$MODE" "$KEEP_RED" > "$DROPIN" \
        || { log "shocker theme: cannot write drop-in"; return 0; }
    systemctl daemon-reload 2>/dev/null
    THEME_ARMED=1
    log "shocker theme: armed, mode=$MODE keep_red=$KEEP_RED"
}

restarts() { systemctl show -p NRestarts ac50.service 2>/dev/null | cut -d= -f2; }

# However this script ends (normal exit, error, or signal), make sure the
# stock app is left running.
trap 'systemctl start ac50.service 2>/dev/null' EXIT

log "shocker: start"
systemctl stop ac50.service 2>/dev/null

if [ -e "$FB" ] && [ -f "$SPLASH" ]; then
    if cat "$SPLASH" > "$FB" 2>/dev/null; then
        log "shocker splash: wrote splash to $FB"
    else
        log "shocker splash: write to $FB failed"
    fi
    sleep 3
else
    log "shocker splash: no $FB or no splash file, skipped"
fi

theme_setup

R0="$(restarts)"
systemctl start ac50.service 2>/dev/null
log "shocker: stock app started"

if [ "$THEME_ARMED" = 1 ]; then
    sleep "${SHOCKER_TEST_WAIT:-15}"
    R1="$(restarts)"
    if ! systemctl is-active -q ac50.service 2>/dev/null; then
        theme_remove "app not running 15 s after start"
        systemctl restart ac50.service 2>/dev/null
    elif [ -n "$R0" ] && [ -n "$R1" ] && [ "$R0" != "$R1" ]; then
        theme_remove "app restarted ($R0 -> $R1)"
        systemctl restart ac50.service 2>/dev/null
    else
        log "shocker theme: app healthy after 15 s"
    fi
    if [ -f "$RUN/theme.log" ]; then
        tail -n 8 "$RUN/theme.log" 2>/dev/null | while read -r l; do log "  $l"; done
    fi
fi
