# Upstream

Copied from https://github.com/AgriciDaniel/claude-shorts, commit
a369fad9d84287edbb8fa3ab515f268e770f683b. MIT license, see `LICENSE`.

Left out: the repo's install/uninstall scripts, GitHub templates and header image.

Local changes, all small, so the skill runs on current tools (tested Dec 2026 on Python 3.13,
ffmpeg 6.1, mediapipe 1.4, faster-whisper 1.2.1):

1. `SKILL.md` Pre-Flight also looks for the skill in this repo (`<repo>/.claude/skills/shorts`),
   not only in `~/.claude/skills/shorts`.
2. `scripts/face_detector.py` (new): mediapipe 0.10.30+ dropped the legacy `mp.solutions` API the
   upstream scripts use, and those are the only mediapipe builds for Python 3.13+. The new file
   uses the legacy detector when it exists, else OpenCV's Haar face detector.
   `detect_content.py` and `compute_reframe.py` call it instead of `mp.solutions` directly.
3. `requirements.txt` and `setup.sh` pin `av<16`: PyAV 16+ breaks faster-whisper 1.2.1's audio
   loading (`unexpected keyword argument 'metadata_errors'`).
4. `scripts/validate.sh` strips the trailing comma ffprobe 6.1 adds to CSV output, which made
   every correct file fail the resolution and codec checks.

Setup on a new machine: `bash .claude/skills/shorts/setup.sh` (makes `~/.shorts-skill` with
faster-whisper and mediapipe, then runs `npm install` in `remotion/`). ffmpeg and jq are needed.

Known quirk, left as upstream wrote it: `remotion/render.mjs` serves the clips folder on a random
127.0.0.1 port while it renders, without blocking `../` paths. It only listens on this computer and
only during a render.
