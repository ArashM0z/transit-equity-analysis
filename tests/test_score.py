import geopandas as gpd
import numpy as np
import pytest
from shapely.geometry import Point, Polygon

from equity.io import synthesize_tracts, synthesize_travel_time
from equity.score import (
    access_to_jobs,
    coverage_index,
    equity_gap,
    score_region,
)


def test_full_coverage_when_service_area_covers_everything():
    tracts = synthesize_tracts(n=9, seed=0)
    bounds = tracts.total_bounds
    huge = Polygon([
        (bounds[0] - 1, bounds[1] - 1), (bounds[2] + 1, bounds[1] - 1),
        (bounds[2] + 1, bounds[3] + 1), (bounds[0] - 1, bounds[3] + 1),
    ])
    assert coverage_index(tracts, huge, "population") == 1.0


def test_zero_coverage_for_disjoint_service_area():
    tracts = synthesize_tracts(n=9, seed=0)
    bounds = tracts.total_bounds
    far = Polygon([
        (bounds[2] + 10, bounds[3] + 10), (bounds[2] + 11, bounds[3] + 10),
        (bounds[2] + 11, bounds[3] + 11), (bounds[2] + 10, bounds[3] + 11),
    ])
    assert coverage_index(tracts, far, "population") == 0.0


def test_equity_gap_positive_when_low_income_concentrated_outside_service_area():
    tracts = synthesize_tracts(n=25, seed=0)
    # service area covers only the top-right quadrant, where low-income is sparse
    sa = Polygon([(3, 3), (5, 3), (5, 5), (3, 5)])
    gap = equity_gap(tracts, sa, "low_income_population")
    assert gap > 0


def test_access_to_jobs_cumulative_sums_jobs_within_threshold():
    tracts = synthesize_tracts(n=9, seed=0)
    # zero travel time between all tracts -> every tract accesses every job
    tt = np.zeros((9, 9))
    score = access_to_jobs(tracts, tt, threshold_minutes=10)
    assert score.iloc[0] == float(tracts["jobs"].sum())


def test_access_to_jobs_exponential_monotonic_in_travel_time():
    tracts = synthesize_tracts(n=9, seed=0)
    tt_low = np.full((9, 9), 5.0)
    tt_high = np.full((9, 9), 60.0)
    np.fill_diagonal(tt_low, 0.0)
    np.fill_diagonal(tt_high, 0.0)
    low = access_to_jobs(tracts, tt_low, decay="exponential", half_life_minutes=30)
    high = access_to_jobs(tracts, tt_high, decay="exponential", half_life_minutes=30)
    assert (low.to_numpy() > high.to_numpy()).all()


def test_score_region_returns_finite_values():
    tracts = synthesize_tracts(n=25, seed=0)
    sa = Polygon([(0, 0), (5, 0), (5, 5), (0, 5)])
    tt = synthesize_travel_time(len(tracts), seed=0)
    rep = score_region(tracts, sa, travel_time_minutes=tt)
    d = rep.to_dict()
    assert all(np.isfinite(v) for v in d.values())
    assert 0 <= rep.coverage_total <= 1


def test_missing_column_raises_keyerror():
    bad = gpd.GeoDataFrame({
        "tract_id": ["A"], "population": [100],
        "geometry": [Polygon([(0, 0), (1, 0), (1, 1), (0, 1)])],
    }, crs="EPSG:4326")
    with pytest.raises(KeyError):
        coverage_index(bad, Point(0.5, 0.5).buffer(2))
