# Writes a tiny 8x4 Radiance .hdr used by the tests.
import pathlib
w, h = 8, 4
out = pathlib.Path(__file__).with_name('env.hdr')
out.write_bytes(b"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y %d +X %d\n" % (h, w) + bytes([128, 128, 128, 129]) * (w * h))
