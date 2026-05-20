from __future__ import annotations

import json
import logging
import statistics
from importlib import resources
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape

from video_prefilter.ffmpeg_utils import FFmpegError, extract_thumbnail

logger = logging.getLogger(__name__)


def _load_results(results_folder: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for json_path in sorted(results_folder.glob("*.json")):
        if json_path.name == "index.json":
            continue
        records.append(json.loads(json_path.read_text(encoding="utf-8")))
    records.sort(key=lambda item: float(item.get("final_score", 0.0)), reverse=True)
    return records


def _histogram_bins(scores: list[float], bins: int = 20) -> dict[str, list[float | int]]:
    counts = [0 for _ in range(bins)]
    for score in scores:
        index = min(int(score * bins), bins - 1)
        if score >= 1.0:
            index = bins - 1
        counts[index] += 1
    labels = [f"{index / bins:.2f}-{(index + 1) / bins:.2f}" for index in range(bins)]
    return {"labels": labels, "counts": counts}


def _summary_stats(scores: list[float]) -> dict[str, float | int]:
    if not scores:
        return {
            "total": 0,
            "mean": 0.0,
            "median": 0.0,
            "above_half": 0,
            "below_half": 0,
        }
    return {
        "total": len(scores),
        "mean": float(statistics.fmean(scores)),
        "median": float(statistics.median(scores)),
        "above_half": sum(1 for score in scores if score >= 0.5),
        "below_half": sum(1 for score in scores if score < 0.5),
    }


def _truncate_filename(name: str, limit: int = 40) -> str:
    if len(name) <= limit:
        return name
    return name[: limit - 3] + "..."


def _template_env() -> Environment:
    templates_dir = resources.files("video_prefilter").joinpath("templates")
    return Environment(
        loader=FileSystemLoader(str(templates_dir)),
        autoescape=select_autoescape(enabled_extensions=("html", "xml")),
    )


def generate_report(results_folder: Path, output_html: Path, *, top_n: int | None = None) -> Path:
    records = _load_results(results_folder)
    if top_n is not None:
        records = records[:top_n]

    output_html.parent.mkdir(parents=True, exist_ok=True)
    thumb_dir = output_html.parent

    cards: list[dict[str, Any]] = []
    for record in records:
        video_name = str(record["video"])
        video_path = Path(str(record["path"]))
        thumb_name = f"{video_name}.thumb.jpg"
        thumb_path = thumb_dir / thumb_name
        thumb_rel = thumb_name

        duration = float(record["probe"]["duration_sec"])
        midpoint = max(duration / 2.0, 0.0)
        if video_path.is_file():
            try:
                extract_thumbnail(video_path, midpoint, thumb_path)
            except FFmpegError as exc:
                logger.warning("Thumbnail failed for %s: %s", video_name, exc)
                thumb_rel = ""

        signals = record["signals"]
        radar_values = [
            float(signals["audio_rms"]["score"]),
            float(signals["optical_flow"]["score"]),
            float(signals["scene_cuts"]["score"]),
            float(signals["sharpness"]["score"]),
        ]
        cards.append(
            {
                "video": video_name,
                "video_display": _truncate_filename(video_name),
                "final_score": float(record["final_score"]),
                "duration_sec": duration,
                "resolution": f"{record['probe']['width']}x{record['probe']['height']}",
                "fps": float(record["probe"]["fps"]),
                "thumb_rel": thumb_rel,
                "radar_values": radar_values,
                "signals_json": json.dumps(signals, indent=2),
            }
        )

    scores = [float(record["final_score"]) for record in records]
    index_path = results_folder / "index.json"
    config_used = ""
    generated_at = ""
    if index_path.is_file():
        index_data = json.loads(index_path.read_text(encoding="utf-8"))
        config_used = str(index_data.get("config_used", ""))
        generated_at = str(index_data.get("generated_at", ""))

    env = _template_env()
    template = env.get_template("report.html.j2")
    html = template.render(
        generated_at=generated_at,
        config_used=config_used,
        video_count=len(records),
        summary=_summary_stats(scores),
        histogram=_histogram_bins(scores),
        cards=cards,
    )
    output_html.write_text(html, encoding="utf-8")
    return output_html
