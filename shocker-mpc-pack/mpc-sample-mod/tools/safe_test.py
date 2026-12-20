#!/usr/bin/env python3
"""
SHOCKER safe test: builds the three plugins from source and checks the whole
MPC Sample mod on a computer, without touching a real MPC.

    python3 tools/safe_test.py            # run everything this computer can run
    python3 tools/safe_test.py --strict   # a missing tool is a FAIL, not a SKIP (CI)

What it does, in order:

  1. sdk       Gets Akai's MPC Plugin SDK (pinned commit) into .safe-test/sdk.
  2. build     Rebuilds SHOCKER FX / MOD / STUTTER from src/ with the SDK's own
               build.py (native + ARM32 + ARM64 + the SDK validator), in a
               scratch copy. The committed build/ folders are never touched.
  3. params    The fresh build has the same parameters as the committed one
               (catches a src/ change that was never rebuilt).
  4. host-sim  The SDK's MPC host simulator runs every plugin (fresh native
               build) with 5 random seeds: load order, block sizes, parameter
               sweeps, state save/restore, NaN/Inf/clipping/denormals.
  5. elf       The ARM .so files that ship on the card are the right CPU type,
               export VSTPluginMain and need glibc 2.31 or older.
  6. qemu      The SHIPPED ARM32 and ARM64 .so files run inside an ARM build of
               host_sim under qemu-arm / qemu-aarch64: the real device code on
               an emulated ARM CPU, through the same MPC host checks.
  7. card      Every copy of every file on the SD card matches its source
               (plugins, splash, theme library + its SHA-256, autorun.sh),
               autorun.check hashes recompute, theme.conf ships mode=off,
               every autorun.sh parses.
  8. splash    tools/verify_splash_format.py and stress_test_autorun_check.py.
  9. theme     SHOCKER GOLD's own tests (make test), plus its ARM64 tests and
               LD_PRELOAD smoke test under qemu-aarch64.

Nothing is written outside this folder's .safe-test/ and theme/build/.
The one thing this can't do is boot Akai's firmware: that is the full
emulator run in ../emulator/ (needs your firmware file).
"""
import argparse
import filecmp
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True   # no __pycache__ next to the tools

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(HERE)                       # mpc-sample-mod/
PACK = os.path.dirname(MOD)                       # shocker-mpc-pack/
WORK = os.path.join(MOD, ".safe-test")

SDK_URL = "https://github.com/inmusic-software/mpc-plugin-builder-sdk"
SDK_COMMIT = "0e1866d2bb7d7527b4a1bde532aa754516bd0544"  # v1.2, 2026-12-15

PLUGINS = ["SHOCKER FX", "SHOCKER MOD", "SHOCKER STUTTER"]
SEEDS = [1, 42, 1234, 7777, 99999]
MAX_GLIBC = (2, 31)          # what the SDK targets; validate.py checks the same
SYSROOT = {"arm64": "/usr/aarch64-linux-gnu", "arm32": "/usr/arm-linux-gnueabihf"}
QEMU = {"arm64": "qemu-aarch64", "arm32": "qemu-arm"}
CROSS_CXX = {"arm64": "aarch64-linux-gnu-g++", "arm32": "arm-linux-gnueabihf-g++"}
ELF_MACHINE = {"arm64": (2, 0xB7), "arm32": (1, 0x28)}   # (EI_CLASS, e_machine)


# --------------------------------------------------------------------------- report

class Report:
    def __init__(self, strict, verbose):
        self.strict, self.verbose = strict, verbose
        self.rows = []

    def _add(self, status, step, msg):
        self.rows.append((status, step, msg))
        print(f"{status:<5} [{step}] {msg}", flush=True)

    def ok(self, step, msg):
        self._add("PASS", step, msg)

    def fail(self, step, msg):
        self._add("FAIL", step, msg)

    def skip(self, step, msg):
        self._add("FAIL" if self.strict else "SKIP", step, msg + (" (--strict)" if self.strict else ""))

    def check(self, cond, step, msg):
        (self.ok if cond else self.fail)(step, msg)
        return cond

    def summary(self):
        n = {s: sum(1 for r in self.rows if r[0] == s) for s in ("PASS", "FAIL", "SKIP")}
        print("\n" + "=" * 72)
        for status, step, msg in self.rows:
            if status != "PASS":
                print(f"{status:<5} [{step}] {msg}")
        print(f"Result: {'FAIL' if n['FAIL'] else 'PASS'}  "
              f"({n['PASS']} passed, {n['FAIL']} failed, {n['SKIP']} skipped)")
        return 1 if n["FAIL"] else 0


