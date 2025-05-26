"""Command-line entrypoints for equity scoring."""
from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from equity.io import load_tracts, synthesize_tracts, synthesize_travel_time
from equity.report import log_to_mlflow, log_to_wandb, write_map
from equity.score import score_region
from equity.service_area import from_points


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser()
    p.add_argument("--tracts", type=Path, help="path to tracts geofile")
    p.add_argument("--stops", type=Path, help="path to stops geofile")
    p.add_argument("--buffer-m", type=float, default=400.0)
    p.add_argument("--threshold-min", type=float, default=45.0)
    p.add_argument("--out", type=Path, default=Path("equity_report.json"))
    p.add_argument("--map-out", type=Path, default=Path("equity_map.html"))
    p.add_argument("--mlflow-uri", default="file:./mlruns")
    p.add_argument("--mlflow-experiment", default="transit-equity")
    p.add_argument("--wandb-project", default="transit-equity")
    p.add_argument("--demo", action="store_true",
                   help="run on a synthetic 5x5 grid with synthetic stops")
    p.add_argument("--log-level", default="INFO")
    return p


def _load_inputs(args) -> tuple:
    if args.demo or args.tracts is None:
        import geopandas as gpd
        from shapely.geometry import Point
        tracts = synthesize_tracts()
        stops = gpd.GeoDataFrame(
            geometry=[Point(2.5, 2.5), Point(3.5, 3.5), Point(1.5, 1.5)],
            crs="EPSG:4326",
        )
        from equity.service_area import buffer_stops
        return tracts, buffer_stops(stops, buffer_m=args.buffer_m / 111_000 * 1)
    tracts = load_tracts(args.tracts)
    if args.stops:
        stops = load_tracts(args.stops)
        from equity.service_area import buffer_stops
        sa = buffer_stops(stops, buffer_m=args.buffer_m)
    else:
        # fall back to a single-point service area at the tract centroid mean
        c = tracts.geometry.centroid
        sa = from_points(list(zip(c.x, c.y, strict=True)), buffer_m=args.buffer_m)
    return tracts, sa


def score_main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    logging.basicConfig(level=args.log_level,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    tracts, sa = _load_inputs(args)
    if args.demo or args.tracts is None:
        tt = synthesize_travel_time(len(tracts))
    else:
        tt = None

    report = score_region(tracts, sa, travel_time_minutes=tt,
                          threshold_minutes=args.threshold_min)
    args.out.write_text(json.dumps(report.to_dict(), indent=2))
    write_map(tracts, sa, args.map_out, report)

    log_to_mlflow(report, args.mlflow_uri, args.mlflow_experiment,
                  artifacts=[args.out, args.map_out])
    log_to_wandb(report, args.wandb_project, artifacts=[args.out, args.map_out])

    logging.info("wrote %s and %s", args.out, args.map_out)
    return 0


def report_main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("report", type=Path)
    args = p.parse_args(argv)
    data = json.loads(args.report.read_text())
    for k, v in data.items():
        print(f"{k:40s} {v:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(score_main())
