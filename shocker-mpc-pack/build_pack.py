#!/usr/bin/env python3
"""
Builds the SHOCKER MPC pack: four genre kits (Trap, Boom Bap, Lo-Fi, Drill),
each with 12 original one-shot drums (synthesized from scratch, no
copyrighted samples), a best-effort MPC drum program (.xpm) per genre, a
printable pad-map cheat sheet, starter-pattern templates, and logo art.
Run this first, then build_academy.py to generate the interactive tutorial.
"""
import os
import json
import wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SR = 44100
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "SHOCKER")
rng = np.random.default_rng(42)

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
if not os.path.exists(FONT_BOLD):
    FONT_BOLD = "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"


# ---------- low-level DSP helpers (no scipy, so hand-rolled) ----------

def one_pole_lowpass(x, cutoff_hz):
    a = np.exp(-2 * np.pi * cutoff_hz / SR)
    y = np.zeros_like(x)
    prev = 0.0
    for i in range(len(x)):
        prev = (1 - a) * x[i] + a * prev
        y[i] = prev
    return y


def one_pole_highpass(x, cutoff_hz):
    return x - one_pole_lowpass(x, cutoff_hz)


def exp_env(n, tau_samples):
    t = np.arange(n)
    return np.exp(-t / max(tau_samples, 1))


def noise(n):
    return rng.uniform(-1, 1, n)


def bitcrush(x, bits=8):
    levels = 2 ** bits
    return np.round(x * levels) / levels


def decimate_hold(x, factor=3):
    y = x.copy()
    for i in range(0, len(x), factor):
        j = min(i + factor, len(x))
        y[i:j] = x[i]
    return y


def wobble(x, depth=0.004, rate_hz=3.5):
    n = len(x)
    if n < 4:
        return x
    t = np.arange(n) / SR
    lfo = 1.0 + depth * np.sin(2 * np.pi * rate_hz * t)
    src_idx = np.cumsum(lfo)
    src_idx *= (n - 1) / src_idx[-1]
    return np.interp(src_idx, np.arange(n), x)


def vinyl_crackle(n, density=0.0025, hiss=0.015):
    x = noise(n) * hiss
    mask = rng.uniform(0, 1, n) < density
    x[mask] += rng.uniform(-1, 1, int(mask.sum())) * 0.5
    return x


def normalize(x, peak=0.95):
    m = np.max(np.abs(x)) + 1e-9
    return (x / m) * peak


def master(x, target_rms=0.18, peak=0.95):
    """Match perceived loudness across the kit, then a gentle safety ceiling."""
    rms = np.sqrt(np.mean(x ** 2)) + 1e-9
    x = x * (target_rms / rms)
    x = np.tanh(x * 1.05)
    return normalize(x, peak)


def fade_tail(x, tail=64):
    if len(x) > tail:
        x[-tail:] *= np.linspace(1, 0, tail)
    return x


def stereo_from_mono(x, width_ms=0.0):
    """Haas-style widening for mids/highs only; width_ms=0 keeps low end mono
    so kicks/808s don't smear in a mix."""
    if width_ms <= 0:
        return x, x.copy()
    d = max(1, int(SR * width_ms / 1000))
    right = np.zeros_like(x)
    right[d:] = x[:len(x) - d]
    right[:d] = x[:d] * 0.6
    return x, right


def genre_post(x, g):
    if g.get("vinyl"):
        n = len(x)
        x = x + vinyl_crackle(n, density=0.002, hiss=0.01) * 0.1
    b = g["brightness"]
    if b < 1.0:
        x = one_pole_lowpass(x, 2800 * b + 1200)
    else:
        x = x + one_pole_highpass(x, 4200) * (b - 1.0) * 0.5
    if g.get("lofi"):
        x = decimate_hold(x, factor=3)
        x = bitcrush(x, bits=8)
        x = wobble(x)
    return np.tanh(x * g["drive"])


def write_wav(path, x, width_ms=0.0):
    x = fade_tail(master(x))
    left, right = stereo_from_mono(x, width_ms)
    pcm = np.empty(len(left) * 2, dtype=np.int16)
    pcm[0::2] = (left * 32767).astype(np.int16)
    pcm[1::2] = (right * 32767).astype(np.int16)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "w") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(pcm.tobytes())


# ---------- base one-shot generators (parameterized per genre) ----------