def run(cmd, report=None, cwd=None, env=None, quiet=False):
    """Runs cmd, returns (exit code, combined output). Prints output on failure or --verbose."""
    try:
        p = subprocess.run(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, text=True, errors="replace")
    except FileNotFoundError as e:
        return 127, str(e)
    if p.returncode != 0 or (report and report.verbose and not quiet):
        print("      $ " + " ".join(f'"{c}"' if " " in c else c for c in cmd))
        print("      " + p.stdout.rstrip().replace("\n", "\n      ")[-6000:])
    return p.returncode, p.stdout


def have(*tools):
    return all(shutil.which(t) for t in tools)


def slug(name):            # "SHOCKER FX" -> "shocker-fx"
    return name.lower().replace(" ", "-")


def deploy_dir(plugin_root, name):
    return os.path.join(plugin_root, "build", f"Weez Pop - VST - {name}")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# --------------------------------------------------------------------------- steps

def get_sdk(args, r):
    if args.sdk:
        sdk = os.path.abspath(args.sdk)
        ok = os.path.isfile(os.path.join(sdk, "tools", "build.py"))
        r.check(ok, "sdk", f"using SDK at {sdk}")
        return sdk if ok else None
    sdk = os.path.join(WORK, "sdk")
    if not have("git"):
        r.skip("sdk", "git not found, can't fetch the SDK")
        return None
    head = run(["git", "-C", sdk, "rev-parse", "HEAD"])[1].strip() if os.path.isdir(sdk) else ""
    if head != SDK_COMMIT:
        shutil.rmtree(sdk, ignore_errors=True)
        os.makedirs(sdk)
        for cmd in (["git", "init", "-q"], ["git", "remote", "add", "origin", SDK_URL],
                    ["git", "fetch", "-q", "--depth", "1", "origin", SDK_COMMIT],
                    ["git", "checkout", "-q", "FETCH_HEAD"]):
            code, _ = run(cmd, r, cwd=sdk)
            if code:
                r.fail("sdk", f"could not fetch {SDK_URL} @ {SDK_COMMIT[:7]}")
                return None
    r.ok("sdk", f"Akai MPC Plugin SDK @ {SDK_COMMIT[:7]}")
    return sdk


def build_plugins(sdk, r):
    """Fresh build of each plugin in .safe-test/build/<name>. Returns {name: path or None}."""
    out = {}
    for name in PLUGINS:
        src = os.path.join(MOD, "plugins", name)
        dst = os.path.join(WORK, "build", name)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("build", "dist"))
        code, log = run([sys.executable, os.path.join(sdk, "tools", "build.py"), dst], r)
        built = os.path.isdir(deploy_dir(dst, name)) and code == 0
        m = re.search(r"(\d+) errors?, (\d+) warnings?", log)
        r.check(built and (not m or m.group(1) == "0"), "build",
                f"{name}: native + ARM32 + ARM64, validator "
                + (f"{m.group(1)} errors, {m.group(2)} warnings" if m else "(no report)"))
        out[name] = dst if built else None
    return out


def check_params(fresh, r):
    def key(path):
        with open(path) as f:
            d = json.load(f)
        return d.get("uid"), [(p["index"], p["name"]) for p in d["params"]]
    for name, dst in fresh.items():
        if not dst:
            continue
        a = key(os.path.join(MOD, "plugins", name, "build", "params.json"))
        b = key(os.path.join(dst, "build", "params.json"))
        r.check(a == b, "params", f"{name}: committed build matches src/ "
                f"({len(b[1])} parameters, uid {b[0]})" if a == b else
                f"{name}: committed build/ is out of date with src/ ({a} vs {b})")


def build_host_sim(sdk, cxx, out, extra=()):
    os.makedirs(os.path.dirname(out), exist_ok=True)
    src = os.path.join(sdk, "tools", "host-sim", "host_sim.cpp")
    cmd = [cxx, "-std=c++17", "-O2", "-w", "-I" + os.path.join(sdk, "framework"),
           "-o", out, src, *extra]
    if not sys.platform.startswith("darwin"):
        cmd.append("-ldl")
    return run(cmd)[0] == 0


