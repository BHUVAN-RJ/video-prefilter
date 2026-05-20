# Sample clips

This folder is meant to hold three small demo videos (each under 2 MB):

| File | Expected content |
|------|------------------|
| `static_talking_head.mp4` | Webcam-style talking head (mid score) |
| `nature_b_roll.mp4` | Outdoor B-roll with camera movement (highest score) |
| `surveillance_static.mp4` | Locked-off camera, minimal motion (lowest score) |

Bundled clips are created by `download.sh` (Pexels, trimmed to 5s / 480p).

## Quick demo

```bash
video-prefilter run --input samples/ --output ./out
open ./out/report.html
```

## Download / refresh clips

```bash
./download.sh
```

This fetches the three bundled samples plus a few extra Pexels clips for larger demos. Requires `curl`, `ffmpeg`, and network access.