def gen_kick(decay_s=0.09, f_start=155, f_end=38, click=0.5):
    dur = int(SR * max(decay_s * 4.5, 0.18))
    t = np.arange(dur) / SR
    freq = f_end + (f_start - f_end) * np.exp(-t * (5 / decay_s))
    phase = 2 * np.pi * np.cumsum(freq) / SR
    tone = np.sin(phase) * exp_env(dur, SR * decay_s)
    clk = one_pole_highpass(noise(dur), 1500) * exp_env(dur, SR * 0.0015)
    return tone + clk * click


def gen_snare(decay_s=0.03, body_freq=185, hp=900):
    dur = int(SR * decay_s * 7)
    t = np.arange(dur) / SR
    body = np.sin(2 * np.pi * body_freq * t) * exp_env(dur, SR * decay_s)
    hiss = one_pole_highpass(noise(dur), hp) * exp_env(dur, SR * decay_s * 1.7)
    return body * 0.6 + hiss


def gen_clap():
    dur = int(SR * 0.3)
    x = np.zeros(dur)
    for o in (0, 12, 24, 40):
        s = int(SR * o / 1000)
        n = dur - s
        burst = one_pole_highpass(noise(n), 1200) * exp_env(n, SR * 0.012)
        x[s:] += burst * 0.8
    tail = one_pole_highpass(noise(dur), 1000) * exp_env(dur, SR * 0.06)
    return x + tail * 0.4


def gen_hat(dur_s=0.045, hp=6000):
    dur = int(SR * dur_s)
    return one_pole_highpass(noise(dur), hp) * exp_env(dur, SR * dur_s / 6)


def gen_hat_roll(count=4, gap_ms=65, hp=6500):
    gap = int(SR * gap_ms / 1000)
    total = gap * count + int(SR * 0.05)
    x = np.zeros(total)
    for i in range(count):
        hit = gen_hat(dur_s=0.05, hp=hp) * (0.6 + 0.4 * i / max(count - 1, 1))
        s = i * gap
        x[s:s + len(hit)] += hit
    return x


def gen_bass(f_start=85, f_end=32, dur_s=0.5, drive=1.4):
    dur = int(SR * dur_s * 1.3)
    t = np.arange(dur) / SR
    freq = f_end + (f_start - f_end) * np.exp(-t * (6 / dur_s))
    phase = 2 * np.pi * np.cumsum(freq) / SR
    x = np.sin(phase) * exp_env(dur, SR * dur_s * 0.35)
    return np.tanh(x * drive)


def gen_perc_wood():
    dur = int(SR * 0.09)
    t = np.arange(dur) / SR
    tone = np.sin(2 * np.pi * 620 * t) * exp_env(dur, SR * 0.01)
    click = noise(dur) * exp_env(dur, SR * 0.003)
    return tone * 0.8 + click * 0.4


def gen_perc_conga():
    dur = int(SR * 0.16)
    t = np.arange(dur) / SR
    freq = 340 * np.exp(-t * 6)
    phase = 2 * np.pi * np.cumsum(freq) / SR
    return np.sin(phase) * exp_env(dur, SR * 0.045)


def gen_fx_impact(size=1.0):
    dur = int(SR * 1.2 * size)
    t = np.arange(dur) / SR
    thump = np.sin(2 * np.pi * (60 * np.exp(-t * 4)) * t) * exp_env(dur, SR * 0.25)
    hit = noise(dur) * exp_env(dur, SR * 0.03)
    tail = np.zeros(dur)
    delay = int(SR * 0.09)
    for rep in range(1, 6):
        d = delay * rep
        if d >= dur:
            break
        tail[d:] += hit[:dur - d] * 0.5 * (0.5 ** rep)
    return np.tanh(thump * 1.1 + hit * 0.6 + tail)


def gen_fx_riser():
    dur = int(SR * 1.5)
    t = np.arange(dur) / SR
    amp = (t / t[-1]) ** 1.5
    base = noise(dur)
    sweep_hz = 300 + 6000 * (t / t[-1]) ** 2
    tone = np.sin(2 * np.pi * np.cumsum(sweep_hz) / SR) * 0.3
    return one_pole_highpass((base * 0.5 + tone) * amp, 400)


def gen_vinyl_loop(dur_s=2.0):
    n = int(SR * dur_s)
    t = np.arange(n) / SR
    crackle = vinyl_crackle(n, density=0.0018, hiss=0.05)
    amp = 1.0 + 0.05 * np.sin(2 * np.pi * 0.7 * t)
    return one_pole_lowpass(crackle * amp, 9000)


