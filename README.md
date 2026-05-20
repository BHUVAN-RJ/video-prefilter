# video-prefilter

`video-prefilter` is a cheap, opinionated pre-filter for video datasets. Point it at a folder of videos and it scores each one on content density, using audio activity, motion, scene structure, and sharpness. The intent is to make expensive downstream filters (CLIP embeddings, aesthetics models, human review) only see candidates that are worth looking at.

## Why this exists

At scale, you cannot run every model on every frame of every upload. Curation pipelines stay tractable when cheap signals run first and expensive signals run only on survivors. A surprising amount of low-value footage is obvious from simple AV statistics: silence, static cameras, extreme blur, or pathological edit rates. Wiring those checks into a repeatable tool is the primitive this repo demonstrates. It is intentionally small: one machine, one thread, hardcoded thresholds, and JSON you can inspect in a browser.

## Install and quickstart

```bash
git clone <your-repo-url>
cd video-prefilter
pip install -e ".[dev]"
video-prefilter run --input samples/ --output ./out
open ./out/report.html
```

Requirements: Python 3.11+, `ffmpeg` and `ffprobe` on your `PATH`.

Add the three demo clips described in `samples/README.md` before running on `samples/`.

## CLI

```bash
video-prefilter score <input_folder> [--output ./prefilter-output] [--config path.toml]
video-prefilter report <results_folder> [--output ./report.html] [--top N]
video-prefilter run <input_folder>   # score + report
```

Only files directly in the input folder are processed (no recursion). Unsupported or corrupt files are logged and skipped.

## How it works

For each video the pipeline:

1. Probes metadata with `ffprobe`.
2. Detects scene boundaries with PySceneDetect (`ContentDetector`, threshold 27).
3. Builds a frame sampling plan: one frame per second plus scene boundaries (deduped within 0.5s, max 300 frames).
4. Extracts frames and 16 kHz mono audio with a small number of `ffmpeg` calls.
5. Computes four signals, normalizes each to 0–1, and combines them with configurable weights.

| Signal | What it catches | What it misses |
|--------|-----------------|----------------|
| Audio RMS | Silence, dead air, flat audio beds | Visual-only content, subtle speech in noise |
| Optical flow | Static cameras, slideshows, locked-off shots | Fast cuts with little pixel motion, text slides |
| Scene cuts | Unedited surveillance vs heavily edited ads | Ambiguous middle ground (long interviews vs B-roll) |
| Sharpness | Blur, heavy compression, out-of-focus capture | Intentionally soft aesthetic footage |

Final score = weighted average (default weights: audio 0.30, flow 0.30, cuts 0.15, sharpness 0.25).

### What signals are NOT in here and why

- **CLIP / embedding similarity** — needs a GPU and a model; belongs after cheap gates.
- **Aesthetics models** — same cost profile; useful once the corpus is already narrowed.
- **OCR / text detection** — valuable for slides and captions, but not free at scale.

Normalization uses fixed thresholds in `config.default.toml`, not per-corpus percentiles. Tuning those thresholds on a representative slice of your data is the obvious next step.

## At petabyte scale

This tool runs in-memory on a few dozen videos on a laptop. To run on millions of hours of video, you'd want each signal computed as an independent stage in a distributed job (Spark, Ray, or a custom orchestrator), with the cheapest signals running first so expensive signals never see candidates that already failed cheap ones. The per-video JSON schema is intentionally flat so it can be loaded directly into an OLAP table (DuckDB locally, Snowflake or BigQuery at scale) for slicing across the corpus. Human-in-the-loop review feedback would feed back into the threshold tuning (or into a learned model that replaces the hardcoded weights).

## Known limitations

- Per-corpus percentile normalization is not implemented; thresholds are hardcoded.
- Single-threaded; multiprocessing across videos is the obvious next step.
- No CLIP, aesthetics, or OCR signals.
- Tested on a handful of clips; no benchmark dataset.
- Optical flow uses Farneback dense flow on downscaled frames; sparse flow would be cheaper for some content types.

## Origin

The RMS-based content detection approach here is something I worked with in USC's CSCI 576 Multimedia Systems Design class, extended into a small tool that pre-filters a video corpus.

## License

MIT
