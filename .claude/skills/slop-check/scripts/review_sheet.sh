#!/usr/bin/env bash
# Make a contact sheet of a generated clip for review: evenly spaced frames,
# each stamped with its time, so problems can be named by timestamp.
# Usage: review_sheet.sh clip.mp4 [out.png] [frames=12]
set -euo pipefail
in="${1:?usage: review_sheet.sh clip.mp4 [out.png] [frames]}"
out="${2:-${in%.*}_review.png}"
n="${3:-12}"
dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$in")
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
font=$(fc-match -f '%{file}' sans 2>/dev/null || true)
for i in $(seq 0 $((n - 1))); do
  t=$(awk -v d="$dur" -v i="$i" -v n="$n" 'BEGIN{printf "%.2f", (i + 0.5) * d / n}')
  label=$(awk -v t="$t" 'BEGIN{printf "%.1fs", t}')
  vf="scale=480:-2"
  [ -n "$font" ] && vf="$vf,drawtext=fontfile=$font:text=$label:x=10:y=10:fontsize=26:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=6"
  ffmpeg -v error -y -ss "$t" -i "$in" -frames:v 1 -vf "$vf" "$tmp/$(printf %03d "$i").png"
done
cols=4; rows=$(( (n + cols - 1) / cols ))
ffmpeg -v error -y -pattern_type glob -i "$tmp/*.png" -vf "tile=${cols}x${rows}:padding=6:color=black" "$out"
echo "$out"
