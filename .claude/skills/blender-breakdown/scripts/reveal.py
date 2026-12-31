#!/usr/bin/env python3
"""Turn the stage renders into a vertical "from this, to this" breakdown video, cut to a beat.

  python3 reveal.py plan.json renders/ out.mp4 [--bpm 125] [--audio track.wav] [--post-only]

One step lasts one bar, so at 125 BPM a step is 1.92 s. Stage 8 (glow, contrast, vignette, grain)
is made here from stage 7. Needs ffmpeg, numpy and Pillow. See SKILL.md for the plan.json fields.
"""
import argparse
import glob
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FPS, W, H, RATE = 24, 1080, 1920, 44100
FONTS = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../shorts/remotion/public/fonts/Inter-Bold.ttf"),
         "/System/Library/Fonts/Helvetica.ttc", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]


def ease(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def post(img, frame):
    """Stage 8: bloom from the highlights, an S-curve, a vignette and grain that changes every frame."""
    a = np.asarray(img, np.float32) / 255
    bright = Image.fromarray((np.clip(a - 0.55, 0, 1) / 0.45 * 255).astype(np.uint8))
    small = bright.resize((W // 4, H // 4))
    glow = sum(np.asarray(small.filter(ImageFilter.GaussianBlur(r)).resize((W, H)), np.float32) for r in (4, 14, 36)) / 765
    a = 1 - (1 - a) * (1 - np.clip(glow * 0.9, 0, 1))
    a = a + 0.55 * (a * a * (3 - 2 * a) - a)
    y, x = np.mgrid[-1:1:H * 1j, -1:1:W * 1j].astype(np.float32)
    a *= (1 - 0.30 * np.clip((x * x + y * y) / 2, 0, 1) ** 1.3)[..., None]
    a += np.random.default_rng(frame).normal(0, 0.022, (H, W, 1)).astype(np.float32)
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


class Look:
    def __init__(self, font):
        self.path = font or next((f for f in FONTS if os.path.exists(f)), None)
        if not self.path:
            sys.exit("no font found; pass one with \"font\" in plan.json")
        self.cache = {}

    def font(self, size):
        return self.cache.setdefault(size, ImageFont.truetype(self.path, size))

    def text(self, layer, xy, text, size, fill=(255, 255, 255, 255), shadow=True, gradient=None, max_w=W - 120):
        while self.font(size).getlength(text) > max_w and size > 16:
            size -= 2
        f = self.font(size)
        if shadow:
            s = Image.new("RGBA", layer.size)
            ImageDraw.Draw(s).text((xy[0], xy[1] + 3), text, font=f, fill=(0, 0, 0, 190), anchor="mm")
            layer.alpha_composite(s.filter(ImageFilter.GaussianBlur(9)))
        if gradient:
            mask = Image.new("L", layer.size)
            ImageDraw.Draw(mask).text(xy, text, font=f, fill=255, anchor="mm")
            half = f.getlength(text) / 2
            t = np.clip((np.arange(W) - xy[0] + half) / (2 * half), 0, 1)[None, :, None]
            c0, c1 = (np.array(c, np.float32) for c in gradient)
            row = np.broadcast_to(c0 + (c1 - c0) * t, (H, W, 3)).astype(np.uint8)
            layer.paste(Image.fromarray(row).convert("RGBA"), (0, 0), mask)
        else:
            ImageDraw.Draw(layer).text(xy, text, font=f, fill=fill, anchor="mm")
        return size

    def card(self, layer, base, step, total, title, sub, y):
        """Frosted card. It flips to dark text on a pale stage so it stays readable on clay and on night."""
        w = int(max(self.font(82).getlength(title), self.font(34).getlength(sub), 260)) + 110
        w = min(w, W - 80)
        box = ((W - w) // 2, y - 130, (W + w) // 2, y + 130)
        under = base.crop(box).filter(ImageFilter.GaussianBlur(24))
        pale = np.asarray(under.convert("L")).mean() > 135
        tint = Image.new("RGB", under.size, (240, 240, 242) if pale else (12, 16, 20))
        mask = Image.new("L", under.size)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, 259), 44, fill=255)
        layer.paste(Image.blend(under, tint, 0.6).convert("RGBA"), box[:2], mask)
        ink = (24, 24, 28) if pale else (255, 255, 255)
        ImageDraw.Draw(layer).rounded_rectangle(box, 44, outline=(*ink, 60), width=2)
        self.text(layer, (W // 2, y - 80), f"Step {step} of {total}", 32, (*ink, 210), False)
        self.text(layer, (W // 2, y - 8), title, 82, (*ink, 255), False, max_w=w - 60)
        self.text(layer, (W // 2, y + 76), sub, 34, (*ink, 215), False, max_w=w - 60)

    def dots(self, layer, step, total, p):
        w = total * 30 + 60
        d, x, y = ImageDraw.Draw(layer), (W - w) // 2, 236
        d.rounded_rectangle((x, y - 28, x + w, y + 28), 28, fill=(20, 24, 28, 150))
        x += 26
        for i in range(1, total + 1):
            if i == step:
                d.rounded_rectangle((x, y - 7, x + 42, y + 7), 7, fill=(255, 255, 255, 110))
                d.rounded_rectangle((x, y - 7, x + 14 + int(28 * p), y + 7), 7, fill=(255, 255, 255, 255))
                x += 56
            else:
                d.ellipse((x, y - 6, x + 12, y + 6), fill=(255, 255, 255, 230 if i < step else 110))
                x += 27


def wipe(left, right, x):
    x = int(round(x))
    if x <= 0:
        return right.copy()
    if x >= W:
        return left.copy()
    out = right.copy()
    out.paste(left.crop((0, 0, x, H)), (0, 0))
    d = ImageDraw.Draw(out, "RGBA")
    d.rectangle((x - 2, 0, x + 1, H), fill=(255, 255, 255, 230))
    cy = H // 2
    d.ellipse((x - 46, cy - 46, x + 46, cy + 46), fill=(225, 230, 228, 225))
    for s in (-1, 1):
        d.line([(x + s * 12, cy - 13), (x + s * 25, cy), (x + s * 12, cy + 13)], fill=(50, 55, 58, 255), width=6, joint="curve")
    return out


def soundtrack(hits, length, bar, rain_from, quiet):
    """A placeholder bed: a low boom on every reveal, rain that fades up once the storm layers arrive."""
    n = int(length * RATE)
    t, out, rng = np.arange(n) / RATE, np.zeros(n, np.float32), np.random.default_rng(3)
    for h in hits:
        i = int(h * RATE)
        k = np.arange(min(int(1.6 * RATE), n - i)) / RATE
        boom = np.sin(2 * np.pi * (46 * k + 9 * (1 - np.exp(-k * 14)))) * np.exp(-k * 3.6)
        air = np.convolve(rng.normal(0, 1, len(k)), np.ones(24) / 24, "same") * np.exp(-k * 7)
        out[i:i + len(k)] += (0.55 * boom + 0.45 * air).astype(np.float32)
    noise = rng.normal(0, 1, n + 64)
    rain = np.convolve(noise, [1, -0.6, 0.2], "same")[:n] * 0.5 + np.convolve(noise, np.ones(40) / 6, "same")[:n] * 0.3
    level = np.interp(t, [0, quiet - 0.5, quiet, rain_from, rain_from + 3 * bar, length - 0.15, length], [1, 1, 0, 0, 1, 1, 0])
    out += (rain * level * 0.055).astype(np.float32)
    return (np.clip(np.tanh(out * 1.1), -1, 1) * 0.85 * 32767).astype("<i2")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("plan")
    p.add_argument("renders")
    p.add_argument("out")
    p.add_argument("--bpm", type=float)
    p.add_argument("--audio", help="your own track instead of the placeholder hits; it starts at 0:00")
    p.add_argument("--post-only", action="store_true", help="write just the stage 8 still to OUT (a .png or .jpg)")
    a = p.parse_args()
    with open(a.plan) as f:
        plan = json.load(f)
    steps, look = plan["steps"], Look(plan.get("font"))
    bar = 4 * 60 / (a.bpm or plan.get("bpm", 125))
    push = plan.get("push_in", 0.05)

    files = {int(os.path.basename(d)[6:]): sorted(glob.glob(os.path.join(d, "*.png")))
             for d in glob.glob(os.path.join(a.renders, "stage_*"))}
    need = {0, *(s["stage"] for s in steps)} - {8} | {7}
    if need - {k for k, v in files.items() if v}:
        sys.exit(f"missing renders for stages {sorted(need - set(files))} in {a.renders}")
    memo = {}

    def frame(stage, i):
        src = files[7 if stage == 8 else stage]
        key = (stage, i % len(src))
        if key not in memo:
            img = Image.open(src[key[1]]).convert("RGB").resize((W, H), Image.LANCZOS)
            memo[key] = post(img, key[1]) if stage == 8 else img
        return memo[key]

    if a.post_only:
        frame(8, 0).save(a.out)
        return

    # Section starts, on the bar: open, How?, the steps, finale, credit, question.
    how = 1.5 * bar
    first = how + bar / 2
    finale = first + len(steps) * bar
    credit = finale + bar
    ask = credit + 0.75 * bar
    end = ask + 1.25 * bar
    swipe = min(0.55, bar * 0.3)
    warm = ((255, 214, 120), (255, 92, 130))
    raw = a.out + ".wav"
    if a.audio:
        audio = ["-i", a.audio]
    else:
        late = next((i for i, s in enumerate(steps) if s["stage"] >= 5), len(steps) - 1)
        pcm = soundtrack([0, how, *(first + i * bar for i in range(len(steps))), finale, ask], end, bar, first + late * bar, how)
        with open(raw, "wb") as f:
            f.write(pcm.tobytes())
        audio = ["-f", "s16le", "-ar", str(RATE), "-ac", "1", "-i", raw]
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", *audio, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", str(plan.get("crf", 19)),
                            "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-t", f"{end:.3f}",
                            "-movflags", "+faststart", a.out], stdin=subprocess.PIPE)
    total = int(end * FPS)
    for i in range(total):
        t, layer, alpha = i / FPS, Image.new("RGBA", (W, H)), 1.0
        toy, final = frame(0, i), frame(8, i)
        fade = lambda t0, d=0.25: ease((t - t0) / d)
        if t < how:                                               # split screen, then the toy side takes over
            img = wipe(toy, final, W * (0.5 + 0.5 * ease((t - how + swipe) / swipe)))
            if t < how - swipe:
                head = plan["opening"]
                look.text(layer, (W // 2, 235), head["title"], 58)
                look.text(layer, (W // 2, 310), head["sub"], 34)
                look.text(layer, (W // 4, 1190), "From this", 82, max_w=W // 2 - 70)
                look.text(layer, (3 * W // 4, 1190), "to this.", 82, gradient=warm, max_w=W // 2 - 70)
                look.text(layer, (W // 2, 1515), head["badge"], 32)
        elif t < first:
            img, alpha = toy.copy(), fade(how, 0.15)
            look.text(layer, (W // 2, 300), "How?", 150)
            look.text(layer, (W // 2, 430), f"In {len(steps)} steps.", 56)
        elif t < finale:                                          # each new stage enters from the left
            n = int((t - first) / bar + 1e-6)
            step, u = steps[n], t - first - n * bar
            old = frame(steps[n - 1]["stage"] if n else 0, i)
            img = wipe(frame(step["stage"], i), old, W * ease(u / swipe))
            look.card(layer, img, n + 1, len(steps), step["title"], step["sub"], 1250)
            look.dots(layer, n + 1, len(steps), u / bar)
            alpha = fade(first + n * bar, 0.2)
        elif t < credit:
            img, alpha = final.copy(), fade(finale)
            look.text(layer, (W // 2, 330), "to this.", 210, gradient=warm)
        elif t < ask:
            img, alpha = final.copy(), fade(credit)
            look.text(layer, (W // 2, 1230), plan["credit"]["title"], 58)
            look.text(layer, (W // 2, 1310), plan["credit"]["sub"], 34)
        else:                                                     # the question that earns comments
            img, alpha = wipe(toy, final, W * 0.5 * ease((t - ask) / swipe)), fade(ask)
            for k, line in enumerate(plan["question"]):
                look.text(layer, (W // 2, 290 + 118 * k), line, 104)
            d, half = ImageDraw.Draw(layer), (len(steps) + 1) // 2
            hot = int((t - ask) / (end - ask) * len(steps))
            for k, s in enumerate(steps):
                x, y = 45 + (k // half) * (W // 2), 1040 + (k % half) * 108
                d.rounded_rectangle((x, y, x + W // 2 - 90, y + 86), 43, fill=(250, 250, 250, 245) if k == hot else (14, 20, 28, 165))
                size = 38
                while look.font(size).getlength(f"{k + 1}  {s['title']}") > W // 2 - 150:
                    size -= 2
                d.text((x + 32, y + 43), f"{k + 1}  {s['title']}", font=look.font(size), anchor="lm",
                       fill=(20, 22, 26, 255) if k == hot else (255, 255, 255, 255))
        if push:                                                  # slow push-in on the picture, never on the text
            z = 1 + push * i / total
            cw, ch = W / z, H / z
            img = img.resize((W, H), Image.BICUBIC, box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2))
        if alpha < 1:
            layer.putalpha(layer.getchannel("A").point(lambda v: int(v * alpha)))
        img.paste(layer, (0, 0), layer)
        enc.stdin.write(img.tobytes())
    enc.stdin.close()
    code = enc.wait()
    if os.path.exists(raw):
        os.remove(raw)
    if code:
        sys.exit("ffmpeg failed")
    print(f"{a.out}: {end:.2f} s, one step every {bar:.2f} s")


if __name__ == "__main__":
    main()
