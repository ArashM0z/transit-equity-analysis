"""Census-tract loading + synthetic fixture builder for tests / demos."""
from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import Polygon


def load_tracts(path: str | Path) -> gpd.GeoDataFrame:
    """Load a tracts geofile (GeoPackage / Shapefile / GeoJSON)."""
    gdf = gpd.read_file(path)
    if gdf.crs is None:
        raise ValueError(f"{path}: missing CRS")
    if gdf.crs.to_epsg() != 4326:
        gdf = gdf.to_crs("EPSG:4326")
    return gdf


def synthesize_tracts(n: int = 25, seed: int = 0) -> gpd.GeoDataFrame:
    """Synthetic 5x5 grid of square tracts with demographic + jobs columns.

    Tracts in the bottom-left quadrant have higher low-income and
    mobility-need populations, simulating a real-world equity scenario.
    """
    rng = np.random.default_rng(seed)
    side = int(np.sqrt(n))
    if side * side != n:
        raise ValueError("n must be a perfect square")
    rows: list[dict] = []
    for i in range(side):
        for j in range(side):
            poly = Polygon([
                (j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1),
            ])
            disadvantaged = (i < side / 2 and j < side / 2)
            pop = int(rng.integers(2000, 5000))
            low_income = int(pop * (0.45 if disadvantaged else 0.15))
            mobility = int(pop * (0.35 if disadvantaged else 0.10))
            minority = int(pop * (0.55 if disadvantaged else 0.30))
            jobs = int(rng.integers(50, 800))
            rows.append({
                "tract_id": f"T{i:02d}{j:02d}",
                "population": pop,
                "low_income_population": low_income,
                "mobility_need_population": mobility,
                "visible_minority_population": minority,
                "jobs": jobs,
                "geometry": poly,
            })
    gdf = gpd.GeoDataFrame(rows, crs="EPSG:4326")
    return gdf


def synthesize_travel_time(n_tracts: int, seed: int = 0) -> np.ndarray:
    """Square symmetric travel-time matrix between tract centroids."""
    rng = np.random.default_rng(seed)
    t = rng.uniform(5, 90, size=(n_tracts, n_tracts))
    t = (t + t.T) / 2
    np.fill_diagonal(t, 0.0)
    return t


def write_report_csv(report: dict[str, float], path: str | Path) -> None:
    pd.DataFrame([report]).to_csv(path, index=False)