def host_sim_runs(r, step, label, cmd_prefix, so, env=None):
    fails = []
    for seed in SEEDS:
        code, log = run([*cmd_prefix, so, "test", "--seed", str(seed)], r, env=env, quiet=True)
        m = re.search(r"Result: (\w+)\s+\((\d+) passed, (\d+) warnings?, (\d+) failures?\)", log)
        if code != 0 or not m or m.group(1) != "PASS":
            fails.append(f"seed {seed}: " + (m.group(0) if m else f"exit {code}"))
    r.check(not fails, step, f"{label}: {len(SEEDS) - len(fails)}/{len(SEEDS)} seeds pass"
            + ("" if not fails else " -- " + "; ".join(fails)))


def native_host_sim(sdk, fresh, r):
    cxx = next((c for c in ("c++", "g++", "clang++") if have(c)), None)
    if not cxx:
        r.skip("host-sim", "no C++ compiler found")
        return
    hs = os.path.join(WORK, "bin", "host_sim")
    if not r.check(build_host_sim(sdk, cxx, hs), "host-sim", "built host_sim for this computer"):
        return
    ext = ".dylib" if sys.platform.startswith("darwin") else ".so"
    for name, dst in fresh.items():
        if dst:
            host_sim_runs(r, "host-sim", f"{name} (fresh native build)", [hs],
                          os.path.join(dst, "build", "native", slug(name) + ext))


def elf_info(path):
    with open(path, "rb") as f:
        data = f.read()
    if data[:4] != b"\x7fELF":
        return None
    cls, machine = data[4], int.from_bytes(data[18:20], "little")
    glibc = [tuple(int(x) for x in v.split(b".")) for v in re.findall(rb"GLIBC_(\d+\.\d+(?:\.\d+)?)\x00", data)]
    return {"class": cls, "machine": machine, "glibc": max(glibc) if glibc else (0,),
            "entry": b"VSTPluginMain\x00" in data}


def shipped_sos():
    """(plugin, arch, path) for every ARM .so in the committed build folders."""
    for name in PLUGINS:
        for arch in ("arm32", "arm64"):
            yield name, arch, os.path.join(deploy_dir(os.path.join(MOD, "plugins", name), name),
                                           "VST", f"{slug(name)}-{arch}.so")


def check_elf(fresh, r):
    def one(label, arch, path):
        info = elf_info(path) if os.path.isfile(path) else None
        want = ELF_MACHINE[arch]
        g = ".".join(map(str, info["glibc"])) if info else "?"
        r.check(info is not None and (info["class"], info["machine"]) == want and info["entry"]
                and info["glibc"][:2] <= MAX_GLIBC, "elf",
                f"{label} {arch}: " + ("missing or not ELF" if not info else
                f"{'ARM64' if info['machine'] == 0xB7 else 'ARM32' if info['machine'] == 0x28 else hex(info['machine'])}, "
                f"VSTPluginMain {'exported' if info['entry'] else 'MISSING'}, glibc {g} (max {'.'.join(map(str, MAX_GLIBC))})"))
    for name, arch, path in shipped_sos():
        one(f"{name} shipped", arch, path)
    for name, dst in fresh.items():
        if dst:
            for arch in ("arm32", "arm64"):
                one(f"{name} fresh", arch, os.path.join(deploy_dir(dst, name), "VST", f"{slug(name)}-{arch}.so"))


def qemu_host_sim(sdk, fresh, r):
    for arch in ("arm64", "arm32"):
        need = [QEMU[arch], CROSS_CXX[arch]]
        if not have(*need) or not os.path.isdir(SYSROOT[arch]):
            r.skip("qemu", f"{arch}: needs {', '.join(need)} and {SYSROOT[arch]} "
                   "(Linux, or tools/safe_test_docker.sh on a Mac)")
            continue
        hs = os.path.join(WORK, "bin", f"host_sim.{arch}")
        if not r.check(build_host_sim(sdk, CROSS_CXX[arch], hs), "qemu", f"built host_sim for {arch}"):
            continue
        prefix = [QEMU[arch], "-L", SYSROOT[arch], hs]
        for name, a, path in shipped_sos():
            if a == arch:
                host_sim_runs(r, "qemu", f"{name} shipped {arch} under {QEMU[arch]}", prefix, path)
        for name, dst in fresh.items():
            if dst:
                host_sim_runs(r, "qemu", f"{name} fresh {arch} under {QEMU[arch]}", prefix,
                              os.path.join(deploy_dir(dst, name), "VST", f"{slug(name)}-{arch}.so"))


