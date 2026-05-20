#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

DURATION_SEC=60
WIDTH=854
HEIGHT=480

# YouTube sources with real synced A/V (see SOURCES.md).
URL_NATURE="https://www.youtube.com/watch?v=-NSmLFJ_ztU"
URL_TALKING="https://www.youtube.com/watch?v=VNkaGh7wQt0"
URL_SURVEILLANCE="https://www.youtube.com/watch?v=-wJtzkkzIVo"

if ! command -v yt-dlp >/dev/null; then
  echo "yt-dlp is required (brew install yt-dlp or pip install yt-dlp)" >&2
  exit 1
fi
if ! command -v ffmpeg >/dev/null; then
  echo "ffmpeg is required" >&2
  exit 1
fi

mean_volume_db() {
  local file="$1"
  ffmpeg -hide_banner -i "$file" -af volumedetect -f null - 2>&1 \
    | awk -F': ' '/mean_volume/ { print $2; exit }' \
    | tr -d ' dB'
}

assert_audible() {
  local file="$1"
  local label="$2"
  local mean
  mean=$(mean_volume_db "$file")
  if [[ -z "$mean" ]] || awk "BEGIN { exit !($mean < -50) }"; then
    echo "ERROR: $label has no usable audio (mean=${mean:-unknown} dB): $file" >&2
    exit 1
  fi
  echo "  audio OK (${mean} dB mean)"
}

source_duration() {
  ffprobe -v error -show_entries format=duration -of csv=p=0 "$1"
}

download_yt() {
  local url="$1"
  local out_template="$2"
  echo "Downloading: $url"
  yt-dlp \
    -f "bv*[height<=720]+ba/b[height<=720]" \
    --merge-output-format mp4 \
    --no-playlist \
    -o "$out_template" \
    "$url"
}

resolve_raw_mp4() {
  local prefix="$1"
  local match
  match=$(compgen -G "${prefix}."* 2>/dev/null | head -1 || true)
  if [[ -z "$match" || ! -f "$match" ]]; then
    echo "ERROR: expected download ${prefix}.* not found" >&2
    exit 1
  fi
  if [[ "$match" != "${prefix}.mp4" ]]; then
    mv -f "$match" "${prefix}.mp4"
  fi
  echo "${prefix}.mp4"
}

# Trim to DURATION_SEC; loop short sources so nature can stay the approved clip.
trim_video_only() {
  local raw="$1"
  local out="$2"
  local ss="${3:-0}"
  local src_dur
  src_dur=$(source_duration "$raw")
  echo "Trimming -> $out (${DURATION_SEC}s video only from ${ss}s, source=${src_dur}s)"
  ffmpeg -hide_banner -loglevel error -y \
    -ss "$ss" -i "$raw" \
    -t "$DURATION_SEC" \
    -vf "scale=${WIDTH}:${HEIGHT}:force_original_aspect_ratio=decrease,pad=${WIDTH}:${HEIGHT}:(ow-iw)/2:(oh-ih)/2" \
    -c:v libx264 -preset fast -crf 28 -pix_fmt yuv420p \
    -an -movflags +faststart \
    "$out"
}

trim_with_audio() {
  local raw="$1"
  local out="$2"
  local ss="${3:-0}"
  local src_dur
  src_dur=$(source_duration "$raw")
  echo "Trimming -> $out (${DURATION_SEC}s from ${ss}s, source=${src_dur}s)"

  if awk "BEGIN { exit !($src_dur < $DURATION_SEC) }"; then
    local loops
    loops=$(awk "BEGIN { print int(($DURATION_SEC / $src_dur) + 0.999) }")
    echo "  (looping short source ${loops}x to reach ${DURATION_SEC}s)"
    ffmpeg -hide_banner -loglevel error -y \
      -stream_loop "$((loops - 1))" -ss "$ss" -i "$raw" \
      -t "$DURATION_SEC" \
      -vf "scale=${WIDTH}:${HEIGHT}:force_original_aspect_ratio=decrease,pad=${WIDTH}:${HEIGHT}:(ow-iw)/2:(oh-ih)/2" \
      -c:v libx264 -preset fast -crf 28 -pix_fmt yuv420p \
      -c:a aac -b:a 128k -ar 16000 -ac 1 \
      -movflags +faststart \
      "$out"
  else
    ffmpeg -hide_banner -loglevel error -y \
      -ss "$ss" -i "$raw" \
      -t "$DURATION_SEC" \
      -vf "scale=${WIDTH}:${HEIGHT}:force_original_aspect_ratio=decrease,pad=${WIDTH}:${HEIGHT}:(ow-iw)/2:(oh-ih)/2" \
      -c:v libx264 -preset fast -crf 28 -pix_fmt yuv420p \
      -c:a aac -b:a 128k -ar 16000 -ac 1 \
      -movflags +faststart \
      "$out"
  fi
  rm -f "$raw"
}

rm -f pexels_*.mp4 _raw_*.mp4 nature_b_roll.mp4 static_talking_head.mp4 surveillance_static.mp4

# --- nature_b_roll.mp4 (same ocean-waves clip, extended to 60s) ---
download_yt "$URL_NATURE" "_raw_nature.%(ext)s"
resolve_raw_mp4 "_raw_nature" >/dev/null
assert_audible "_raw_nature.mp4" "nature"
trim_with_audio "_raw_nature.mp4" "nature_b_roll.mp4" "0"

# --- static_talking_head.mp4 (person speaking to camera) ---
download_yt "$URL_TALKING" "_raw_talking.%(ext)s"
resolve_raw_mp4 "_raw_talking" >/dev/null
assert_audible "_raw_talking.mp4" "talking head"
trim_with_audio "_raw_talking.mp4" "static_talking_head.mp4" "0"

# --- surveillance_static.mp4 (CCTV sample; export without audio — typical for silent feeds) ---
download_yt "$URL_SURVEILLANCE" "_raw_surveillance.%(ext)s"
surv_raw=$(resolve_raw_mp4 "_raw_surveillance")
trim_video_only "$surv_raw" "surveillance_static.mp4" "0"
rm -f "$surv_raw"

echo ""
echo "Bundled samples (${DURATION_SEC}s each):"
for f in nature_b_roll.mp4 static_talking_head.mp4 surveillance_static.mp4; do
  if [[ ! -f "$f" ]]; then
    echo "  MISSING $f" >&2
    exit 1
  fi
  dur=$(source_duration "$f")
  audio=$(ffprobe -v error -select_streams a -show_entries stream=codec_type -of csv=p=0 "$f" 2>/dev/null | head -1 || true)
  if [[ -n "$audio" ]]; then
    mean=$(mean_volume_db "$f")
    echo "  $f  duration=${dur}s  audio=yes  mean=${mean}dB"
  else
    echo "  $f  duration=${dur}s  audio=no"
  fi
done
echo ""
echo "See samples/SOURCES.md for attribution."
echo "Done."
