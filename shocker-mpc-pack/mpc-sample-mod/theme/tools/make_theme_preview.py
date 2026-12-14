#!/usr/bin/env python3
"""
Before/after previews of the SHOCKER GOLD theme on real MPC Sample screens.

Runs the SAME C colour code the device library uses (src/shocker_color.c),
built for this computer and loaded with ctypes, so the preview is exactly
what the theme does to each pixel -- not a Photoshop guess.

    make -C .. build/libshocker_color_host.so
    python3 make_theme_preview.py

Inputs: tools/preview_inputs/*.png (320x240 stock screens, see NOTICES.md).
Output: theme_preview.png (stock on the left, SHOCKER GOLD on the right).
"""
import ctypes
import os
import struct
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, "..", "build", "libshocker_color_host.so")
INPUTS = os.path.join(HERE, "preview_inputs")
OUT = os.path.join(HERE, "theme_preview.png")


class Palette(ctypes.Structure):
    _fields_ = [("lut", ctypes.c_uint32 * 256), ("keep_alert_red", ctypes.c_int)]


def theme(lib, pal, img):
    w, h = img.size
    rgb = img.convert("RGB").tobytes()
    src = bytearray(w * h * 4)
    for i in range(w * h):
        r, g, b = rgb[3 * i:3 * i + 3]
        struct.pack_into("<I", src, 4 * i, (r << 16) | (g << 8) | b)
    dst = bytearray(w * h * 4)
    sbuf = (ctypes.c_uint8 * len(src)).from_buffer(src)
    dbuf = (ctypes.c_uint8 * len(dst)).from_buffer(dst)
    lib.shocker_map_frame(ctypes.byref(pal), sbuf, w * 4, dbuf, w * 4, w, h)
    out = bytearray(w * h * 3)
    for i in range(w * h):
        (v,) = struct.unpack_from("<I", dst, 4 * i)
        out[3 * i:3 * i + 3] = bytes(((v >> 16) & 255, (v >> 8) & 255, v & 255))
    return Image.frombytes("RGB", (w, h), bytes(out))


def main():
    if not os.path.exists(LIB):
        sys.exit("build the host library first: make -C .. build/libshocker_color_host.so")
    lib = ctypes.CDLL(LIB)
    pal = Palette()
    lib.shocker_palette_init(ctypes.byref(pal), 1)

    names = sorted(f for f in os.listdir(INPUTS) if f.endswith(".png"))
    scale, gap, label = 2, 16, 28
    w, h = 320 * scale, 240 * scale
    sheet = Image.new("RGB", (2 * w + 3 * gap, len(names) * (h + gap + label) + gap), (12, 11, 10))
    d = ImageDraw.Draw(sheet)
    y = gap
    for n in names:
        stock = Image.open(os.path.join(INPUTS, n)).convert("RGB")
        gold = theme(lib, pal, stock)
        d.text((gap, y + 6), f"STOCK  ({n})", fill=(169, 154, 127))
        d.text((2 * gap + w, y + 6), "SHOCKER GOLD", fill=(201, 162, 90))
        y += label
        sheet.paste(stock.resize((w, h), Image.NEAREST), (gap, y))
        sheet.paste(gold.resize((w, h), Image.NEAREST), (2 * gap + w, y))
        y += h + gap
    sheet.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
