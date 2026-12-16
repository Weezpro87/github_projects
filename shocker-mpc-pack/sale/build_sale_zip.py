#!/usr/bin/env python3
"""Build the customer download for SHOCKER from ../SD_CARD_READY.

Copies the SD card package, makes it buyer-ready (commercial license in each
plugin.json, buyer-facing kit README line, LICENSE.txt at the card root),
and writes dist/SHOCKER_by_WeezPop_MPC_Sample_v<version>.zip.

Nothing in ../SD_CARD_READY is changed. Plugin binaries are copied as-is.
"""
import json
import os
import shutil
import sys
import zipfile

VERSION = "1.0.0"
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "SD_CARD_READY")
STAGE = os.path.join(HERE, "build", "SHOCKER_by_WeezPop_MPC_Sample")
DIST = os.path.join(HERE, "dist")
ZIP_NAME = "SHOCKER_by_WeezPop_MPC_Sample_v%s.zip" % VERSION

PLUGINS = ["SHOCKER FX", "SHOCKER MOD", "SHOCKER STUTTER"]


def main():
    shutil.rmtree(os.path.join(HERE, "build"), ignore_errors=True)
    shutil.copytree(SRC, STAGE)

    # 1. plugin.json said "MIT" (would let anyone redistribute for free).
    for name in PLUGINS:
        pj = os.path.join(STAGE, "VST2 Plugins", "Weez Pop - VST - " + name, "plugin.json")
        with open(pj) as f:
            data = json.load(f)
        data["license"] = "Commercial - see LICENSE.txt"
        data["url"] = data.get("url") or "https://weezpop.com"
        with open(pj, "w") as f:
            json.dump(data, f, indent=2)
            f.write("\n")

    # 2. Kit README was written to Weez personally; make it buyer-facing.
    readme = os.path.join(STAGE, "SHOCKER", "README.md")
    with open(readme) as f:
        text = f.read()
    text = text.replace("Made for Weez. Four original", "By Weez Pop. Four original", 1)
    with open(readme, "w") as f:
        f.write(text)

    # 3. Buyer license at the card root, listed in the install guide.
    inst = os.path.join(STAGE, "README_INSTALL.txt")
    with open(inst) as f:
        t = f.read()
    t = t.replace("README_INSTALL.txt         this file\n",
                  "README_INSTALL.txt         this file\nLICENSE.txt                what you can and can't do with this pack\n", 1)
    t = t.replace("       README_INSTALL.txt\n", "       README_INSTALL.txt\n       LICENSE.txt\n", 1)
    with open(inst, "w") as f:
        f.write(t)
    shutil.copy(os.path.join(HERE, "LICENSE.txt"), os.path.join(STAGE, "LICENSE.txt"))

    # 4. Zip with the card-root files at the top level of the archive,
    #    skipping OS junk. autorun.sh keeps its executable bit.
    os.makedirs(DIST, exist_ok=True)
    out = os.path.join(DIST, ZIP_NAME)
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for root, dirs, files in os.walk(STAGE):
            dirs.sort()
            for fn in sorted(files):
                if fn in (".DS_Store", "Thumbs.db") or fn.startswith("._"):
                    continue
                full = os.path.join(root, fn)
                arc = os.path.relpath(full, STAGE)
                z.write(full, arc)
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
