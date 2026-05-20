from __future__ import annotations

import cv2
import numpy as np

from video_prefilter.config import Thresholds
from video_prefilter.schemas import SignalOutput


def _frame_sharpness(frame: np.ndarray) -> float:
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    laplacian = cv2.Laplacian(gray, cv2.CV_64F)
    return float(laplacian.var())


def compute_sharpness(frames: list[np.ndarray], thresholds: Thresholds) -> SignalOutput:
    if not frames:
        raw = {
            "mean_sharpness": 0.0,
            "p10_sharpness": 0.0,
            "p90_sharpness": 0.0,
        }
        return SignalOutput(raw=raw, score=0.0)

    values = np.array([_frame_sharpness(frame) for frame in frames], dtype=np.float64)
    raw = {
        "mean_sharpness": float(np.mean(values)),
        "p10_sharpness": float(np.percentile(values, 10)),
        "p90_sharpness": float(np.percentile(values, 90)),
    }
    score = normalize_sharpness_score(raw, thresholds)
    return SignalOutput(raw=raw, score=score)


def normalize_sharpness_score(
    raw: dict[str, float | int | bool],
    thresholds: Thresholds,
) -> float:
    p10 = float(raw["p10_sharpness"])
    return float(np.clip(p10 / thresholds.sharpness_saturation, 0.0, 1.0))
