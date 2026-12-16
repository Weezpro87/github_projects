#!/usr/bin/env bash
# Cut the context shot off the start of a generated clip.
# Usage: trim_context.sh in.mp4 [out.mp4] [seconds=2]
# Re-encodes so the cut lands on the exact frame, not the nearest keyframe.
set -euo pipefail
in="${1:?usage: trim_context.sh in.mp4 [out.mp4] [seconds]}"
out="${2:-${in%.*}_trimmed.mp4}"
secs="${3:-2}"
ffmpeg -v error -y -ss "$secs" -i "$in" -c:v libx264 -crf 16 -preset medium -pix_fmt yuv420p -c:a aac -b:a 256k "$out"
echo "$out"