def check_card(r):
    card = os.path.join(PACK, "SD_CARD_READY")

    def same(label, *paths):
        missing = [p for p in paths if not os.path.isfile(p)]
        if missing:
            r.fail("card", f"{label}: missing {', '.join(os.path.relpath(p, PACK) for p in missing)}")
            return
        r.check(all(filecmp.cmp(paths[0], p, shallow=False) for p in paths[1:]), "card",
                f"{label}: {len(paths)} copies identical")

    for name in PLUGINS:
        src = deploy_dir(os.path.join(MOD, "plugins", name), name)
        dst = os.path.join(card, "VST2 Plugins", f"Weez Pop - VST - {name}")
        files = sorted(os.path.relpath(os.path.join(d, f), src)
                       for d, _, fs in os.walk(src) for f in fs)
        diff = [f for f in files if not os.path.isfile(os.path.join(dst, f))
                or not filecmp.cmp(os.path.join(src, f), os.path.join(dst, f), shallow=False)]
        r.check(not diff, "card", f"{name}: card folder matches build/ ({len(files)} files)"
                + (f" -- differs: {', '.join(diff)}" if diff else ""))

    same("splash image", os.path.join(MOD, "code/splash/shocker_splash.raw"),
         os.path.join(MOD, "autorun-shocker-splash/shocker_splash.raw"),
         os.path.join(MOD, "fw1.4-root/shocker_splash.raw"), os.path.join(card, "shocker_splash.raw"))
    raw = os.path.join(card, "shocker_splash.raw")
    if os.path.isfile(raw):
        r.check(os.path.getsize(raw) == 320 * 240 * 4, "card", "splash is 320x240 XRGB8888 (307200 bytes)")
    same("fw1.4 autorun.sh", os.path.join(MOD, "theme/sdcard/autorun.sh"),
         os.path.join(MOD, "fw1.4-root/autorun.sh"), os.path.join(card, "autorun.sh"))
    for f in ("libshocker_theme.so", "libshocker_theme.so.sha256"):
        same(f"theme {f}", os.path.join(MOD, "theme/dist", f),
             os.path.join(MOD, "fw1.4-root/shocker-theme", f), os.path.join(card, "shocker-theme", f))
    same("theme.conf", os.path.join(MOD, "theme/sdcard/shocker-theme/theme.conf"),
         os.path.join(MOD, "fw1.4-root/shocker-theme/theme.conf"), os.path.join(card, "shocker-theme/theme.conf"))

    so = os.path.join(card, "shocker-theme", "libshocker_theme.so")
    sumf = so + ".sha256"
    if os.path.isfile(so) and os.path.isfile(sumf):
        with open(sumf) as f:
            want = f.read().split()[0].lower()
        r.check(sha256(so) == want, "card", "theme library matches its .sha256 (autorun.sh refuses it otherwise)")
    conf = os.path.join(card, "shocker-theme", "theme.conf")
    if os.path.isfile(conf):
        with open(conf) as f:
            modes = re.findall(r"^\s*mode\s*=\s*(\S+)", f.read(), re.M)
        r.check(modes == ["off"], "card", f"theme ships turned off (mode={','.join(modes) or '?'})")

    sys.path.insert(0, HERE)
    import make_autorun_check as mac  # noqa: E402
    for d in ("code/splash", "autorun-shocker-splash"):
        p = os.path.join(MOD, d)
        with open(os.path.join(p, "autorun.json"), "rb") as f:
            js = f.read()
        with open(os.path.join(p, "autorun.sh"), "rb") as f:
            sh = f.read()
        with open(os.path.join(p, "autorun.check")) as f:
            chk = f.read().strip()
        r.check(mac.compute(js, sh) == chk, "card", f"{d}/autorun.check matches autorun.json + autorun.sh")
        try:
            json.loads(js)
            r.ok("card", f"{d}/autorun.json is valid JSON")
        except ValueError as e:
            r.fail("card", f"{d}/autorun.json: {e}")

    shells = [s for s in ("sh", "dash", "bash") if have(s)]
    scripts = [os.path.join(card, "autorun.sh"), os.path.join(MOD, "code/splash/autorun.sh"),
               os.path.join(MOD, "autorun-shocker-splash/autorun.sh")]
    for s in scripts:
        bad = [sh for sh in shells if run([sh, "-n", s])[0] != 0]
        with open(s, "rb") as f:
            crlf = b"\r\n" in f.read()
        r.check(not bad and not crlf, "card", f"{os.path.relpath(s, PACK)} parses ({', '.join(shells)})"
                + (f" -- syntax error under {', '.join(bad)}" if bad else "")
                + (" -- has Windows line endings" if crlf else ""))