# ---------- genre definitions ----------

GENRES = {
    "Trap": dict(bpm=140, drive=1.3, brightness=1.15, lofi=False, vinyl=False,
                 color=(196, 123, 54),
                 kick=dict(decay_s=0.07, f_start=160, f_end=35, click=0.6),
                 kick_alt=dict(decay_s=0.05, f_start=190, f_end=42, click=0.7),
                 snare=dict(decay_s=0.025, body_freq=195, hp=950),
                 bass=dict(f_start=85, f_end=32, dur_s=0.55, drive=1.5),
                 roll=dict(count=4, gap_ms=55),
                 texture="riser"),
    "BoomBap": dict(bpm=92, drive=1.0, brightness=0.7, lofi=False, vinyl=True,
                     color=(199, 161, 92),
                     kick=dict(decay_s=0.14, f_start=140, f_end=45, click=0.3),
                     kick_alt=dict(decay_s=0.11, f_start=130, f_end=50, click=0.25),
                     snare=dict(decay_s=0.04, body_freq=175, hp=800),
                     bass=dict(f_start=70, f_end=45, dur_s=0.3, drive=1.15),
                     roll=dict(count=2, gap_ms=85),
                     texture="vinyl_loop"),
    "LoFi": dict(bpm=75, drive=0.85, brightness=0.5, lofi=True, vinyl=True,
                 color=(79, 115, 150),
                 kick=dict(decay_s=0.13, f_start=130, f_end=45, click=0.2),
                 kick_alt=dict(decay_s=0.1, f_start=120, f_end=48, click=0.18),
                 snare=dict(decay_s=0.045, body_freq=165, hp=750),
                 bass=dict(f_start=65, f_end=42, dur_s=0.32, drive=1.0),
                 roll=dict(count=2, gap_ms=95),
                 texture="vinyl_loop"),
    "Drill": dict(bpm=142, drive=1.4, brightness=1.05, lofi=False, vinyl=False,
                   color=(124, 69, 158),
                   kick=dict(decay_s=0.06, f_start=170, f_end=28, click=0.7),
                   kick_alt=dict(decay_s=0.045, f_start=200, f_end=34, click=0.75),
                   snare=dict(decay_s=0.02, body_freq=205, hp=1000),
                   bass=dict(f_start=95, f_end=24, dur_s=0.9, drive=1.6),
                   roll=dict(count=6, gap_ms=45),
                   texture="impact"),
}

CATEGORY_OF = {
    "KICK": "Kicks", "KICK_ALT": "Kicks",
    "SNARE": "SnaresClaps", "CLAP": "SnaresClaps",
    "HAT_CLOSED": "Hats", "HAT_OPEN": "Hats", "HAT_ROLL": "Hats",
    "BASS": "Bass808",
    "PERC1": "PercsFX", "PERC2": "PercsFX", "FX": "PercsFX", "TEXTURE": "PercsFX",
}

WIDTH_MS = {
    "KICK": 0, "KICK_ALT": 0, "SNARE": 0, "CLAP": 8,
    "HAT_CLOSED": 0, "HAT_OPEN": 6, "HAT_ROLL": 4,
    "BASS": 0, "PERC1": 0, "PERC2": 0, "FX": 12, "TEXTURE": 10,
}

PAD_COLOR = {
    "Kicks": (201, 117, 43), "SnaresClaps": (212, 175, 106),
    "Hats": (47, 125, 122), "Bass808": (107, 78, 158),
    "PercsFX": (140, 59, 82),
}
LUXURY_BG = (12, 11, 10)
LUXURY_INK = (238, 232, 219)


