#!/usr/bin/env python3
"""Composes the SHOCKER / Weez Pop boot splash at the device's native 320x240,
then converts it to raw XRGB8888 via make_splash.py's verified conversion."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import make_splash

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_PNG = os.path.join(HERE, "shocker_splash_preview.png")
OUT_RAW = os.path.join(HERE, "..", "code", "splash", "shocker_splash.raw")

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
W, H = 320, 240
rng = np.random.default_rng(11)


def gold_gradient(size, top=(247, 223, 151), bottom=(165, 122, 58)):
    w, h = size
    t = np.linspace(0, 1, h).reshape(h, 1)
    row = np.array(top) + (np.array(bottom) - np.array(top)) * t
    return Image.fromarray(np.repeat(row[:, None, :], w, axis=1).astype(np.uint8), "RGB")


def gold_text(img, xy, text, font):
    w, h = img.size
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).text(xy, text, font=font, fill=255)
    img.paste(gold_gradient((w, h)), (0, 0), mask)


def main():
    base = np.zeros((H, W, 3), dtype=np.int16) + np.array((12, 11, 10))
    noise = rng.normal(0, 4, (H, W, 1)).astype(np.int16)
    base = np.clip(base + np.repeat(noise, 3, axis=2), 0, 255).astype(np.uint8)
    img = Image.fromarray(base, "RGB")
    draw = ImageDraw.Draw(img)

    title_font = ImageFont.truetype(FONT_BOLD, 54)
    bbox = draw.textbbox((0, 0), "SHOCKER", font=title_font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx, ty = (W - tw) / 2 - bbox[0], 70
    gold_text(img, (tx, ty), "SHOCKER", title_font)
    draw = ImageDraw.Draw(img)

    rule_y = ty + th + 14
    draw.line([(60, rule_y), (W - 60, rule_y)], fill=(107, 90, 58), width=1)

    sub_font = ImageFont.truetype(FONT_BOLD, 16)
    sub = "WEEZ POP"
    sbbox = draw.textbbox((0, 0), sub, font=sub_font)
    sw = sbbox[2] - sbbox[0]
    draw.text(((W - sw) / 2, rule_y + 10), sub, font=sub_font, fill=(201, 168, 106))

    img.save(OUT_PNG)
    raw = make_splash.to_raw(Image.open(OUT_PNG))
    os.makedirs(os.path.dirname(OUT_RAW), exist_ok=True)
    with open(OUT_RAW, "wb") as f:
        f.write(raw)
    print("wrote", OUT_PNG)
    print("wrote", OUT_RAW, "(%d bytes)" % len(raw))


if __name__ == "__main__":
    main()
