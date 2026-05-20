from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from video_prefilter.config import default_config_path, load_config
from video_prefilter.pipeline import DEFAULT_EXTENSIONS, score_folder
from video_prefilter.report import generate_report

logger = logging.getLogger(__name__)


def _parse_extensions(value: str) -> tuple[str, ...]:
    extensions = tuple(ext.strip().lower().lstrip(".") for ext in value.split(",") if ext.strip())
    if not extensions:
        raise argparse.ArgumentTypeError("At least one extension is required")
    return extensions


def _build_score_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("score", help="Score videos and write JSON output")
    parser.add_argument("input_folder", type=Path, help="Folder containing video files")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("./prefilter-output"),
        help="Folder for per-video JSON and index.json",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="TOML config file (default: packaged config.default.toml)",
    )
    parser.add_argument(
        "--extensions",
        type=str,
        default=",".join(DEFAULT_EXTENSIONS),
        help="Comma-separated extensions to process",
    )
    parser.add_argument("--limit", type=int, default=None, help="Max number of videos to process")
    parser.add_argument("--quiet", action="store_true", help="Suppress progress bars")


def _build_report_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("report", help="Generate HTML report from JSON results")
    parser.add_argument(
        "results_folder",
        type=Path,
        help="Folder containing per-video JSON files",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("./report.html"),
        help="Output HTML file path",
    )
    parser.add_argument("--top", type=int, default=None, help="Show only top N videos by score")


def _build_run_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("run", help="Score videos and generate HTML report")
    parser.add_argument("input_folder", type=Path, help="Folder containing video files")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("./prefilter-output"),
        help="Folder for JSON output and report.html",
    )
    parser.add_argument("--config", type=Path, default=None, help="TOML config file")
    parser.add_argument(
        "--extensions",
        type=str,
        default=",".join(DEFAULT_EXTENSIONS),
    )
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--quiet", action="store_true")
    parser.add_argument("--top", type=int, default=None, help="Show only top N videos in report")


def _resolve_config(path: Path | None) -> Path:
    if path is not None:
        return path
    return default_config_path()


def _cmd_score(args: argparse.Namespace) -> int:
    config_path = _resolve_config(args.config)
    config = load_config(config_path)
    score_folder(
        args.input_folder,
        args.output,
        config,
        extensions=_parse_extensions(args.extensions),
        limit=args.limit,
    )
    return 0


def _cmd_report(args: argparse.Namespace) -> int:
    generate_report(
        args.results_folder,
        args.output,
        top_n=args.top,
    )
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    config_path = _resolve_config(args.config)
    config = load_config(config_path)
    score_folder(
        args.input_folder,
        args.output,
        config,
        extensions=_parse_extensions(args.extensions),
        limit=args.limit,
    )
    report_path = args.output / "report.html"
    generate_report(args.output, report_path, top_n=args.top)
    logger.info("Report written to %s", report_path)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="video-prefilter",
        description="Score videos on content density using cheap AV signals.",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging verbosity",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    _build_score_parser(subparsers)
    _build_report_parser(subparsers)
    _build_run_parser(subparsers)
    return parser


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(levelname)s %(message)s",
    )
    if getattr(args, "quiet", False):
        logging.getLogger().setLevel(logging.WARNING)

    commands = {
        "score": _cmd_score,
        "report": _cmd_report,
        "run": _cmd_run,
    }
    exit_code = commands[args.command](args)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
