from __future__ import annotations

import cv2
import numpy as np

from video_prefilter.config import Thresholds
from video_prefilter.schemas import SignalOutput


def _downscale(frame: np.ndarray, target_height: int = 240) -> np.ndarray:
    height, width = frame.shape[:2]
    if height <= target_height:
        return frame
    scale = target_height / height
    new_width = max(int(width * scale), 1)
    return cv2.resize(frame, (new_width, target_height), interpolation=cv2.INTER_AREA)


def _pair_flow_magnitude(prev_gray: np.ndarray, next_gray: np.ndarray) -> tuple[float, float]:
    flow = cv2.calcOpticalFlowFarneback(
        prev_gray,
        next_gray,
        None,
        0.5,
        3,
        15,
        3,
        5,
        1.2,
        0,
    )
    magnitude = np.sqrt(flow[..., 0] ** 2 + flow[..., 1] ** 2)
    return float(np.mean(magnitude)), float(np.max(magnitude))


def compute_optical_flow(frames: list[np.ndarray], thresholds: Thresholds) -> SignalOutput:
    if len(frames) < 2:
        raw = {
            "mean_flow_magnitude": 0.0,
            "max_flow_magnitude": 0.0,
            "low_motion_fraction": 1.0,
        }
        return SignalOutput(raw=raw, score=0.0)

    magnitudes: list[float] = []
    max_values: list[float] = []
    for prev_frame, next_frame in zip(frames, frames[1:], strict=False):
        prev_gray = cv2.cvtColor(_downscale(prev_frame), cv2.COLOR_BGR2GRAY)
        next_gray = cv2.cvtColor(_downscale(next_frame), cv2.COLOR_BGR2GRAY)
        mean_mag, max_mag = _pair_flow_magnitude(prev_gray, next_gray)
        magnitudes.append(mean_mag)
        max_values.append(max_mag)

    mean_flow = float(np.mean(magnitudes))
    max_flow = float(np.max(max_values))
    low_motion_fraction = float(
        np.mean([value < thresholds.motion_low_threshold for value in magnitudes])
    )
    raw = {
        "mean_flow_magnitude": mean_flow,
        "max_flow_magnitude": max_flow,
        "low_motion_fraction": low_motion_fraction,
    }
    score = normalize_optical_flow_score(raw, thresholds)
    return SignalOutput(raw=raw, score=score)


def normalize_optical_flow_score(
    raw: dict[str, float | int | bool],
    thresholds: Thresholds,
) -> float:
    mean_flow = float(raw["mean_flow_magnitude"])
    return float(np.clip(mean_flow / thresholds.motion_saturation, 0.0, 1.0))
