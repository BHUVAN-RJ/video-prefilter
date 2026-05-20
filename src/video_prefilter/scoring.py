from __future__ import annotations

from video_prefilter.config import AppConfig, Weights
from video_prefilter.schemas import SignalOutput


def weights_as_dict(weights: Weights) -> dict[str, float]:
    return {
        "audio_rms": weights.audio_rms,
        "optical_flow": weights.optical_flow,
        "scene_cuts": weights.scene_cuts,
        "sharpness": weights.sharpness,
    }


def final_score(signals: dict[str, SignalOutput], config: AppConfig) -> float:
    weights = config.weights
    components = {
        "audio_rms": (signals["audio_rms"].score, weights.audio_rms),
        "optical_flow": (signals["optical_flow"].score, weights.optical_flow),
        "scene_cuts": (signals["scene_cuts"].score, weights.scene_cuts),
        "sharpness": (signals["sharpness"].score, weights.sharpness),
    }
    numerator = sum(score * weight for score, weight in components.values())
    denominator = sum(weight for _, weight in components.values())
    if denominator == 0:
        return 0.0
    return numerator / denominator