def splash_tools(r):
    try:
        import PIL  # noqa: F401
        code, _ = run([sys.executable, os.path.join(HERE, "verify_splash_format.py")], r)
        r.check(code == 0, "splash", "splash pixel format matches the emulator's reference decoder")
    except ImportError:
        r.skip("splash", "verify_splash_format.py needs Pillow (pip install pillow)")
    if have("sha256sum"):
        code, _ = run([sys.executable, os.path.join(HERE, "stress_test_autorun_check.py")], r)
        r.check(code == 0, "splash", "autorun.check: 400 random packages, Python and shell agree")
    else:
        r.skip("splash", "stress_test_autorun_check.py needs sha256sum")


def theme_tests(r):
    theme = os.path.join(MOD, "theme")
    if not have("make", "cc"):
        r.skip("theme", "needs make and a C compiler")
        return
    code, _ = run(["make", "-C", theme, "test"], r)
    r.check(code == 0, "theme", "host tests: colour math, display hook, autorun.sh")
    if have("aarch64-linux-gnu-gcc", "qemu-aarch64") and os.path.isdir(SYSROOT["arm64"]):
        code, _ = run(["make", "-C", theme, "device", "qemu-test", "preload-smoke"], r)
        r.check(code == 0, "theme", "ARM64 build (glibc 2.17), ARM64 tests and LD_PRELOAD smoke test under qemu-aarch64")
        fresh = os.path.join(theme, "build", "libshocker_theme.so")
        if code == 0 and os.path.isfile(fresh):
            info = elf_info(os.path.join(theme, "dist", "libshocker_theme.so"))
            r.check(info and info["machine"] == 0xB7 and info["glibc"][:2] <= (2, 17), "theme",
                    "shipped theme library is ARM64 and needs glibc 2.17 or older")
    else:
        r.skip("theme", "ARM64 theme tests need aarch64-linux-gnu-gcc, qemu-aarch64 and "
               f"{SYSROOT['arm64']} (Linux, or tools/safe_test_docker.sh on a Mac)")


# --------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sdk", help="use this MPC Plugin SDK folder instead of fetching the pinned one")
    ap.add_argument("--no-build", action="store_true",
                    help="skip the SDK and fresh builds; check only what is committed")
    ap.add_argument("--strict", action="store_true", help="a missing tool fails the run (use in CI)")
    ap.add_argument("--verbose", "-v", action="store_true", help="show every command's output")
    args = ap.parse_args()

    os.makedirs(WORK, exist_ok=True)
    r = Report(args.strict, args.verbose)
    print(f"SHOCKER safe test -- {MOD}\n")

    fresh, sdk = {}, None
    if not args.no_build:
        sdk = get_sdk(args, r)
        if sdk:
            fresh = build_plugins(sdk, r)
            check_params(fresh, r)
            native_host_sim(sdk, fresh, r)
    check_elf(fresh, r)
    if not sdk and os.path.isfile(os.path.join(WORK, "sdk", "tools", "host-sim", "host_sim.cpp")):
        sdk = os.path.join(WORK, "sdk")      # --no-build: reuse the SDK from an earlier run
    if sdk:
        qemu_host_sim(sdk, fresh, r)
    else:
        r.skip("qemu", "needs the SDK's host_sim source (run without --no-build)")
    check_card(r)
    splash_tools(r)
    theme_tests(r)
    return r.summary()


if __name__ == "__main__":
    sys.exit(main())
