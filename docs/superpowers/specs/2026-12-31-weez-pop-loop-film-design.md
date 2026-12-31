# Weez Pop brand film: "Loop"

About 55 s, 1920x1080, 24 fps. Story and button idea approved by Weez on 2026-12-31. He approved the rendered button the same day, as it is.

## Intent
One feeling, one idea: everybody starts a beat, almost nobody finishes one. Weez Pop is where a generation finishes its first record. Tagline: "Press play."

## Goals
- Teach one word: **loop**, an idea somebody started and never finished.
- Make the button the most memorable thing in the film. If it is not, start over.

## Never
Features, the book, product screens, fake UI, stock footage, purple, rainbow gradients, wobbly graph lines, random glitches, holds over 1.5 s. Red appears only on the button.

## Story
| Time | Picture | Narrator |
|---|---|---|
| 0-8 s | "The Things People Want" (1948, Prelinger, public domain) on a glowing CRT | The film's own dialogue |
| 8-17 s | Real 2001 newsgroup post, "what is a sampler?", cursor lands on it, other real posts strobe, counter runs | "People have always asked how to make music." / "Today, everybody has a studio." |
| 17-30 s | Galaxy of real old posts, one snaps to a white outline with a "loop" chip, archival hands | "Most of them start. Then they stop." / "We call that a loop." / "Take by take. Tape by tape. Night by night." |
| 30 s | Button rises from black, rim light first, colourless. Flat grey line | "Weez Pop finishes the loop." / "This is how you make beats alone." |
| Drop | Button turns red on the exact frame. Curve, waveform with comet head, platform strikes, loop breaking open, hyperspace through the posts | "And this... is with Weez Pop." / "Every loop, finished." |
| End | One cream frame on the kick, then logo and weezpop.com in silence | "Stop making loops. Start finishing beats." / "Press play." / "Weez Pop is live." |

## Music and timing
"Leonardo Life" by Weez Pop (2023, 3:10), 80.99 BPM measured on the full song. The bass is nearly silent for 8 bars, then enters at 23.80 s. The song starts at 9.74 s in the film, straight after the 1948 line, so the drop lands on frame 805 (33.54 s). The cream frame falls on the kick 7 bars later (54.28 s), then silence to 56.5 s. Cut on the beat (17.8 frames) and half-beat (8.9 frames). An instrumental separated from the track sits under the narrator. The waveform in the drop is drawn from the track. `mix.py` builds this and writes `timing.json`.

The song, the separated parts and the narrator recordings stay out of this public repository.

## Narrator
Weez's own voice, at his request: generated with Chatterbox (MIT licence, run locally) from his vocals on the song. He can replace it with a straight recording at any time.

## Old posts
Real Usenet posts from archive.org (usenet-alt collection), 2000-2002. Names and emails are never shown. This replaces the old web page, because the Wayback Machine refuses connections from the build machine.

## Button
Face traced from the clean turnaround sheet as a height map, displaced into a three.js cap with a clearcoat, in a brushed-metal ring. One bright stud in his left ear. A small play triangle sits under the chin. Cover red.

## Approaches
1. **Code-built film (chosen, from Weez's brief):** one HTML file, every frame computed from time, finished in numpy. Exact and repeatable.
2. AI video: faster, but text, logo and timing drift.
3. Blender: best lighting, but splits the film across two tools.

## Cold open line
"Successful selling in this business or any other isn't all just a matter of natural ability or the will to win. It takes a lot of hard work, study, practice." The Things People Want, 112.80-122.55 s, archive.org/details/ThingsPe1948. The clip is 9.75 s, so the open runs about 2 s longer than the brief unless the first words are trimmed.

## Rules
- Counters use real, sourced numbers, or they are cut.
- Names, emails and phone numbers in old posts are blurred.
- The brand stays hidden until the button rises at 30 s.
- No Akai or MPC branding on screen.

## Numbers on screen
| Counter | Source |
|---|---|
| 106,000 new songs a day | Luminate 2025 year-end report, average new ISRCs delivered to streaming daily |
| 253,000,000 songs out in the world | ISRCs tracked by Luminate in 2025, via CD Baby's DIY Musician |
| YouTube, 20,000,000 videos uploaded a day | YouTube press page |
| Instagram, 3,000,000,000 people a month | Meta, September 2025 |
| TikTok, 1,000,000,000 people a month | TikTok, 2021, its last official figure |
| Spotify, 788,000,000 people a month | Spotify Q3 2026 results |

X, Reddit and LinkedIn from the first brief gave way to places where music lives. None of these numbers are claims about Weez Pop.

## Footage
"The Things People Want" (1948) and "The Sound and the Story" (1956), both marked public domain by the Internet Archive. The 1956 film's own title card says "All Rights Reserved", so confirm its status before paid advertising.

## Build
`relief.py` makes the face, `film.html` is the whole picture as `seek(t)`, `film.js` renders frames, `finish.py` and `assemble.py` add the film look and encode. `mix.py` builds the sound.
