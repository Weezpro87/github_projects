# Weez Pop: "Loop"

A 56-second brand film built in code. Plan: `docs/superpowers/specs/2026-12-31-weez-pop-loop-film-design.md`

```bash
python3 relief.py WORK                                   # face relief
python3 mix.py INSTRUMENTAL VOICE.wav VOICE.json OUT.wav  # sound
node film.js WORK FRAMES frames 0/3 wide               # or tall (1080x1920); run 0/3, 1/3 and 2/3 together
python3 assemble.py FRAMES OUT.wav film.mp4
```

WORK holds `relief.bin`, `clips/` (archive footage as frames), `clips.json` and `node_modules/three` 0.170. The song, voice and footage frames are not in this repository.