def build_genre_kit(name, g):
    out = {}
    out["KICK"] = gen_kick(**g["kick"])
    out["KICK_ALT"] = gen_kick(**g["kick_alt"])
    out["SNARE"] = gen_snare(**g["snare"])
    out["CLAP"] = gen_clap()
    out["HAT_CLOSED"] = gen_hat(0.045, 6000 if not g["lofi"] else 5000)
    out["HAT_OPEN"] = gen_hat(0.3, 5500 if not g["lofi"] else 4500)
    out["HAT_ROLL"] = gen_hat_roll(**g["roll"])
    out["BASS"] = gen_bass(**g["bass"])
    out["PERC1"] = gen_perc_wood()
    out["PERC2"] = gen_perc_conga()
    out["FX"] = gen_fx_impact(size=1.2 if g["texture"] == "impact" else 1.0)
    if g["texture"] == "riser":
        out["TEXTURE"] = gen_fx_riser()
    elif g["texture"] == "impact":
        out["TEXTURE"] = gen_fx_impact(size=1.6)
    else:
        out["TEXTURE"] = gen_vinyl_loop(2.0)

    sample_info = []
    genre_dir = os.path.join(ROOT, name)
    for pad_name, x in out.items():
        x = genre_post(x, g)
        cat = CATEGORY_OF[pad_name]
        rel = os.path.join("Samples", cat, "SHOCKER_%s_%s.WAV" % (name.upper(), pad_name))
        path = os.path.join(genre_dir, rel)
        write_wav(path, x, width_ms=WIDTH_MS[pad_name])
        sample_info.append(dict(pad=pad_name, category=cat, rel_path=rel.replace(os.sep, "/"), path=path))
        print("wrote", path)
    return sample_info


# ---------- XPM drum program (best-effort; see README for guaranteed fallback) ----------

XPM_TEMPLATE = """<?xml version="1.0" encoding="UTF-8"?>
<MPCVObject>
  <Version>
    <File_Version>2.1</File_Version>
    <Application>MPC-V</Application>
    <Application_Version>2.9.0</Application_Version>
    <Platform>Linux</Platform>
  </Version>
  <Program type="Drum">
    <ProgramName>{program_name}</ProgramName>
    <ProgramPads count="128">
{pads}
    </ProgramPads>
  </Program>
</MPCVObject>
"""

PAD_TEMPLATE = """      <ProgramPad number="{pad_num}">
        <SampleName>{sample_name}</SampleName>
        <SampleFile>{rel_path}</SampleFile>
        <Layers>
          <Layer number="0">
            <SampleName>{sample_name}</SampleName>
            <SampleFile>{rel_path}</SampleFile>
            <VelStart>0</VelStart>
            <VelEnd>127</VelEnd>
          </Layer>
        </Layers>
      </ProgramPad>"""


def build_xpm(genre_name, sample_info):
    pads_xml = []
    for i, s in enumerate(sample_info):
        rel = "../" + s["rel_path"]
        pads_xml.append(PAD_TEMPLATE.format(pad_num=i, sample_name=s["pad"], rel_path=rel))
    xml = XPM_TEMPLATE.format(program_name="SHOCKER %s" % genre_name.upper(), pads="\n".join(pads_xml))
    path = os.path.join(ROOT, genre_name, "Programs", "SHOCKER_%s.xpm" % genre_name.upper())
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(xml)
    print("wrote", path)


# ---------- pad-map cheat sheet ----------

def gold_gradient(size, top=(247, 223, 151), bottom=(165, 122, 58)):
    w, h = size
    t = np.linspace(0, 1, h).reshape(h, 1)
    row = np.array(top) + (np.array(bottom) - np.array(top)) * t
    arr = np.repeat(row[:, None, :], w, axis=1).astype(np.uint8)
    return Image.fromarray(arr, "RGB")


def gold_text(img, xy, text, font, shadow=True):
    """Draws text filled with a champagne-gold vertical gradient and a soft drop shadow."""
    from PIL import ImageFilter
    W, H = img.size
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).text(xy, text, font=font, fill=255)
    if shadow:
        shadow_mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(shadow_mask).text((xy[0] + 4, xy[1] + 6), text, font=font, fill=140)
        shadow_mask = shadow_mask.filter(ImageFilter.GaussianBlur(6))
        img.paste(Image.new("RGB", (W, H), (0, 0, 0)), (0, 0), shadow_mask)
    grad = gold_gradient((W, H))
    img.paste(grad, (0, 0), mask)


def film_grain(size, amount=10):
    w, h = size
    noise = rng.normal(0, amount, (h, w, 1)).astype(np.int16)
    noise = np.repeat(noise, 3, axis=2)
    return noise


