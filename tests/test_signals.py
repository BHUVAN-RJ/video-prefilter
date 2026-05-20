from __future__ import annotations

from pathlib import Path

from video_prefilter.config import Thresholds
from video_prefilter.signals.audio_rms import normalize_audio_score
from video_prefilter.signals.optical_flow import normalize_optical_flow_score
from video_prefilter.signals.scene_cuts import normalize_scene_cuts_score
from video_prefilter.signals.sharpness import normalize_sharpness_score


def _thresholds() -> Thresholds:
    return Thresholds(
        silence_threshold_rms=0.01,
        motion_saturation=5.0,
        sharpness_saturation=200.0,
        motion_low_threshold=0.3,
        cuts_per_minute_peak=5.0,
        cuts_per_minute_floor=0.0,
        cuts_per_minute_ceiling=60.0,
    )


def test_audio_normalization_without_audio() -> None:
    raw = {"silent_fraction": 1.0, "audio_variability": 0.0}
    assert normalize_audio_score(raw, has_audio=False) == 0.3


def test_audio_normalization_with_audio() -> None:
    raw = {"silent_fraction": 0.0, "audio_variability": 1.0}
    score = normalize_audio_score(raw, has_audio=True)
    assert score == 1.0


def test_optical_flow_normalization() -> None:
    thresholds = _thresholds()
    raw = {"mean_flow_magnitude": 2.5}
    assert normalize_optical_flow_score(raw, thresholds) == 0.5


def test_scene_cuts_peak() -> None:
    thresholds = _thresholds()
    raw = {"cuts_per_minute": 5.0}
    assert normalize_scene_cuts_score(raw, thresholds) == 1.0


def test_scene_cuts_zero() -> None:
    thresholds = _thresholds()
    raw = {"cuts_per_minute": 0.0}
    assert normalize_scene_cuts_score(raw, thresholds) == 0.0


def test_sharpness_normalization() -> None:
    thresholds = _thresholds()
    raw = {"p10_sharpness": 100.0}
    assert normalize_sharpness_score(raw, thresholds) == 0.5
