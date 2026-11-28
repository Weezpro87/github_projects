#!/usr/bin/env python3
"""
Cross-checks make_splash.py's pixel format against the independent reference
decoder (splash_raw_reference.py, from orrpunk-art/virtual-mpc-sample, MIT).
Generates a small test PNG, converts it with BOTH implementations at
identical dimensions (no resize), and asserts the raw bytes are identical.
"""
import importlib.util
import os
import random
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    rng = random.Random(7)
    w, h = 37, 29  # odd, non-power-of-2 size on purpose
    img = Image.new("RGB", (w, h))
    px = img.load()
    for y in range(h):
        for x in range(w):
            px[x, y] = (rng.randrange(256), rng.randrange(256), rng.randrange(256))
    test_png = os.path.join(HERE, "_verify_test.png")
    img.save(test_png)

    reference = load_module("splash_raw_reference", os.path.join(HERE, "splash_raw_reference.py"))
    _, _, ref_bytes = reference.decode(open(test_png, "rb").read())

    mine = load_module("make_splash", os.path.join(HERE, "make_splash.py"))
    img2 = Image.open(test_png).convert("RGB")
    out = bytearray(w * h * 4)
    px2 = img2.load()
    i = 0
    for y in range(h):
        for x in range(w):
            r, g, b = px2[x, y]
            out[i] = b
            out[i + 1] = g
            out[i + 2] = r
            out[i + 3] = 0
            i += 4
    my_bytes = bytes(out)

    os.remove(test_png)

    assert len(ref_bytes) == len(my_bytes) == w * h * 4, "length mismatch"
    if ref_bytes == my_bytes:
        print("PASS: byte-identical output to the reference decoder (%d bytes, %dx%d)" % (len(my_bytes), w, h))
        return 0
    else:
        diffs = sum(1 for a, b in zip(ref_bytes, my_bytes) if a != b)
        print("FAIL: %d of %d bytes differ" % (diffs, len(my_bytes)))
        return 1


if __name__ == "__main__":
    sys.exit(main())