def build_padmap(genre_name, sample_info, color):
    W, H = 1400, 1100
    base = np.zeros((H, W, 3), dtype=np.int16) + np.array(LUXURY_BG)
    base = np.clip(base + film_grain((W, H), 4), 0, 255).astype(np.uint8)
    img = Image.fromarray(base, "RGB")
    draw = ImageDraw.Draw(img)

    title_font = ImageFont.truetype(FONT_BOLD, 50)
    rule_y = 124
    draw.line([(40, rule_y), (W - 40, rule_y)], fill=(107, 90, 58), width=2)
    gold_text(img, (40, 44), "SHOCKER", title_font, shadow=False)
    draw = ImageDraw.Draw(img)
    label_font_sm = ImageFont.truetype(FONT_BOLD, 28)
    tag = "%s · PAD MAP" % genre_name.upper()
    draw.text((42, 96), tag, font=label_font_sm, fill=(168, 150, 110))

    cols, rows = 4, 3
    margin = 40
    gap = 20
    top = 170
    cell_w = (W - margin * 2 - gap * (cols - 1)) / cols
    cell_h = (H - top - margin - gap * (rows - 1)) / rows
    label_font = ImageFont.truetype(FONT_BOLD, 28)
    name_font = ImageFont.truetype(FONT_BOLD, 21)

    for i, s in enumerate(sample_info):
        r, c = divmod(i, cols)
        x0 = margin + c * (cell_w + gap)
        y0 = top + r * (cell_h + gap)
        x1, y1 = x0 + cell_w, y0 + cell_h
        cell_color = PAD_COLOR.get(s["category"], (90, 90, 90))
        draw.rounded_rectangle([x0, y0, x1, y1], radius=10, fill=cell_color)
        draw.rounded_rectangle([x0, y0, x1, y1], radius=10, outline=(201, 168, 106), width=1)
        pad_label = "A%d" % (i + 1)
        draw.text((x0 + 16, y0 + 12), pad_label, font=label_font, fill=(20, 18, 16))
        short = s["pad"].replace("_", " ")
        bbox = draw.textbbox((0, 0), short, font=name_font)
        tw = bbox[2] - bbox[0]
        draw.text((x0 + (cell_w - tw) / 2, y1 - 42), short, font=name_font, fill=LUXURY_INK)

    path = os.path.join(ROOT, genre_name, "SHOCKER_%s_PADMAP.png" % genre_name.upper())
    img.save(path)
    print("wrote", path)


# ---------- logo ----------

def build_logo():
    W, H = 1200, 600
    base = np.zeros((H, W, 3), dtype=np.int16) + np.array(LUXURY_BG)
    yy, xx = np.mgrid[0:H, 0:W]
    cx, cy = W / 2, H * 0.42
    dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / (W * 0.65)
    vignette = np.clip(1 - dist * 0.45, 0.55, 1.0)[:, :, None]
    base = base * vignette
    base = np.clip(base + film_grain((W, H), 5), 0, 255).astype(np.uint8)
    img = Image.fromarray(base, "RGB")
    draw = ImageDraw.Draw(img)

    font = ImageFont.truetype(FONT_BOLD, 150)
    text = "SHOCKER"
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx, ty = (W - tw) / 2 - bbox[0], (H - th) / 2 - bbox[1] - 30
    gold_text(img, (tx, ty), text, font)
    draw = ImageDraw.Draw(img)

    rule_w = tw * 0.42
    rule_y = ty + th + 36
    draw.line([(W / 2 - rule_w / 2, rule_y), (W / 2 - 20, rule_y)], fill=(165, 139, 85), width=1)
    draw.line([(W / 2 + 20, rule_y), (W / 2 + rule_w / 2, rule_y)], fill=(165, 139, 85), width=1)

    sub_font = ImageFont.truetype(FONT_BOLD, 30)
    sub = "M P C   K I T   C O L L E C T I O N   ·   M A D E   F O R   W E E Z"
    sbbox = draw.textbbox((0, 0), sub, font=sub_font)
    sw = sbbox[2] - sbbox[0]
    draw.text(((W - sw) / 2, rule_y + 14), sub, font=sub_font, fill=(201, 168, 106))
    path = os.path.join(ROOT, "Shocker_Logo.png")
    img.save(path)
    print("wrote", path)


# ---------- starter-pattern templates (also usable on their own) ----------

LANES = ["KICK", "SNARE", "CLAP", "HAT_CLOSED", "HAT_OPEN", "BASS"]

