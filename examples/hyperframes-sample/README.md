# HyperFrames sample: Weez Beat Tapes (6 s, vertical)

A test render made with the HyperFrames skills in `.claude/skills/`. It's the same promo idea as
[`beat-tape-promo-15s`](../beat-tape-promo-15s), but written in plain HTML + GSAP instead of
React/Remotion. [Watch `sample.mp4`](sample.mp4).

- Weez's painting drifts slowly behind the title (`#bg-wrap` tween).
- The title thumps on every beat at 90 BPM, over the placeholder beat in `assets/beat.wav`.
- The text and the painting are variables (`data-var-text`, `data-var-src`), so you can change them in the HyperFrames desktop app.

```bash
npm run dev      # live preview in the browser
npm run check    # lint and layout check
npm run render   # export MP4
```

Telemetry: run with `HYPERFRAMES_NO_TELEMETRY=1` to keep usage data from going to HeyGen.
Claude sessions in this repo already set it in `.claude/settings.json`.
