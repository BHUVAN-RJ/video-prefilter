from __future__ import annotations

from pathlib import Path

import pytest

from video_prefilter.config import AppConfig, Thresholds, Weights, load_config
from video_prefilter.schemas import SignalOutput
from video_prefilter.scoring import final_score, weights_as_dict


def _config() -> AppConfig:
    weights = Weights(audio_rms=0.30, optical_flow=0.30, scene_cuts=0.15, sharpness=0.25)
    thresholds = Thresholds(
        silence_threshold_rms=0.01,
        motion_saturation=5.0,
        sharpness_saturation=200.0,
        motion_low_threshold=0.3,
        cuts_per_minute_peak=5.0,
        cuts_per_minute_floor=0.0,
        cuts_per_minute_ceiling=60.0,
    )
    return AppConfig(weights=weights, thresholds=thresholds, source_path=Path("test.toml"))


def test_weighted_average_scoring() -> None:
    config = _config()
    signals = {
        "audio_rms": SignalOutput(raw={}, score=1.0),
        "optical_flow": SignalOutput(raw={}, score=0.0),
        "scene_cuts": SignalOutput(raw={}, score=0.5),
        "sharpness": SignalOutput(raw={}, score=0.5),
    }
    score = final_score(signals, config)
    expected = (1.0 * 0.30 + 0.0 * 0.30 + 0.5 * 0.15 + 0.5 * 0.25) / 1.0
    assert score == pytest.approx(expected)


def test_weights_as_dict() -> None:
    config = _config()
    weights = weights_as_dict(config.weights)
    assert weights["audio_rms"] == 0.30
    assert set(weights) == {"audio_rms", "optical_flow", "scene_cuts", "sharpness"}


def test_load_default_config() -> None:
    config_path = Path(__file__).resolve().parents[1] / "config.default.toml"
    config = load_config(config_path)
    assert config.weights.audio_rms == 0.30
    assert config.thresholds.motion_saturation == 5.0


def test_malformed_config_raises(tmp_path: Path) -> None:
    bad_config = tmp_path / "bad.toml"
    bad_config.write_text("weights = { audio_rms = 0.3\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Malformed config"):
        load_config(bad_config)
