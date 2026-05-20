#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
DURATION_SEC=5
WIDTH=854
HEIGHT=480

if ! command -v curl >/dev/null; then
  echo "curl is required" >&2
  exit 1
fi
if ! command -v ffmpeg >/dev/null; then
  echo "ffmpeg is required" >&2
  exit 1
fi

download_raw() {
  local url="$1"
  local out="$2"
  echo "Downloading $out"
  curl -fsSL -A "$UA" "$url" -o "$out"
}

make_sample() {
  local raw="$1"
  local out="$2"
  echo "Processing -> $out"
  ffmpeg -hide_banner -loglevel error -y \
    -i "$raw" \
    -t "$DURATION_SEC" \
    -vf "scale=${WIDTH}:${HEIGHT}:force_original_aspect_ratio=decrease,pad=${WIDTH}:${HEIGHT}:(ow-iw)/2:(oh-ih)/2" \
    -c:v libx264 -preset fast -crf 28 -pix_fmt yuv420p \
    -c:a aac -b:a 96k -movflags +faststart \
    "$out"
  rm -f "$raw"
}

# Pexels direct CDN (SD). License: Pexels License (free for commercial use).
# nature_b_roll: coastal walk with visible camera movement
download_raw \
  "https://videos.pexels.com/video-files/5198165/5198165-sd_640_360_25fps.mp4" \
  "_raw_nature.mp4"
make_sample "_raw_nature.mp4" "nature_b_roll.mp4"

# static_talking_head: person on a video call / talking to camera
download_raw \
  "https://videos.pexels.com/video-files/3255275/3255275-sd_640_360_25fps.mp4" \
  "_raw_talking.mp4"
make_sample "_raw_talking.mp4" "static_talking_head.mp4"

# surveillance_static: slow lake walk, minimal motion (reads as static cam)
download_raw \
  "https://videos.pexels.com/video-files/856963/856963-sd_640_360_25fps.mp4" \
  "_raw_surveillance.mp4"
make_sample "_raw_surveillance.mp4" "surveillance_static.mp4"

# Optional extra clips for larger demos
download_raw \
  "https://videos.pexels.com/video-files/3195394/3195394-sd_640_360_25fps.mp4" \
  "_raw_city.mp4"
make_sample "_raw_city.mp4" "pexels_city_walk.mp4"

download_raw \
  "https://videos.pexels.com/video-files/2098989/2098989-sd_640_360_30fps.mp4" \
  "_raw_forest.mp4"
make_sample "_raw_forest.mp4" "pexels_forest_path.mp4"

download_raw \
  "https://videos.pexels.com/video-files/6651483/6651483-sd_640_360_25fps.mp4" \
  "_raw_security.mp4"
make_sample "_raw_security.mp4" "pexels_security_cam.mp4"

echo ""
echo "Bundled samples ready:"
ls -lh nature_b_roll.mp4 static_talking_head.mp4 surveillance_static.mp4
echo ""
echo "Done."
