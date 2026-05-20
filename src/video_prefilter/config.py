from __future__ import annotations

import tomllib
from dataclasses import dataclass
from importlib import resources
from pathlib import Path


@dataclass(frozen=True)
class Weights:
    audio_rms: float
    optical_flow: float
    scene_cuts: float
    sharpness: float


@dataclass(frozen=True)
class Thresholds:
    silence_threshold_rms: float
    motion_saturation: float
    sharpness_saturation: float
    motion_low_threshold: float
    cuts_per_minute_peak: float
    cuts_per_minute_floor: float
    cuts_per_minute_ceiling: float


@dataclass(frozen=True)
class AppConfig:
    weights: Weights
    thresholds: Thresholds
    source_path: Path


def default_config_path() -> Path:
    packaged = resources.files("video_prefilter").joinpath("config.default.toml")
    return Path(packaged)


def load_config(path: Path) -> AppConfig:
    if not path.is_file():
        raise FileNotFoundError(f"Config file not found: {path}")
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise ValueError(f"Malformed config file {path}: {exc}") from exc

    try:
        weights_raw = data["weights"]
        thresholds_raw = data["thresholds"]
    except KeyError as exc:
        raise ValueError(f"Config file {path} is missing section: {exc}") from exc

    required_weight_keys = ("audio_rms", "optical_flow", "scene_cuts", "sharpness")
    required_threshold_keys = (
        "silence_threshold_rms",
        "motion_saturation",
        "sharpness_saturation",
        "motion_low_threshold",
        "cuts_per_minute_peak",
        "cuts_per_minute_floor",
        "cuts_per_minute_ceiling",
    )

    for key in required_weight_keys:
        if key not in weights_raw:
            raise ValueError(f"Config file {path} is missing weights.{key}")
    for key in required_threshold_keys:
        if key not in thresholds_raw:
            raise ValueError(f"Config file {path} is missing thresholds.{key}")

    weights = Weights(
        audio_rms=float(weights_raw["audio_rms"]),
        optical_flow=float(weights_raw["optical_flow"]),
        scene_cuts=float(weights_raw["scene_cuts"]),
        sharpness=float(weights_raw["sharpness"]),
    )
    thresholds = Thresholds(
        silence_threshold_rms=float(thresholds_raw["silence_threshold_rms"]),
        motion_saturation=float(thresholds_raw["motion_saturation"]),
        sharpness_saturation=float(thresholds_raw["sharpness_saturation"]),
        motion_low_threshold=float(thresholds_raw["motion_low_threshold"]),
        cuts_per_minute_peak=float(thresholds_raw["cuts_per_minute_peak"]),
        cuts_per_minute_floor=float(thresholds_raw["cuts_per_minute_floor"]),
        cuts_per_minute_ceiling=float(thresholds_raw["cuts_per_minute_ceiling"]),
    )
    return AppConfig(weights=weights, thresholds=thresholds, source_path=path)
