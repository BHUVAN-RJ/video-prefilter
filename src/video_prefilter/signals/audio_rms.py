from __future__ import annotations

import wave
from pathlib import Path

import numpy as np

from video_prefilter.config import Thresholds
from video_prefilter.schemas import SignalOutput


def _read_wav_mono(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path), "rb") as wav_file:
        sample_rate = wav_file.getframerate()
        frames = wav_file.readframes(wav_file.getnframes())
    audio = np.frombuffer(frames, dtype=np.int16).astype(np.float32)
    if audio.size == 0:
        return audio, sample_rate
    audio /= np.iinfo(np.int16).max
    return audio, sample_rate


def compute_audio_rms(
    wav_path: Path | None,
    *,
    has_audio: bool,
    thresholds: Thresholds,
) -> SignalOutput:
    if wav_path is None or not has_audio or not wav_path.is_file():
        raw = {
            "mean_rms": 0.0,
            "silent_fraction": 1.0,
            "audio_variability": 0.0,
            "has_audio": False,
        }
        return SignalOutput(raw=raw, score=0.3)

    audio, sample_rate = _read_wav_mono(wav_path)
    if audio.size == 0 or sample_rate <= 0:
        raw = {
            "mean_rms": 0.0,
            "silent_fraction": 1.0,
            "audio_variability": 0.0,
            "has_audio": False,
        }
        return SignalOutput(raw=raw, score=0.3)

    window = sample_rate
    rms_windows: list[float] = []
    for start in range(0, len(audio), window):
        chunk = audio[start : start + window]
        if chunk.size == 0:
            continue
        rms_windows.append(float(np.sqrt(np.mean(chunk**2))))

    if not rms_windows:
        raw = {
            "mean_rms": 0.0,
            "silent_fraction": 1.0,
            "audio_variability": 0.0,
            "has_audio": True,
        }
        return SignalOutput(raw=raw, score=0.3)

    mean_rms = float(np.mean(rms_windows))
    silent_fraction = float(
        np.mean([value < thresholds.silence_threshold_rms for value in rms_windows])
    )
    if mean_rms > 0:
        variability = float(np.std(rms_windows) / mean_rms)
    else:
        variability = 0.0
    audio_variability = float(np.clip(variability, 0.0, 1.0))

    raw = {
        "mean_rms": mean_rms,
        "silent_fraction": silent_fraction,
        "audio_variability": audio_variability,
        "has_audio": True,
    }
    score = float(np.clip((1.0 - silent_fraction) * 0.7 + audio_variability * 0.3, 0.0, 1.0))
    return SignalOutput(raw=raw, score=score)


def normalize_audio_score(raw: dict[str, float | int | bool], *, has_audio: bool) -> float:
    if not has_audio:
        return 0.3
    silent_fraction = float(raw["silent_fraction"])
    audio_variability = float(raw["audio_variability"])
    return float(np.clip((1.0 - silent_fraction) * 0.7 + audio_variability * 0.3, 0.0, 1.0))
