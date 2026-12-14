# Upstream

The nine HyperFrames skills in `.claude/skills/` (figma, hyperframes, hyperframes-cli,
hyperframes-registry, media-use, remotion-to-hyperframes, reverse-any-video, slideshow,
style-sampling) are copied unchanged from https://github.com/heygen-com/hyperframes,
commit f1c6312d0b647f94426a70f409bcb6e103ece2a9, `skills/`. Apache-2.0, see `LICENSE-hyperframes`.

Telemetry is switched off for this repo with `HYPERFRAMES_NO_TELEMETRY=1` and `DO_NOT_TRACK=1`
in `.claude/settings.json`. With telemetry off, the skills also skip their post-render feedback reports.
