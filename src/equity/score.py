"""Quantitative equity measures for transit service areas.

All scorers take GeoPandas frames as input. Tracts are joined to a transit
service-area polygon (a union of buffered stops or isochrones) to compute
the fraction of each protected population that lies within the service area.
"""
from __future__ import annotations

from dataclasses import dataclass

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry.base import BaseGeometry


@dataclass(frozen=True)
class EquityReport:
    """Output of :func:`score_region`. All fractions are in [0, 1]."""

    coverage_total: float
    coverage_low_income: float
    coverage_high_mobility_need: float
    coverage_visible_minority: float
    equity_gap_low_income: float
    equity_gap_mobility: float
    access_to_jobs_p50: float
    access_to_jobs_p90_to_p10_ratio: float

    def to_dict(self) -> dict[str, float]:
        return {
            "coverage_total": self.coverage_total,
            "coverage_low_income": self.coverage_low_income,
            "coverage_high_mobility_need": self.coverage_high_mobility_need,
            "coverage_visible_minority": self.coverage_visible_minority,
            "equity_gap_low_income": self.equity_gap_low_income,
            "equity_gap_mobility": self.equity_gap_mobility,
            "access_to_jobs_p50": self.access_to_jobs_p50,
            "access_to_jobs_p90_to_p10_ratio": self.access_to_jobs_p90_to_p10_ratio,
        }


REQUIRED_TRACT_COLUMNS = (
    "population", "low_income_population", "mobility_need_population",
    "visible_minority_population", "jobs",
)


def _validate(tracts: gpd.GeoDataFrame) -> None:
    missing = [c for c in REQUIRED_TRACT_COLUMNS if c not in tracts.columns]
    if missing:
        raise KeyError(f"tracts is missing required columns: {missing}")
    if tracts.geometry.is_empty.any():
        raise ValueError("tracts has empty geometries")


def coverage_index(tracts: gpd.GeoDataFrame, service_area: BaseGeometry,
                   population_col: str = "population") -> float:
    """Fraction of ``population_col`` whose tract centroid lies in the area."""
    _validate(tracts)
    if population_col not in tracts.columns:
        raise KeyError(f"missing column: {population_col}")
    inside = tracts.geometry.centroid.within(service_area)
    pop_total = float(tracts[population_col].sum())
    if pop_total <= 0:
        return 0.0
    return float(tracts.loc[inside, population_col].sum()) / pop_total


def equity_gap(tracts: gpd.GeoDataFrame, service_area: BaseGeometry,
               protected_col: str, reference_col: str = "population") -> float:
    """Coverage gap between protected and reference populations.

    A positive value means the protected group is *under*-served relative to
    the overall population; zero means parity; negative means over-served.
    """
    cov_ref = coverage_index(tracts, service_area, reference_col)
    cov_protected = coverage_index(tracts, service_area, protected_col)
    return cov_ref - cov_protected


def access_to_jobs(
    tracts: gpd.GeoDataFrame,
    travel_time_minutes: np.ndarray,
    threshold_minutes: float = 45.0,
    decay: str = "cumulative",
    half_life_minutes: float = 30.0,
) -> pd.Series:
    """Cumulative or exponential job-access score per tract (Levinson 2020).

    Args:
        tracts: tract gdf with a ``jobs`` column. Must have N rows.
        travel_time_minutes: (N, N) matrix of off-peak travel times between
            tract centroids in minutes.
        threshold_minutes: for ``cumulative`` decay, jobs reachable within
            this threshold contribute fully; further jobs contribute zero.
        decay: ``cumulative`` or ``exponential``.
        half_life_minutes: only used when ``decay == "exponential"``.

    Returns:
        Series indexed like ``tracts`` with the access-to-jobs score per
        tract (units: number of jobs reachable, weighted by decay).
    """
    _validate(tracts)
    if travel_time_minutes.shape != (len(tracts), len(tracts)):
        raise ValueError("travel_time_minutes must be a square N x N matrix")
    jobs = tracts["jobs"].to_numpy(dtype=float)
    if decay == "cumulative":
        weights = (travel_time_minutes <= threshold_minutes).astype(float)
    elif decay == "exponential":
        # exp(-t / half_life * ln 2)
        weights = np.exp(-np.log(2) * travel_time_minutes / half_life_minutes)
    else:
        raise ValueError(f"unknown decay: {decay}")
    score = weights @ jobs
    return pd.Series(score, index=tracts.index, name="access_to_jobs")


def score_region(tracts: gpd.GeoDataFrame, service_area: BaseGeometry,
                 travel_time_minutes: np.ndarray | None = None,
                 threshold_minutes: float = 45.0) -> EquityReport:
    """Compute a full :class:`EquityReport` for a region.

    Args:
        tracts: census tract gdf (see :data:`REQUIRED_TRACT_COLUMNS`).
        service_area: a polygon (e.g. union of stop buffers) representing
            the area within walkable distance of transit.
        travel_time_minutes: optional N x N centroid travel-time matrix; if
            omitted, access-to-jobs is computed as a degenerate single-tract
            count using only the tract's own jobs.
        threshold_minutes: cumulative-opportunity threshold for jobs access.
    """
    _validate(tracts)
    cov_total = coverage_index(tracts, service_area, "population")
    cov_li = coverage_index(tracts, service_area, "low_income_population")
    cov_mn = coverage_index(tracts, service_area, "mobility_need_population")
    cov_vm = coverage_index(tracts, service_area, "visible_minority_population")

    if travel_time_minutes is None:
        access = pd.Series(tracts["jobs"].to_numpy(dtype=float),
                           index=tracts.index, name="access_to_jobs")
    else:
        access = access_to_jobs(tracts, travel_time_minutes,
                                threshold_minutes=threshold_minutes)
    p50 = float(np.quantile(access, 0.5))
    p10 = float(np.quantile(access, 0.1)) + 1e-9
    p90 = float(np.quantile(access, 0.9))
    return EquityReport(
        coverage_total=cov_total,
        coverage_low_income=cov_li,
        coverage_high_mobility_need=cov_mn,
        coverage_visible_minority=cov_vm,
        equity_gap_low_income=cov_total - cov_li,
        equity_gap_mobility=cov_total - cov_mn,
        access_to_jobs_p50=p50,
        access_to_jobs_p90_to_p10_ratio=p90 / p10,
    )
