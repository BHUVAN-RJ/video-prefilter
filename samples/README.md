# Sample clips

Three demo videos (**60 seconds** each, spec filenames):

| File | Content | Expected score |
|------|---------|----------------|
| `nature_b_roll.mp4` | Ocean waves + wave sound | Highest |
| `static_talking_head.mp4` | Person talking to camera | Middle |
| `surveillance_static.mp4` | CCTV-style fixed shot + ambient hum | Lowest |

## Download / refresh

```bash
./download.sh
```

Requires **yt-dlp**, **ffmpeg**, and network access (~2–5 minutes; downloads real A/V from YouTube).

```bash
brew install yt-dlp ffmpeg   # macOS
```

Clips are larger than the original 5s spec (~5–15 MB each) so local scoring runs take longer.

## Quick demo

```bash
video-prefilter run --input samples/ --output ./out
open ./out/report.html
```
