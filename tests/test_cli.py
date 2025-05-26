import json
import os
from pathlib import Path

import pytest

os.environ["WANDB_MODE"] = "disabled"

from equity.cli import score_main


def test_cli_demo_writes_report_and_map(tmp_path: Path):
    out = tmp_path / "report.json"
    map_out = tmp_path / "map.html"
    rc = score_main([
        "--demo",
        "--out", str(out),
        "--map-out", str(map_out),
        "--mlflow-uri", f"file:{tmp_path / 'mlruns'}",
    ])
    assert rc == 0
    assert out.exists() and map_out.exists()
    data = json.loads(out.read_text())
    for key in ("coverage_total", "coverage_low_income",
                "equity_gap_low_income", "access_to_jobs_p50"):
        assert key in data


@pytest.mark.parametrize("threshold", [15.0, 45.0, 90.0])
def test_cli_threshold_propagates(tmp_path: Path, threshold: float):
    out = tmp_path / "r.json"
    rc = score_main([
        "--demo", "--threshold-min", str(threshold),
        "--out", str(out), "--map-out", str(tmp_path / "m.html"),
        "--mlflow-uri", f"file:{tmp_path / 'mlruns'}",
    ])
    assert rc == 0
