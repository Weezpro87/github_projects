#!/usr/bin/env python3
"""Draw a top-down shot map: clock face, location, anchor, characters and camera path.

Usage: python3 shot_map.py shot.json map.png

Positions are given as a clock hour (12 = top of the map, 3 = right) and a
distance from the centre, where 0 is the centre and 1 is the location's edge.
The same shot.json feeds blender-previz/scripts/previz.py.
"""
import json
import math
import sys

from PIL import Image, ImageDraw, ImageFont

W = H = 1200
CX, CY = W // 2, H // 2 + 10
R = 330  # pixels for distance 1.0 (the location's edge)

BG = (14, 15, 17)
PANEL = (24, 26, 29)
RING = (40, 43, 47)
FLOOR = (52, 26, 22)
TEXT = (210, 212, 215)
DIM = (120, 124, 130)
ANCHOR = (230, 46, 52)
CAM = (212, 255, 64)
CHAR = (120, 190, 255)


def font(size):
    return ImageFont.load_default(size=size)


def xy(clock, dist):
    a = math.radians(clock * 30 - 90)
    return CX + math.cos(a) * dist * R, CY + math.sin(a) * dist * R


def path_points(waypoints, direction):
    """Interpolate between clock/distance waypoints in polar space, so moving
    around the set draws an arc. direction: 'cw' or 'ccw'."""
    pts = []
    for (c0, d0), (c1, d1) in zip(waypoints, waypoints[1:]):
        delta = (c1 - c0) % 12
        if direction == "ccw" and delta:
            delta -= 12
        steps = max(8, int(abs(delta) * 10 + abs(d1 - d0) * 20))
        for i in range(steps):
            t = i / steps
            pts.append(xy(c0 + delta * t, d0 + (d1 - d0) * t))
    pts.append(xy(*waypoints[-1]))
    return pts


def dashed(draw, pts, color, width=6, dash=18, gap=14):
    on, left = True, dash
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        seg = math.hypot(x1 - x0, y1 - y0)
        pos = 0.0
        while pos < seg:
            step = min(left, seg - pos)
            if on:
                a, b = pos / seg, (pos + step) / seg
                draw.line([(x0 + (x1 - x0) * a, y0 + (y1 - y0) * a),
                           (x0 + (x1 - x0) * b, y0 + (y1 - y0) * b)], fill=color, width=width)
            pos += step
            left -= step
            if left <= 0:
                on = not on
                left = dash if on else gap


def arrowhead(draw, tip, frm, color, size=28):
    ang = math.atan2(tip[1] - frm[1], tip[0] - frm[0])
    pts = [tip] + [(tip[0] - size * math.cos(ang + s), tip[1] - size * math.sin(ang + s)) for s in (0.45, -0.45)]
    draw.polygon(pts, fill=color)


def pill(draw, x, y, text, fill, fg, size=28):
    f = font(size)
    l, t, r, b = draw.textbbox((0, 0), text, font=f)
    pad = 14
    w, h = r - l + pad * 2, b - t + pad
    draw.rounded_rectangle([x, y, x + w, y + h], radius=h // 2, fill=fill)
    draw.text((x + pad - l, y + pad // 2 - t), text, font=f, fill=fg)


def label_near(draw, x, y, text, fill, fg):
    # Put the label on the outer side of the point so it does not cover the set.
    dx = 24 if x >= CX else -24
    f = font(28)
    l, _, r, _ = draw.textbbox((0, 0), text, font=f)
    w = r - l + 28
    lx = x + dx if dx > 0 else x + dx - w
    pill(draw, lx, y - 22, text, fill, fg)


def main(spec_path, out_path):
    spec = json.load(open(spec_path))
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([30, 30, W - 30, H - 30], radius=36, fill=PANEL)

    d.text((70, 60), spec.get("title", "Shot map"), font=font(44), fill=TEXT)
    loc = spec.get("location", {})
    if loc.get("name"):
        d.text((70, 118), loc["name"], font=font(28), fill=DIM)

    # Clock face
    d.ellipse([CX - R - 70, CY - R - 70, CX + R + 70, CY + R + 70], fill=RING)
    for h in range(1, 13):
        x, y = xy(h, (R + 105) / R)
        f = font(30)
        l, t, r, b = d.textbbox((0, 0), str(h), font=f)
        d.text((x - (r - l) / 2 - l, y - (b - t) / 2 - t), str(h), font=f, fill=DIM)

    # Location floor
    if loc.get("shape", "circle") == "rect":
        d.rounded_rectangle([CX - R, CY - R * 0.7, CX + R, CY + R * 0.7], radius=20, fill=FLOOR)
    else:
        d.ellipse([CX - R, CY - R, CX + R, CY + R], fill=FLOOR)

    # Anchor
    a = spec.get("anchor")
    if a:
        x, y = xy(a["clock"], a["dist"])
        sq = Image.new("RGBA", (56, 40), ANCHOR + (255,))
        sq = sq.rotate(-a.get("rotation", 20), expand=True)
        img.paste(sq, (int(x - sq.width / 2), int(y - sq.height / 2)), sq)
        label_near(d, x, y, a["name"], (60, 62, 66), TEXT)

    # Characters (blocking)
    for c in spec.get("characters", []):
        x, y = xy(c["clock"], c["dist"])
        if "facing" in c:
            fx, fy = xy(c["facing"], 1.0) if isinstance(c["facing"], (int, float)) else (CX, CY)
            ang = math.atan2(fy - y, fx - x)
            tip = (x + math.cos(ang) * 46, y + math.sin(ang) * 46)
            d.line([(x, y), tip], fill=CHAR, width=5)
            arrowhead(d, tip, (x, y), CHAR, 18)
        d.ellipse([x - 16, y - 16, x + 16, y + 16], fill=CHAR)
        label_near(d, x, y, c["name"], (30, 50, 70), CHAR)

    # Camera path
    cam = spec["camera"]
    wps = [(p["clock"], p["dist"]) for p in cam["path"]]
    pts = path_points(wps, cam.get("direction", "cw"))
    dashed(d, pts, CAM)
    arrowhead(d, pts[-1], pts[-6] if len(pts) > 6 else pts[0], CAM)
    sx, sy = pts[0]
    d.ellipse([sx - 16, sy - 16, sx + 16, sy + 16], outline=CAM, width=6)
    label_near(d, sx, sy, "Camera start", CAM, (10, 10, 10))
    ex, ey = pts[-1]
    look = cam.get("end_look")
    label_near(d, ex, ey, "Camera end" + (f": looks at {look}" if look else ""), (60, 62, 66), CAM)

    # Footer notes
    notes = []
    if cam.get("height"):
        notes.append(f"Height: {cam['height']}")
    if cam.get("lens_mm"):
        notes.append(f"Lens: {cam['lens_mm']} mm")
    if cam.get("seconds"):
        notes.append(f"Move: {cam['seconds']} s")
    d.text((70, H - 100), "Map" + ("   ·   " + "   ·   ".join(notes) if notes else ""), font=font(30), fill=DIM)

    img.save(out_path)
    print(out_path)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: shot_map.py shot.json map.png")
    main(sys.argv[1], sys.argv[2])
