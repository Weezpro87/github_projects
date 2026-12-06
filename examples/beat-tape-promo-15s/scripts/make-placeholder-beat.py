"""Writes public/beat.wav: a 15-second, 90 BPM boom-bap placeholder.

Replace public/beat.wav with your own track (export a WAV or MP3 from Logic
and keep the name, or change BEAT_SRC in src/BeatTapePromo.tsx).
"""
import pathlib, wave
import numpy as np

SR, BPM, SECONDS = 44100, 90, 15
n = SR * SECONDS
t = np.arange(n) / SR
out = np.zeros(n)
step = 60 / BPM / 4  # 16th note
rng = np.random.default_rng(7)

def place(sig, start):
    i = int(start * SR)
    end = min(n, i + len(sig))
    out[i:end] += sig[: end - i]

def kick():
    d = np.arange(int(0.45 * SR)) / SR
    freq = 45 + 90 * np.exp(-d * 25)
    return np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-d * 7) * 0.9

def snare():
    d = np.arange(int(0.25 * SR)) / SR
    return (rng.uniform(-1, 1, len(d)) * 0.5 + np.sin(2 * np.pi * 190 * d) * 0.4) * np.exp(-d * 18) * 0.6

def hat(open_=False):
    d = np.arange(int((0.18 if open_ else 0.05) * SR)) / SR
    noise = np.diff(rng.uniform(-1, 1, len(d) + 1))
    return noise * np.exp(-d * (12 if open_ else 70)) * 0.18

KICKS = [0, 7, 10]        # 16th steps in a bar: boom ... b-boom
SNARES = [4, 12]
bars = int(SECONDS / (16 * step)) + 1
for b in range(bars):
    base = b * 16 * step
    for s in range(16):
        at = base + s * step + (0.018 if s % 2 else 0)   # a little swing
        if s in KICKS: place(kick(), at)
        if s in SNARES: place(snare(), at)
        if s % 2 == 0: place(hat(open_=(s == 14)), at)
    # bassline following the kicks
    for s, note in zip(KICKS, [41.2, 41.2, 49.0]):
        d = np.arange(int(step * 3 * SR)) / SR
        place(np.tanh(2 * np.sin(2 * np.pi * note * d)) * np.exp(-d * 2) * 0.35, base + s * step)
    # dusty minor chord pad, one per bar
    d = np.arange(int(16 * step * SR)) / SR
    pad = sum(np.sin(2 * np.pi * f * d) for f in (220.0, 261.6, 329.6, 392.0)) / 4
    place(pad * (1 - np.exp(-d * 3)) * np.exp(-d * 0.4) * 0.12, base)

out += rng.normal(0, 0.004, n)                       # vinyl hiss
fade = int(0.8 * SR); out[-fade:] *= np.linspace(1, 0, fade)
out = out / np.max(np.abs(out)) * 0.89
pcm = (out * 32767).astype(np.int16)
dest = pathlib.Path(__file__).resolve().parent.parent / "public" / "beat.wav"
with wave.open(str(dest), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("wrote", dest)
