from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def test_score_command_produces_valid_json(tmp_path: Path) -> None:
    fixture = Path(__file__).parent / "fixtures" / "tiny.mp4"
    assert fixture.is_file(), "Run tests/fixtures/generate_tiny.sh or pytest will fail"

    output_dir = tmp_path / "out"
    config_path = Path(__file__).resolve().parents[1] / "config.default.toml"
    cmd = [
        sys.executable,
        "-m",
        "video_prefilter.cli",
        "score",
        str(fixture.parent),
        "--output",
        str(output_dir),
        "--config",
        str(config_path),
        "--extensions",
        "mp4",
        "--limit",
        "1",
        "--quiet",
    ]
    subprocess.run(cmd, check=True, cwd=Path(__file__).resolve().parents[1])

    result_path = output_dir / "tiny.mp4.json"
    assert result_path.is_file()
    payload = json.loads(result_path.read_text(encoding="utf-8"))

    for key in (
        "video",
        "path",
        "probe",
        "sampling",
        "signals",
        "weights_used",
        "final_score",
        "runtime_sec",
        "schema_version",
    ):
        assert key in payload

    assert 0.0 <= float(payload["final_score"]) <= 1.0
    assert set(payload["signals"]) == {"audio_rms", "optical_flow", "scene_cuts", "sharpness"}
