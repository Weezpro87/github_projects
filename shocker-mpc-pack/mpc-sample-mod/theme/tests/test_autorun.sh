#!/bin/sh
# Runs sdcard/autorun.sh on a computer against a fake systemctl, a fake
# framebuffer file and temporary /run folders, for each situation it has to
# handle. Usage: sh tests/test_autorun.sh [shell]   (default: sh)
# Try it with busybox too, the device's shell is BusyBox-style:
#   sh tests/test_autorun.sh "busybox sh"

SHELL_UNDER_TEST="${1:-sh}"
HERE="$(cd "$(dirname "$0")/.." && pwd)"
PASS=0
FAIL=0
ok()   { PASS=$((PASS + 1)); }
bad()  { FAIL=$((FAIL + 1)); echo "FAIL [$CASE]: $1"; }
check() { if eval "$1"; then ok; else bad "$2"; fi; }

# make_card <mode> : fresh card + fake device in a new temp dir
make_card() {
    T="$(mktemp -d /tmp/shocker-autorun-test.XXXXXX)"
    mkdir -p "$T/card/shocker-theme" "$T/run" "$T/dropin" "$T/bin" "$T/state"
    cp "$HERE/sdcard/autorun.sh" "$T/card/autorun.sh"
    printf 'SPLASHBYTES' > "$T/card/shocker_splash.raw"
    : > "$T/fb0"
    sed "s/^mode=.*/mode=$1/" "$HERE/sdcard/shocker-theme/theme.conf" > "$T/card/shocker-theme/theme.conf"
    printf 'FAKE-LIBRARY' > "$T/card/shocker-theme/libshocker_theme.so"
    (cd "$T/card/shocker-theme" && sha256sum libshocker_theme.so > libshocker_theme.so.sha256)
    echo 0 > "$T/state/restarts"
    echo 1 > "$T/state/active"
    : > "$T/state/crash"
    cat > "$T/bin/systemctl" <<EOF
#!/bin/sh
S="$T/state"
echo "\$*" >> "\$S/calls"
case "\$1" in
  start|restart)
    # Crash-loop simulation: app restarts only while the theme drop-in exists.
    if [ -s "\$S/crash" ] && [ -f "$T/dropin/shocker-theme.conf" ]; then
      echo \$((\$(cat "\$S/restarts") + 1)) > "\$S/restarts"
    fi ;;
  show) echo "NRestarts=\$(cat "\$S/restarts")" ;;
  is-active)
    if [ "\$(cat "\$S/dead" 2>/dev/null)" = 1 ] && [ -f "$T/dropin/shocker-theme.conf" ]; then exit 3; fi
    exit 0 ;;
esac
exit 0
EOF
    chmod +x "$T/bin/systemctl"
}

run_card() {
    PATH="$T/bin:$PATH" SHOCKER_TEST_FB="$T/fb0" SHOCKER_TEST_RUN="$T/run" \
        SHOCKER_TEST_DROPIN_DIR="$T/dropin" SHOCKER_TEST_WAIT=0 \
        $SHELL_UNDER_TEST "$T/card/autorun.sh"
    RC=$?
}

CASE="ships off"
make_card off; run_card
check '[ $RC = 0 ]' "exit code $RC"
check '[ "$(cat $T/fb0)" = SPLASHBYTES ]' "splash written to framebuffer"
check '[ ! -f $T/dropin/shocker-theme.conf ]' "no drop-in when off"
check 'grep -q "mode=off, not used" $T/card/shocker.log' "log says off"
check 'grep -q "^stop ac50.service" $T/state/calls && grep -q "^start ac50.service" $T/state/calls' "app stopped then started"

CASE="on, healthy"
make_card on; run_card
check '[ -f $T/dropin/shocker-theme.conf ]' "drop-in written"
check 'grep -q "^Environment=LD_PRELOAD=$T/run/libshocker_theme.so$" $T/dropin/shocker-theme.conf' "LD_PRELOAD line"
check 'grep -q "^Environment=SHOCKER_THEME_MODE=on$" $T/dropin/shocker-theme.conf' "mode line"
check 'grep -q "^Environment=SHOCKER_THEME_KEEP_RED=1$" $T/dropin/shocker-theme.conf' "keep_red line"
check 'cmp -s $T/run/libshocker_theme.so $T/card/shocker-theme/libshocker_theme.so' "library copied to RAM"
check 'grep -q "app healthy" $T/card/shocker.log' "health check passed"
check '[ ! -e $T/run/disabled ]' "not disabled"

CASE="measure, keep_red=0, CRLF line endings"
make_card measure
printf 'mode=measure\r\nkeep_red = 0\r\n' > "$T/card/shocker-theme/theme.conf"
run_card
check 'grep -q "^Environment=SHOCKER_THEME_MODE=measure$" $T/dropin/shocker-theme.conf' "measure mode"
check 'grep -q "^Environment=SHOCKER_THEME_KEEP_RED=0$" $T/dropin/shocker-theme.conf' "keep_red 0"

CASE="tampered library"
make_card on
printf 'SOMETHING-ELSE' > "$T/card/shocker-theme/libshocker_theme.so"
run_card
check '[ ! -f $T/dropin/shocker-theme.conf ]' "no drop-in on hash mismatch"
check 'grep -q "SHA-256 mismatch" $T/card/shocker.log' "mismatch logged"
check 'grep -q "^start ac50.service" $T/state/calls' "stock app still started"

CASE="app crash-loops with theme"
make_card on; echo 1 > "$T/state/crash"; run_card
check '[ ! -f $T/dropin/shocker-theme.conf ]' "drop-in removed"
check '[ -e $T/run/disabled ]' "disabled marker for this power-on"
check 'grep -q "removed (app restarted" $T/card/shocker.log' "rollback logged"
check 'grep -q "^restart ac50.service" $T/state/calls' "app restarted stock"

CASE="app dead with theme"
make_card on; echo 1 > "$T/state/dead"; run_card
check '[ ! -f $T/dropin/shocker-theme.conf ]' "drop-in removed"
check 'grep -q "removed (app not running" $T/card/shocker.log' "rollback logged"

CASE="rolled back earlier this power-on"
make_card on; : > "$T/run/disabled"; run_card
check '[ ! -f $T/dropin/shocker-theme.conf ]' "stays off"

CASE="DISABLE_MODS"
make_card on; : > "$T/card/DISABLE_MODS"; run_card
check '[ ! -f $T/dropin/shocker-theme.conf ]' "DISABLE_MODS honoured"

CASE="no splash, no theme folder"
make_card on
mv "$T/card/shocker_splash.raw" "$T/card/x.raw"
mv "$T/card/shocker-theme" "$T/card/x-theme"
run_card
check '[ $RC = 0 ]' "exit 0"
check 'grep -q "^start ac50.service" $T/state/calls' "stock app started"

echo "test_autorun ($SHELL_UNDER_TEST): $PASS passed, $FAIL failed"
[ "$FAIL" = 0 ]
