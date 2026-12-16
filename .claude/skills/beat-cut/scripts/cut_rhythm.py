#!/usr/bin/env python3
"""Measure the cutting rhythm of a reference film, trailer or music video.

Usage: python3 cut_rhythm.py reference.mp4 [--bpm 90] [--threshold 0.3] [--min 0.4]

Prints every shot's length, the average, and how the pace changes across the
piece in quarters. With --bpm it also gives each shot's length in beats, so you
can copy a film's rhythm onto your own track. Needs ffmpeg on the PATH.

Cuts shorter than --min seconds are merged (flashes and flares are not cuts).
"""
import argparse
import re
import subprocess


def detect(path, threshold):
    dur = float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
        capture_output=True, text=True, check=True).stdout.strip())
    log = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", path, "-vf",
         f"scale=320:-2,select='gt(scene,{threshold})',showinfo", "-an", "-f", "null", "-"],
        capture_output=True, text=True).stderr
    cuts = [float(t) for t in re.findall(r"pts_time:([0-9.]+)", log)]
    return dur, cuts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--bpm", type=float)
    ap.add_argument("--threshold", type=float, default=0.3)
    ap.add_argument("--min", type=float, default=0.4)
    a = ap.parse_args()

    dur, cuts = detect(a.video, a.threshold)
    bounds = [0.0]
    for c in cuts:
        if c - bounds[-1] >= a.min:
            bounds.append(c)
    if dur - bounds[-1] < a.min and len(bounds) > 1:
        bounds.pop()
    bounds.append(dur)
    shots = [(s, e - s) for s, e in zip(bounds, bounds[1:])]

    beat = 60 / a.bpm if a.bpm else None
    print(f"{a.video}: {dur:.1f} s, {len(shots)} shots, average {dur / len(shots):.2f} s")
    print()
    for i, (start, length) in enumerate(shots, 1):
        extra = f"  {length / beat:4.1f} beats" if beat else ""
        print(f"  {i:3}  {start:6.2f}s  {length:5.2f}s{extra}")
    print("\nPace by quarter (average shot length):")
    for q in range(4):
        lo, hi = dur * q / 4, dur * (q + 1) / 4
        qs = [l for s, l in shots if lo <= s < hi]
        if qs:
            avg = sum(qs) / len(qs)
            extra = f" = {avg / beat:.1f} beats" if beat else ""
            print(f"  Q{q + 1} {lo:5.1f}-{hi:5.1f}s  {len(qs):3} shots  {avg:.2f} s{extra}")


if __name__ == "__main__":
    main()
