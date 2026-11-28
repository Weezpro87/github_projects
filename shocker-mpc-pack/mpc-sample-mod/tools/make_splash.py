#!/usr/bin/env python3
"""
Convert any image into the MPC Sample's confirmed splash format: 320x240,
raw XRGB8888, little-endian (byte order B,G,R,0 per pixel) -- written
straight to /dev/fb0.

Format confirmed against tools/splash_raw_reference.py (an MIT-licensed
PNG decoder from the orrpunk-art/virtual-mpc-sample emulator project,
whose own docstring traces it to the stock splash path:
/usr/share/akai/splash/mpc-sample.png in the firmware's initramfs).
This script produces byte-identical output to that reference for the
same source image -- see tools/verify_splash_format.py.

Usage: make_splash.py IN.png OUT.raw
"""
import sys
from PIL import Image

W, H = 320, 240


def to_raw(img):
    img = img.convert("RGB")
    canvas = Image.new("RGB", (W, H), (0, 0, 0))
    scale = min(W / img.width, H / img.height)
    nw, nh = max(1, int(img.width * scale)), max(1, int(img.height * scale))
    resized = img.resize((nw, nh), Image.LANCZOS)
    canvas.paste(resized, ((W - nw) // 2, (H - nh) // 2))

    out = bytearray(W * H * 4)
    px = canvas.load()
    i = 0
    for y in range(H):
        for x in range(W):
            r, g, b = px[x, y]
            out[i] = b
            out[i + 1] = g
            out[i + 2] = r
            out[i + 3] = 0
            i += 4
    return bytes(out)


def main():
    img = Image.open(sys.argv[1])
    data = to_raw(img)
    with open(sys.argv[2], "wb") as f:
        f.write(data)
    print("splash: %dx%d, %d bytes" % (W, H, len(data)))


if __name__ == "__main__":
    main()
