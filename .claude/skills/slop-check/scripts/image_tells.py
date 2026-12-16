#!/usr/bin/env python3
"""Measure a few of the tells that give an AI still away. Hints, not verdicts:
always look at the image too.

Usage: python3 image_tells.py image.png [more images...]

  depth      Is everything equally sharp? Real lenses leave some of the frame soft.
  neon       Share of the frame in saturated magenta/purple/cyan, the cyberpunk tell.
  clipping   Blown highlights (waxy, shiny skin often clips).

Calibrated on the workshop's examples: real film frames scored 48-207x on depth,
the AI examples 5-12x. Flat light, halos, waxy skin and mush are not measured
reliably by numbers; judge those by eye.
"""
import sys

import numpy as np
from PIL import Image


def gray(img):
    return np.asarray(img.convert("L"), dtype=np.float32)


def sharpness_tiles(g, n=6):
    lap = np.abs(g[1:-1, 1:-1] * 4 - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:])
    h, w = lap.shape
    return np.array([[lap[i * h // n:(i + 1) * h // n, j * w // n:(j + 1) * w // n].var()
                      for j in range(n)] for i in range(n)])


def check(path):
    img = Image.open(path).convert("RGB")
    img.thumbnail((1600, 1600))
    g = gray(img)
    out = []

    # Depth: ratio of sharpest to softest tiles. Real film frames with a
    # focused subject scored 48x and up; deep-focus AI frames 5-12x.
    tiles = np.sort(sharpness_tiles(g).ravel())
    k = max(1, len(tiles) // 6)
    ratio = (tiles[-k:].mean() + 1) / (tiles[:k].mean() + 1)
    verdict = ("everything in focus: no depth" if ratio < 15 else
               "some depth, could be shallower" if ratio < 30 else "ok")
    out.append(("depth", f"sharp/soft ratio {ratio:.0f}x", verdict))

    # Neon: saturated pixels with hues in magenta/purple/cyan.
    hsv = np.asarray(img.convert("HSV"), dtype=np.float32)
    hue, sat, val = hsv[..., 0] * 360 / 255, hsv[..., 1] / 255, hsv[..., 2] / 255
    neon = ((sat > 0.5) & (val > 0.35) & (((hue > 250) & (hue < 345)) | ((hue > 165) & (hue < 215)))).mean()
    flag = neon > 0.02
    out.append(("neon", f"{neon * 100:.1f}% of frame", "neon/cyberpunk colour reads as AI" if flag else "ok"))

    # Clipping
    clip = (g > 250).mean()
    flag = clip > 0.02
    out.append(("clipping", f"{clip * 100:.1f}% blown", "blown highlights: check for waxy, shiny skin" if flag else "ok"))

    print(f"\n{path}")
    for name, value, verdict in out:
        mark = "  " if verdict == "ok" else "! "
        print(f"{mark}{name:9} {value:45} {verdict}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for p in sys.argv[1:]:
        check(p)
