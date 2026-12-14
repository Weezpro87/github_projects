# Weez Beat Tapes — promo (15 s, vertical)

A 15-second, 1080×1920 promo for Reels, TikTok and Shorts, made with the Remotion skills in this repo (`/remotion-create make a 15-second promo for my new beat tape`). [Watch `promo-15s.mp4`](promo-15s.mp4).

There is also a square 1080×1080 cut of the same promo for the Instagram feed and X: [`promo-15s-square.mp4`](promo-15s-square.mp4). It uses the same scenes; the type and the spectrum bars scale down to fit the shorter frame.

| Time | Scene | What happens |
|---|---|---|
| 0–3 s | Intro | "WEEZ" slams in letter by letter, then "POP BEATS PRESENTS" |
| 3–7 s | Title | "THE NEW / WEEZ BEAT TAPES" stamped on with paint drips |
| 7–11 s | Tracklist | Homebuilt, Douser, Cram, Ounces slide in, one per beat at 90 BPM |
| 11–15 s | Out now | "OUT NOW", "STREAM EVERYWHERE", "Weezpop.com" |

The background is Weez's own painting (`public/painting.jpg`, navy and violet with gold veins). The camera drifts slowly across it for the full 15 seconds (`src/Backdrop.tsx`), and the gold veins brighten on every kick. The bars, the gold glow and the vein lift all react to the actual audio file, not a timer.

## Make it yours

1. **Your beat (still to do):** export a WAV or MP3 from Logic, put it in `public/`, and set `BEAT_SRC` in `src/BeatTapePromo.tsx`. The current `public/beat.wav` is a placeholder 90 BPM boom-bap loop made by `scripts/make-placeholder-beat.py`. If your tempo isn't 90, change the `90` in the tracklist scene (`src/scenes.tsx`) so tracks land on your beats.
2. **Your words:** the artist name, title, volume, track names, platforms and handle are props on each scene in `src/BeatTapePromo.tsx`. You can also edit them in Studio.
3. **Your look:** swap `public/painting.jpg` for any other artwork (set `PAINTING_SRC` in `src/BeatTapePromo.tsx`). The colors in `src/theme.ts` were picked from the painting. The fonts are Permanent Marker for the tags and Anton for the poster type; both ship in `public/fonts`, so renders work offline.

```bash
npm install
npx remotion studio                                       # live preview, edit in the browser
npx remotion render BeatTapePromo15s promo-15s.mp4        # export the vertical cut
npx remotion render BeatTapePromo15sSquare promo-15s-square.mp4   # export the square cut
```
