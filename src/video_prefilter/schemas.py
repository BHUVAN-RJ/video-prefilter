from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class ProbeInfo:
    duration_sec: float
    width: int
    height: int
    fps: float
    has_audio: bool
    codec: str
    size_bytes: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class SamplingInfo:
    frames_sampled: int
    scene_boundaries_used: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class SignalOutput:
    raw: dict[str, float | int | bool]
    score: float
    debug: dict[str, float | int | bool] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {"raw": self.raw, "score": self.score}
        if self.debug:
            payload["debug"] = self.debug
        return payload


@dataclass(frozen=True)
class VideoResult:
    video: str
    path: str
    probe: ProbeInfo
    sampling: SamplingInfo
    signals: dict[str, SignalOutput]
    weights_used: dict[str, float]
    final_score: float
    runtime_sec: float
    schema_version: int = 1

    def to_dict(self) -> dict[str, Any]:
        return {
            "video": self.video,
            "path": self.path,
            "probe": self.probe.to_dict(),
            "sampling": self.sampling.to_dict(),
            "signals": {name: sig.to_dict() for name, sig in self.signals.items()},
            "weights_used": self.weights_used,
            "final_score": self.final_score,
            "runtime_sec": self.runtime_sec,
            "schema_version": self.schema_version,
        }


@dataclass
class IndexEntry:
    video: str
    final_score: float
    duration_sec: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class IndexFile:
    generated_at: str
    config_used: str
    videos: list[IndexEntry]

    def to_dict(self) -> dict[str, Any]:
        return {
            "generated_at": self.generated_at,
            "config_used": self.config_used,
            "videos": [entry.to_dict() for entry in self.videos],
        }
