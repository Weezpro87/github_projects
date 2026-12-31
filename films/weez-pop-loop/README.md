# Weez Pop "Loop" film

Button stills. Needs Python with numpy, scipy, opencv, Pillow; Node with Playwright; and `three` 0.170 installed in the work folder.

```bash
python3 relief.py WORK
node still.js WORK rise,red,macro 2
python3 finish.py IN.png OUT.png FRAME   # resize 2x renders to 1920x1080 first
```

Design: `docs/superpowers/specs/2026-12-31-weez-pop-loop-film-design.md`
