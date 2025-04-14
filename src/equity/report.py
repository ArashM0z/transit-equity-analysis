"""Build a human-readable HTML / Folium map report + MLflow logging."""
from __future__ import annotations

import json
import os
from pathlib import Path

import folium
import geopandas as gpd
import mlflow

from equity.score import EquityReport

try:
    import wandb
    _WANDB_AVAILABLE = True
except ImportError:  # pragma: no cover - optional dep
    _WANDB_AVAILABLE = False


def write_map(tracts: gpd.GeoDataFrame, service_area, path: str | Path,
              report: EquityReport, choropleth_col: str = "low_income_population") -> None:
    """Render a Folium map with the service-area overlay and tract choropleth."""
    bounds = tracts.total_bounds
    center = [(bounds[1] + bounds[3]) / 2, (bounds[0] + bounds[2]) / 2]
    fmap = folium.Map(location=center, zoom_start=11, tiles="cartodbpositron")

    folium.Choropleth(
        geo_data=json.loads(tracts.to_json()),
        data=tracts,
        columns=["tract_id", choropleth_col],
        key_on="feature.properties.tract_id",
        fill_color="YlOrRd",
        line_opacity=0.2,
        legend_name=f"{choropleth_col} per tract",
    ).add_to(fmap)

    sa = gpd.GeoSeries([service_area], crs=tracts.crs or "EPSG:4326").to_crs("EPSG:4326")
    folium.GeoJson(
        json.loads(sa.to_json()),
        style_function=lambda _x: {"color": "#1f77b4", "weight": 1,
                                   "fillOpacity": 0.15, "fillColor": "#1f77b4"},
        name="service area",
    ).add_to(fmap)

    folium.map.Marker(
        location=center,
        icon=folium.DivIcon(html=(
            f"<div style='font-size:13px;background:white;padding:6px;"
            f"border:1px solid #888;border-radius:4px;'>"
            f"<b>Equity report</b><br>"
            f"Coverage (total): {report.coverage_total:.1%}<br>"
            f"Coverage (low-income): {report.coverage_low_income:.1%}<br>"
            f"Coverage (mobility-need): {report.coverage_high_mobility_need:.1%}<br>"
            f"Equity gap (low-income): {report.equity_gap_low_income:+.1%}<br>"
            f"</div>"
        )),
    ).add_to(fmap)

    fmap.save(str(path))


def log_to_mlflow(report: EquityReport, tracking_uri: str,
                  experiment: str = "transit-equity",
                  run_name: str | None = None,
                  artifacts: list[str | Path] | None = None) -> str:
    mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment(experiment)
    with mlflow.start_run(run_name=run_name) as run:
        mlflow.log_metrics(report.to_dict())
        for art in artifacts or []:
            mlflow.log_artifact(str(art))
        run_id = run.info.run_id
    return run_id


def log_to_wandb(report: EquityReport, project: str = "transit-equity",
                 run_name: str | None = None,
                 artifacts: list[str | Path] | None = None) -> str | None:
    if not _WANDB_AVAILABLE or os.environ.get("WANDB_MODE") == "disabled":
        return None
    run = wandb.init(project=project, name=run_name, reinit=True)
    run.log(report.to_dict())
    for art in artifacts or []:
        wandb.save(str(art))
    rid = run.id
    run.finish()
    return rid
