from __future__ import annotations

import json
import logging
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

import cv2
import numpy as np

from video_prefilter.config import AppConfig
from video_prefilter.ffmpeg_utils import (
    FFmpegError,
    build_sampling_timestamps,
    extract_audio,
    extract_frames,
    probe_video,
)
from video_prefilter.schemas import IndexEntry, IndexFile, SamplingInfo, VideoResult
from video_prefilter.scoring import final_score, weights_as_dict
from video_prefilter.signals import (
    compute_audio_rms,
    compute_optical_flow,
    compute_scene_cuts,
    compute_sharpness,
    detect_scene_boundaries,
)

logger = logging.getLogger(__name__)

DEFAULT_EXTENSIONS = ("mp4", "mov", "mkv", "webm")


def list_videos(input_folder: Path, extensions: tuple[str, ...], limit: int | None) -> list[Path]:
    if not input_folder.is_dir():
        raise FileNotFoundError(f"Input folder does not exist: {input_folder}")

    videos = [
        path
        for path in sorted(input_folder.iterdir())
        if path.is_file() and path.suffix.lower().lstrip(".") in extensions
    ]
    if limit is not None:
        videos = videos[:limit]
    return videos


def _load_frames(frame_paths: list[Path]) -> list[np.ndarray]:
    frames: list[np.ndarray] = []
    for frame_path in frame_paths:
        image = cv2.imread(str(frame_path))
        if image is None:
            raise FFmpegError(f"Failed to read extracted frame: {frame_path}")
        frames.append(image)
    return frames


def process_video(video_path: Path, config: AppConfig) -> VideoResult:
    started = time.perf_counter()
    probe = probe_video(video_path)
    scene_boundaries = detect_scene_boundaries(video_path)
    timestamps = build_sampling_timestamps(probe.duration_sec, scene_boundaries)

    with tempfile.TemporaryDirectory(prefix="video-prefilter-") as temp_dir:
        temp_path = Path(temp_dir)
        frame_paths = extract_frames(video_path, timestamps, temp_path / "frames")
        frames = _load_frames(frame_paths)

        wav_path: Path | None = None
        if probe.has_audio:
            wav_path = extract_audio(video_path, temp_path / "audio.wav")

        audio_signal = compute_audio_rms(
            wav_path,
            has_audio=probe.has_audio,
            thresholds=config.thresholds,
        )
        sharpness_signal = compute_sharpness(frames, config.thresholds)
        flow_signal = compute_optical_flow(frames, config.thresholds)
        scene_signal = compute_scene_cuts(
            duration_sec=probe.duration_sec,
            scene_boundaries=scene_boundaries,
            thresholds=config.thresholds,
        )

    signals = {
        "audio_rms": audio_signal,
        "optical_flow": flow_signal,
        "scene_cuts": scene_signal,
        "sharpness": sharpness_signal,
    }
    score = final_score(signals, config)
    runtime_sec = time.perf_counter() - started

    return VideoResult(
        video=video_path.name,
        path=str(video_path.resolve()),
        probe=probe,
        sampling=SamplingInfo(
            frames_sampled=len(frames),
            scene_boundaries_used=len(scene_boundaries),
        ),
        signals=signals,
        weights_used=weights_as_dict(config.weights),
        final_score=score,
        runtime_sec=runtime_sec,
    )


def _result_path(output_dir: Path, video_name: str) -> Path:
    return output_dir / f"{video_name}.json"


def _write_result(output_dir: Path, result: VideoResult) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    result_path = _result_path(output_dir, result.video)
    result_path.write_text(json.dumps(result.to_dict(), indent=2), encoding="utf-8")
    return result_path


def _load_or_create_index(output_dir: Path, config_path: Path) -> IndexFile:
    index_path = output_dir / "index.json"
    if index_path.is_file():
        data = json.loads(index_path.read_text(encoding="utf-8"))
        videos = [
            IndexEntry(
                video=entry["video"],
                final_score=float(entry["final_score"]),
                duration_sec=float(entry["duration_sec"]),
            )
            for entry in data.get("videos", [])
        ]
        return IndexFile(
            generated_at=data.get("generated_at", datetime.now(UTC).isoformat()),
            config_used=data.get("config_used", str(config_path)),
            videos=videos,
        )
    return IndexFile(
        generated_at=datetime.now(UTC).isoformat(),
        config_used=str(config_path),
        videos=[],
    )


def _write_index(output_dir: Path, index: IndexFile) -> None:
    index_path = output_dir / "index.json"
    index_path.write_text(json.dumps(index.to_dict(), indent=2), encoding="utf-8")


def score_folder(
    input_folder: Path,
    output_dir: Path,
    config: AppConfig,
    *,
    extensions: tuple[str, ...] = DEFAULT_EXTENSIONS,
    limit: int | None = None,
) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    videos = list_videos(input_folder, extensions, limit)
    if not videos:
        logger.warning("No videos found in %s", input_folder)

    written: list[Path] = []
    index = _load_or_create_index(output_dir, config.source_path)
    index.generated_at = datetime.now(UTC).isoformat()
    index.config_used = str(config.source_path)
    index.videos = []

    for video_path in videos:
        try:
            result = process_video(video_path, config)
        except (FFmpegError, OSError, ValueError, cv2.error) as exc:
            logger.warning("Skipping %s: %s", video_path.name, exc)
            continue

        result_path = _write_result(output_dir, result)
        written.append(result_path)
        index.videos.append(
            IndexEntry(
                video=result.video,
                final_score=result.final_score,
                duration_sec=result.probe.duration_sec,
            )
        )
        _write_index(output_dir, index)
        logger.info(
            "Scored %s -> %.3f (%d frames, %.1fs)",
            result.video,
            result.final_score,
            result.sampling.frames_sampled,
            result.runtime_sec,
        )

    index.videos.sort(key=lambda entry: entry.final_score, reverse=True)
    _write_index(output_dir, index)
    return written
