# claude-shorts test run

A test of the `/shorts` skill (`.claude/skills/shorts`) on a made-up 90-second "studio talk"
about building a beat on the MPC. The voice is computer text-to-speech over Weez's painting, so
there's no face. The skill treated it as a screen recording and center-cropped it.
[Watch `short_01_tiktok.mp4`](short_01_tiktok.mp4).

What the pipeline did, step by step:

1. **Preflight:** checked the file (91.6 s, 1920×1080, no GPU).
2. **Transcribe:** faster-whisper `small` model, word-level timestamps, 26 s on CPU.
3. **Detect:** classified it as `screen` (no faces found).
4. **Analyze:** Claude scored segments. The pick was 0:26–0:41, "Here's the secret nobody tells
   you", on chopping a sample into 16 pieces. Claude also fixed the names Whisper got wrong
   ("we's beat tapes" → Weez Beat Tapes, "weesepop" → Weezpop, "now sir" → Douser).
5. **Snap:** moved the start to the first word (0:26.9).
6. **Reframe + render:** cropped to 9:16 and rendered the Remotion **bold** captions (ALL CAPS, yellow
   active word) with a hook title on top. 48 s render.
7. **Export + validate:** YouTube, TikTok and Instagram versions all passed (1080×1920, H.264,
   audio present).

On a real talking-to-camera video the face tracker keeps you centered instead.