TEMPLATES = {
    "Trap": [
        dict(name="Basic Trap", bpm=140,
             steps={"KICK": [0, 6, 10], "CLAP": [4, 12],
                    "HAT_CLOSED": [s for s in range(16) if s != 14], "HAT_OPEN": [14],
                    "BASS": [0, 10]},
             tip="Claps land on 2 & 4, hats run dense 16ths with one open-hat accent, "
                 "and the 808 doubles the kick so the low end locks together."),
        dict(name="Triplet Pocket", bpm=145,
             steps={"KICK": [0, 7, 10], "CLAP": [4, 12],
                    "HAT_CLOSED": [0, 2, 4, 6, 8, 10, 12, 14], "HAT_OPEN": [3, 11],
                    "BASS": [0, 7]},
             tip="Sparser hats leave room for a HAT_ROLL one-shot from the pad grid — "
                 "drop it right before the clap for a classic trap fill."),
    ],
    "BoomBap": [
        dict(name="Classic Boom Bap", bpm=92,
             steps={"KICK": [0, 10], "SNARE": [4, 12],
                    "HAT_CLOSED": [0, 2, 4, 6, 8, 10, 12, 14], "BASS": [0]},
             tip="Boom bap lives in the swing. Keep hats on straight 8ths and let the "
                 "kick/snare talk — the low end stays mono so it hits hard on anything."),
        dict(name="Dusty Swing", bpm=90,
             steps={"KICK": [0, 6, 10], "SNARE": [4, 12],
                    "HAT_CLOSED": [0, 2, 4, 6, 8, 10, 12, 14], "BASS": [0, 6]},
             tip="Programmed straight here — nudge the second kick a touch late in "
                 "MPC's timing correction and you'll feel real human swing."),
    ],
    "LoFi": [
        dict(name="Chill", bpm=75,
             steps={"KICK": [0, 9], "SNARE": [4, 12], "HAT_CLOSED": [0, 4, 8, 12], "BASS": [0]},
             tip="Lo-fi wants empty space. Fewer hats, a soft snare, and layer the "
                 "TEXTURE one-shot underneath the loop for that dusty bed."),
        dict(name="Dusty Off-Beat", bpm=70,
             steps={"KICK": [0, 10], "SNARE": [4, 12], "HAT_CLOSED": [2, 6, 10, 14], "BASS": [0]},
             tip="Hats land off the downbeat instead of on it — that's what gives "
                 "lo-fi its head-nod laziness."),
    ],
    "Drill": [
        dict(name="Slide", bpm=142,
             steps={"KICK": [0, 10], "CLAP": [4, 12],
                    "HAT_CLOSED": list(range(16)), "BASS": [0, 10]},
             tip="Drill 808s glide between notes instead of retriggering — fewer, "
                 "longer bass hits, and let the pitch slide do the movement."),
        dict(name="Triplet Fill", bpm=140,
             steps={"KICK": [0, 7, 10], "CLAP": [4, 12],
                    "HAT_CLOSED": [0, 1, 2, 4, 5, 6, 8, 9, 10, 12, 13, 14], "BASS": [0, 7]},
             tip="Dense triplet-feel hats plus a sliding 808 is the UK drill signature — "
                 "grab a HAT_ROLL for fills between phrases."),
    ],
}


def write_templates():
    tdir = os.path.join(ROOT, "Templates")
    os.makedirs(tdir, exist_ok=True)
    manifest = {}
    for genre, temps in TEMPLATES.items():
        manifest[genre] = temps
        gdir = os.path.join(tdir, genre)
        os.makedirs(gdir, exist_ok=True)
        for t in temps:
            path = os.path.join(gdir, t["name"].replace(" ", "_") + ".json")
            with open(path, "w") as f:
                json.dump({"lanes": LANES, **t}, f, indent=2)
            print("wrote", path)
    with open(os.path.join(tdir, "all_templates.json"), "w") as f:
        json.dump(manifest, f, indent=2)
    return manifest


def main():
    os.makedirs(ROOT, exist_ok=True)
    kit_index = {}
    for name, g in GENRES.items():
        info = build_genre_kit(name, g)
        build_xpm(name, info)
        build_padmap(name, info, g["color"])
        kit_index[name] = dict(bpm=g["bpm"], color=g["color"], samples=info)
    build_logo()
    templates = write_templates()
    with open(os.path.join(ROOT, "kit_index.json"), "w") as f:
        json.dump({"genres": {k: {"bpm": v["bpm"], "color": v["color"],
                                   "samples": v["samples"]} for k, v in kit_index.items()},
                   "templates": templates, "lanes": LANES}, f, indent=2)
    print("done")


if __name__ == "__main__":
    main()
