#!/usr/bin/env python3
"""
SHOCKER x virtual MPC Sample: test the SHOCKER SD card in a free QEMU
emulator of the MPC Sample before it goes near the real unit.

The emulator is orrpunk-art/virtual-mpc-sample (MIT, community project, not
Akai). It boots Akai's own stock firmware unmodified, so you need your own
copy of the firmware update file. Nothing here touches a physical MPC.

    python3 shocker_lab.py check              what's installed, what's missing
    python3 shocker_lab.py setup              clone + build the emulator (firmware 1.4.0.8)
    python3 shocker_lab.py run                start the virtual MPC (browser panel)
    python3 shocker_lab.py card [--theme on]  just build the SD card zip
    python3 shocker_lab.py test [--theme on]  put the SHOCKER card in and boot it
    python3 shocker_lab.py results            logs from the last test + a screenshot
    python3 shocker_lab.py quick-theme        load only the theme into the running app
    python3 shocker_lab.py quick-theme --off  take it back out

Environment: SHOCKER_LAB_DIR (default ~/virtual-mpc-sample),
             MPC_FIRMWARE (default 1.4.0.8 -- Weez's MPC runs 1.4.x).
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.dirname(HERE)
SD_CARD = os.path.join(PACK, "SD_CARD_READY")
THEME_LIB = os.path.join(PACK, "mpc-sample-mod", "theme", "dist", "libshocker_theme.so")
OUT = os.path.join(HERE, "out")

LAB_REPO = "https://github.com/orrpunk-art/virtual-mpc-sample"
# The commit these scripts were written against (2026-12-05). Newer ones
# probably work; this one is the known reference.
LAB_COMMIT = "f7087b980b9449f2c041f980ae6f099a59c22350"
LAB_DIR = os.path.expanduser(os.environ.get("SHOCKER_LAB_DIR", "~/virtual-mpc-sample"))
FIRMWARE = os.environ.get("MPC_FIRMWARE", "1.4.0.8")


def say(msg):
    print(f"[shocker-lab] {msg}", flush=True)


def lab(*args, check=True, capture=False):
    env = dict(os.environ, MPC_FIRMWARE=FIRMWARE)
    cmd = [sys.executable, "lab.py", *args]
    say("$ MPC_FIRMWARE=%s %s" % (FIRMWARE, " ".join(cmd[1:])))
    r = subprocess.run(cmd, cwd=LAB_DIR, env=env, check=False,
                       stdout=subprocess.PIPE if capture else None,
                       stderr=subprocess.STDOUT if capture else None, text=True)
    if check and r.returncode != 0:
        if capture and r.stdout:
            print(r.stdout)
        sys.exit(f"lab.py {args[0]} failed (exit {r.returncode})")
    return r


def need_lab():
    if not os.path.isfile(os.path.join(LAB_DIR, "lab.py")):
        sys.exit(f"emulator not found at {LAB_DIR} -- run: python3 shocker_lab.py setup")


# ---------------------------------------------------------------- check

def cmd_check(a):
    ok = True
    tools = [("qemu-system-aarch64", "QEMU 9+  (Mac: brew install qemu)"),
             ("docker", "Docker Desktop (only needed for setup/build)"),
             ("ssh", "OpenSSH client (built into macOS)"),
             ("git", "git (Mac: xcode-select --install)")]
    for exe, hint in tools:
        found = shutil.which(exe)
        say(f"{'OK     ' if found else 'MISSING'} {exe:22s} {found or hint}")
        ok = ok and bool(found)
    if shutil.which("qemu-system-aarch64"):
        v = subprocess.run(["qemu-system-aarch64", "--version"], stdout=subprocess.PIPE, text=True).stdout
        say("        " + v.splitlines()[0])
    say(f"{'OK     ' if sys.version_info >= (3, 9) else 'MISSING'} python 3.9+            {sys.version.split()[0]}")
    has_lab = os.path.isfile(os.path.join(LAB_DIR, "lab.py"))
    say(f"{'OK     ' if has_lab else 'MISSING'} emulator               {LAB_DIR}")
    fw = os.path.join(LAB_DIR, "firmware", FIRMWARE, f"MPCSAMPLE-{FIRMWARE}-update.img")
    has_fw = os.path.isfile(fw)
    say(f"{'OK     ' if has_fw else 'MISSING'} firmware image         {fw}")
    if not has_fw:
        say("        Get it from Akai's own updater manifest (see emulator/README.md, step 3).")
    say(f"{'OK     ' if os.path.isfile(THEME_LIB) else 'MISSING'} theme library          {THEME_LIB}")
    return 0 if ok and has_lab and has_fw else 1


# ---------------------------------------------------------------- setup

def cmd_setup(a):
    if not os.path.isdir(LAB_DIR):
        subprocess.run(["git", "clone", LAB_REPO, LAB_DIR], check=True)
        subprocess.run(["git", "-C", LAB_DIR, "checkout", "-q", LAB_COMMIT], check=False)
    else:
        say(f"emulator already at {LAB_DIR}")
    os.makedirs(os.path.join(LAB_DIR, "firmware", FIRMWARE), exist_ok=True)
    fw = os.path.join(LAB_DIR, "firmware", FIRMWARE, f"MPCSAMPLE-{FIRMWARE}-update.img")
    if not os.path.isfile(fw):
        say("Firmware image missing. Put your copy here, then run setup again:")
        say(f"  {fw}")
        say("(Download link: Akai's updater manifest, see emulator/README.md step 3.)")
        return 1
    if not shutil.which("docker"):
        sys.exit("Docker is needed for the build. Install Docker Desktop and start it.")
    say("Building: kernel (~15 min the first time), audio bridge, disk images.")
    lab("build", "kernel", "bridge", "images")
    say("Done. Next: python3 shocker_lab.py run")
    return 0


def cmd_run(a):
    need_lab()
    say("Open http://127.0.0.1:8765/ for the virtual MPC (click once for sound).")
    say("ONE-TIME: in the virtual MPC press SHIFT + PAD 8 (MIDI Config) and turn ON")
    say("Dev Enhancements (Beta) and Custom Plug-In Support, same as the real unit.")
    say("Mac tip: start this from Terminal.app, not from inside another app.")
    args = ["run"] + (["--headless"] if a.headless else [])
    return lab(*args, check=False).returncode


# ----------------------------------------------------------------- card

def build_card(theme_mode, keep_red):
    """Zip SD_CARD_READY (card-root layout) with theme.conf set as asked."""
    if not os.path.isfile(os.path.join(SD_CARD, "autorun.sh")):
        sys.exit(f"{SD_CARD} has no autorun.sh")
    os.makedirs(OUT, exist_ok=True)
    zpath = os.path.join(OUT, f"shocker-card-theme-{theme_mode}.zip")
    conf_rel = os.path.join("shocker-theme", "theme.conf")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for root, dirs, files in os.walk(SD_CARD):
            dirs.sort()
            for f in sorted(files):
                full = os.path.join(root, f)
                rel = os.path.relpath(full, SD_CARD)
                if rel == "shocker.log":
                    continue
                if rel == conf_rel:
                    lines = []
                    for line in open(full, encoding="utf-8").read().splitlines():
                        if line.startswith("mode="):
                            line = f"mode={theme_mode}"
                        elif line.startswith("keep_red="):
                            line = f"keep_red={keep_red}"
                        lines.append(line)
                    z.writestr(rel, "\n".join(lines) + "\n")
                else:
                    z.write(full, rel)
    with zipfile.ZipFile(zpath) as z:
        names = z.namelist()
        conf = z.read(conf_rel).decode() if conf_rel in names else ""
    assert "autorun.sh" in names, "autorun.sh must be at the zip root (fw 1.4 layout)"
    assert f"mode={theme_mode}" in conf, "theme.conf not set"
    say(f"card zip: {zpath}  ({len(names)} files, theme mode={theme_mode})")
    return zpath


def cmd_card(a):
    build_card(a.theme, a.keep_red)
    return 0


def cmd_test(a):
    need_lab()
    zpath = build_card(a.theme, a.keep_red)
    say("Powering the virtual MPC off, inserting the SHOCKER card, powering on.")
    say("The 1.4 firmware asks before running autorun.sh; --yes answers Yes.")
    lab("autorun", zpath, "--yes")
    wait = 30 if a.theme in ("on", "measure") else 10
    say(f"Waiting {wait}s (splash 3 s + theme health check 15 s)...")
    time.sleep(wait)
    return cmd_results(a)


def cmd_results(a):
    need_lab()
    os.makedirs(OUT, exist_ok=True)
    lab("autorun", "--results", check=False)
    say("Inside the virtual MPC:")
    lab("ssh", "sh -c 'echo app: $(systemctl is-active ac50.service) restarts: "
        "$(systemctl show -p NRestarts ac50.service | cut -d= -f2); "
        "echo --- drop-in; cat /run/systemd/system/ac50.service.d/shocker-theme.conf 2>/dev/null || echo none; "
        "echo --- theme.log; cat /run/shocker-theme/theme.log 2>/dev/null || echo none; "
        "echo --- card shocker.log; cat /media/*/shocker.log 2>/dev/null | tail -n 20'", check=False)
    shot = os.path.join(OUT, time.strftime("screen-%Y%m%d-%H%M%S.png"))
    r = subprocess.run([sys.executable, os.path.join("scripts", "qmp.py"), "screendump", shot],
                       cwd=LAB_DIR, env=dict(os.environ, MPC_FIRMWARE=FIRMWARE))
    if r.returncode == 0 and os.path.isfile(shot):
        say(f"screenshot: {shot}")
    else:
        say("screenshot failed (is the VM running?)")
    return 0


# ---------------------------------------------------------- quick theme

def cmd_quick_theme(a):
    """Fast loop: load the theme library straight into the running app,
    skipping the SD card. Lab-only shortcut (needs the lab's root SSH)."""
    need_lab()
    dropin = "/run/systemd/system/ac50.service.d/shocker-theme-mode.conf"
    if a.off:
        lab("ssh", f"rm -f {dropin}", check=False)
        return lab("preload", "--off", check=False).returncode
    if not os.path.isfile(THEME_LIB):
        sys.exit(f"missing {THEME_LIB} -- run: make -C ../mpc-sample-mod/theme dist")
    lab("ssh", "mkdir -p /run/shocker-theme /run/systemd/system/ac50.service.d && "
        f"printf '[Service]\\nEnvironment=SHOCKER_THEME_MODE={a.mode}\\n' > {dropin}")
    # lab.py preload copies the library, adds its own LD_PRELOAD drop-in,
    # reloads systemd (which also picks up our mode drop-in) and restarts the app.
    lab("preload", THEME_LIB, check=False)
    time.sleep(3)
    lab("ssh", "cat /run/shocker-theme/theme.log 2>/dev/null || echo 'no theme.log yet'", check=False)
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    sub.add_parser("setup")
    r = sub.add_parser("run")
    r.add_argument("--headless", action="store_true")
    for name in ("card", "test"):
        p = sub.add_parser(name)
        p.add_argument("--theme", choices=["off", "measure", "on"], default="off")
        p.add_argument("--keep-red", choices=["0", "1"], default="1")
    sub.add_parser("results")
    q = sub.add_parser("quick-theme")
    q.add_argument("--mode", choices=["measure", "on"], default="on")
    q.add_argument("--off", action="store_true")
    a = ap.parse_args()
    fn = {"check": cmd_check, "setup": cmd_setup, "run": cmd_run, "card": cmd_card,
          "test": cmd_test, "results": cmd_results, "quick-theme": cmd_quick_theme}[a.cmd]
    sys.exit(fn(a) or 0)


if __name__ == "__main__":
    main()
