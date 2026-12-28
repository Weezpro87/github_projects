#!/usr/bin/env python3
"""Assemble generated clips into a rough cut timed to a track's BPM.

Usage: python3 rough_cut.py cut.json out.mp4

cut.json:
{
  "bpm": 90,
  "music": "beat.wav",          optional; the cut runs silent without it
  "music_start": 0.0,           where in the track the cut starts (seconds)
  "letterbox": 2.39,            optional; picture aspect inside a 16:9 frame (2.39, 2.0, 1.85)
  "width": 1920, "fps": 24,
  "clips": [
    {"file": "S01_shot01.mp4", "in": 2.0, "beats": 8},
    {"file": "S01_shot02.mp4", "in": 0.5, "beats": 4},
    {"file": "S01_shot03.mp4", "in": 1.0, "beats": 2}
  ]
}

"in" is where to start in the clip (2.0 skips a context shot). "beats" is how
long the shot stays on screen, so every cut lands on a beat. Needs ffmpeg.
"""
import json
import os
import subprocess
import sys


def duration(path):
    return float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
        capture_output=True, text=True, check=True).stdout.strip())


def main(spec_path, out):
    spec = json.load(open(spec_path))
    base = os.path.dirname(os.path.abspath(spec_path))
    beat = 60.0 / float(spec["bpm"])
    W = int(spec.get("width", 1920))
    H = W * 9 // 16
    fps = int(spec.get("fps", 24))
    lb = spec.get("letterbox")
    ph = H if not lb else int(round(W / float(lb) / 2)) * 2  # picture height inside the frame

    inputs, chains, labels = [], [], []
    t = 0.0
    print(f"{'#':>3}  {'cut at':>8}  {'length':>7}  beats  clip")
    for i, c in enumerate(spec["clips"]):
        f = c["file"] if os.path.isabs(c["file"]) else os.path.join(base, c["file"])
        start = float(c.get("in", 0))
        d = float(c["beats"]) * beat
        avail = duration(f) - start
        if avail < d - 1 / fps:
            print(f"  warning: {c['file']} has {avail:.2f}s after its in point, needs {d:.2f}s; "
                  f"the last frame is held", file=sys.stderr)
        inputs += ["-i", f]
        chain = (f"[{i}:v]trim=start={start}:duration={d},setpts=PTS-STARTPTS,"
                 f"tpad=stop_mode=clone:stop_duration={d},trim=duration={d},"
                 f"scale={W}:{ph}:force_original_aspect_ratio=increase,crop={W}:{ph},"
                 f"fps={fps},setsar=1")
        if ph != H:
            chain += f",pad={W}:{H}:0:(oh-ih)/2:black"
        chains.append(chain + f"[v{i}]")
        labels.append(f"[v{i}]")
        print(f"{i + 1:>3}  {t:7.2f}s  {d:6.2f}s  {c['beats']:>5}  {c['file']}")
        t += d

    n = len(spec["clips"])
    graph = ";".join(chains) + ";" + "".join(labels) + f"concat=n={n}:v=1:a=0[v]"
    maps = ["-map", "[v]"]
    music = spec.get("music")
    if music:
        m = music if os.path.isabs(music) else os.path.join(base, music)
        inputs += ["-i", m]
        fade = min(1.5, t / 4)
        graph += (f";[{n}:a]atrim=start={float(spec.get('music_start', 0))}:duration={t},"
                  f"asetpts=PTS-STARTPTS,afade=t=out:st={t - fade}:d={fade}[a]")
        maps += ["-map", "[a]", "-c:a", "aac", "-b:a", "256k"]

    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", graph, *maps,
                    "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", out], check=True)
    print(f"\n{out}: {t:.2f}s, {n} shots, {t / beat:.0f} beats at {spec['bpm']} BPM")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: rough_cut.py cut.json out.mp4")
    main(sys.argv[1], sys.argv[2])
