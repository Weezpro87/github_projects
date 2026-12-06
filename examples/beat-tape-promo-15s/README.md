# Weez Beat Tapes — promo (15 s, vertical)

A 15-second, 1080×1920 promo for Reels, TikTok and Shorts, made with the Remotion skills in this repo (`/remotion-create make a 15-second promo for my new beat tape`). [Watch `promo-15s.mp4`](promo-15s.mp4).

| Time | Scene | What happens |
|---|---|---|
| 0–3 s | Intro | "WEEZ" slams in letter by letter, then "POP BEATS PRESENTS" |
| 3–7 s | Title | "THE NEW / WEEZ BEAT TAPES" stamped on with paint drips |
| 7–11 s | Tracklist | Homebuilt, Douser, Cram, Ounces slide in, one per beat at 90 BPM |
| 11–15 s | Out now | "OUT NOW", "STREAM EVERYWHERE", "WEEZ POP BEATS" |

The spectrum bars and the pink glow behind the text react to the actual audio file, not a timer.

## Make it yours

1. **Your beat:** export a WAV or MP3 from Logic, put it in `public/`, and set `BEAT_SRC` in `src/BeatTapePromo.tsx`. The current `public/beat.wav` is a placeholder 90 BPM boom-bap loop made by `scripts/make-placeholder-beat.py`. If your tempo isn't 90, change the `90` in the tracklist scene (`src/scenes.tsx`) so tracks land on your beats.
2. **Your words:** the artist name, title, volume, track names, platforms and handle are props on each scene in `src/BeatTapePromo.tsx`. You can also edit them in Studio.
3. **Your look:** colors live in `src/theme.ts`, and so do the fonts: Permanent Marker for the tags, Anton for the poster type.

```bash
npm install
npx remotion studio                                       # live preview, edit in the browser
npx remotion render BeatTapePromo15s promo-15s.mp4        # export
```
