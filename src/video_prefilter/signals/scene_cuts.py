from __future__ import annotations

from pathlib import Path

import numpy as np
from scenedetect import SceneManager, open_video
from scenedetect.detectors import ContentDetector

from video_prefilter.config import Thresholds
from video_prefilter.schemas import SignalOutput

CONTENT_DETECTOR_THRESHOLD = 27.0


def detect_scene_boundaries(video_path: Path) -> list[float]:
    video = open_video(str(video_path))
    scene_manager = SceneManager()
    scene_manager.add_detector(ContentDetector(threshold=CONTENT_DETECTOR_THRESHOLD))
    scene_manager.detect_scenes(video)
    scene_list = scene_manager.get_scene_list()

    boundaries: list[float] = []
    for index, (start_time, _end_time) in enumerate(scene_list):
        if index == 0:
            continue
        boundaries.append(start_time.get_seconds())
    return boundaries


def _shot_lengths(duration_sec: float, boundaries: list[float]) -> list[float]:
    if duration_sec <= 0:
        return []
    points = [0.0, *sorted(boundaries), duration_sec]
    lengths: list[float] = []
    for start, end in zip(points, points[1:], strict=False):
        length = end - start
        if length > 0:
            lengths.append(length)
    return lengths


def compute_scene_cuts(
    *,
    duration_sec: float,
    scene_boundaries: list[float],
    thresholds: Thresholds,
) -> SignalOutput:
    total_cuts = max(len(scene_boundaries), 0)
    minutes = max(duration_sec / 60.0, 1e-6)
    cuts_per_minute = float(total_cuts / minutes)
    shot_lengths = _shot_lengths(duration_sec, scene_boundaries)
    if shot_lengths:
        mean_shot = float(np.mean(shot_lengths))
        median_shot = float(np.median(shot_lengths))
    else:
        mean_shot = duration_sec
        median_shot = duration_sec

    raw = {
        "total_cuts": total_cuts,
        "cuts_per_minute": cuts_per_minute,
        "mean_shot_length_sec": mean_shot,
        "median_shot_length_sec": median_shot,
    }
    score = normalize_scene_cuts_score(raw, thresholds)
    return SignalOutput(raw=raw, score=score)


def normalize_scene_cuts_score(
    raw: dict[str, float | int | bool],
    thresholds: Thresholds,
) -> float:
    cuts_per_minute = float(raw["cuts_per_minute"])
    peak = thresholds.cuts_per_minute_peak
    floor = thresholds.cuts_per_minute_floor
    ceiling = thresholds.cuts_per_minute_ceiling

    if cuts_per_minute <= floor or cuts_per_minute >= ceiling:
        return 0.0
    if cuts_per_minute <= peak:
        return float((cuts_per_minute - floor) / max(peak - floor, 1e-6))
    return float((ceiling - cuts_per_minute) / max(ceiling - peak, 1e-6))
