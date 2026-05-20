from __future__ import annotations

import json
import logging
import subprocess
from pathlib import Path

from video_prefilter.schemas import ProbeInfo

logger = logging.getLogger(__name__)


class FFmpegError(RuntimeError):
    pass


def _run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    logger.debug("Running command: %s", " ".join(cmd))
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        stderr = result.stderr.strip() or result.stdout.strip()
        raise FFmpegError(f"Command failed ({result.returncode}): {' '.join(cmd)}\n{stderr}")
    return result


def probe_video(video_path: Path) -> ProbeInfo:
    cmd = [
        "ffprobe",
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(video_path),
    ]
    result = _run(cmd)
    payload = json.loads(result.stdout)

    video_stream: dict[str, object] | None = None
    has_audio = False
    for stream in payload.get("streams", []):
        if stream.get("codec_type") == "video" and video_stream is None:
            video_stream = stream
        if stream.get("codec_type") == "audio":
            has_audio = True

    if video_stream is None:
        raise FFmpegError(f"No video stream found in {video_path}")

    width = int(video_stream.get("width", 0))
    height = int(video_stream.get("height", 0))
    if width <= 0 or height <= 0:
        raise FFmpegError(f"Invalid resolution for {video_path}")

    fps = _parse_fps(str(video_stream.get("avg_frame_rate", "0/1")))
    duration_sec = float(payload.get("format", {}).get("duration", 0.0))
    if duration_sec <= 0:
        duration_sec = _parse_fps(str(video_stream.get("duration", "0")))

    codec = str(video_stream.get("codec_name", "unknown"))
    size_bytes = int(payload.get("format", {}).get("size", video_path.stat().st_size))

    return ProbeInfo(
        duration_sec=duration_sec,
        width=width,
        height=height,
        fps=fps,
        has_audio=has_audio,
        codec=codec,
        size_bytes=size_bytes,
    )


def _parse_fps(value: str) -> float:
    if "/" in value:
        num, den = value.split("/", 1)
        denominator = float(den)
        if denominator == 0:
            return 0.0
        return float(num) / denominator
    try:
        return float(value)
    except ValueError:
        return 0.0


def build_sampling_timestamps(duration_sec: float, scene_boundaries_sec: list[float]) -> list[float]:
    if duration_sec <= 0:
        return [0.0]

    per_second = [float(t) for t in range(int(duration_sec) + 1)]
    combined = sorted(set(per_second + scene_boundaries_sec))
    deduped: list[float] = []
    for timestamp in combined:
        clamped = min(max(timestamp, 0.0), max(duration_sec - 0.001, 0.0))
        if deduped and abs(clamped - deduped[-1]) < 0.5:
            continue
        deduped.append(clamped)

    return deduped[:300]


def extract_frames(video_path: Path, timestamps: list[float], output_dir: Path) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    if not timestamps:
        return []

    select_expr = "+".join(
        f"between(t\\,{max(0.0, ts - 0.05):.3f}\\,{ts + 0.05:.3f})" for ts in timestamps
    )
    output_pattern = output_dir / "frame_%04d.png"
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(video_path),
        "-vf",
        f"select='{select_expr}',scale=trunc(iw/2)*2:trunc(ih/2)*2",
        "-vsync",
        "vfr",
        str(output_pattern),
    ]
    _run(cmd)
    frames = sorted(output_dir.glob("frame_*.png"))
    return frames


def extract_audio(video_path: Path, output_wav: Path) -> Path:
    output_wav.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(video_path),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "16000",
        str(output_wav),
    ]
    _run(cmd)
    return output_wav


def extract_thumbnail(video_path: Path, timestamp_sec: float, output_jpg: Path) -> Path:
    output_jpg.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-ss",
        f"{timestamp_sec:.3f}",
        "-i",
        str(video_path),
        "-frames:v",
        "1",
        "-q:v",
        "5",
        "-vf",
        "scale=320:-1",
        str(output_jpg),
    ]
    _run(cmd)
    return output_jpg
