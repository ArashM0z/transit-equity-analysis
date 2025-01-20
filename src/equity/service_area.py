"""Build a transit service-area polygon from stops and / or isochrones."""
from __future__ import annotations

import geopandas as gpd
from shapely.geometry import Point
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union


def buffer_stops(stops: gpd.GeoDataFrame, buffer_m: float = 400.0,
                 projected_crs: str = "EPSG:3857") -> BaseGeometry:
    """Walking-shed approximation: ``buffer_m`` around each stop.

    Stops are reprojected to ``projected_crs`` so the buffer is in metres;
    the returned polygon is in that projected CRS.
    """
    if stops.crs is None:
        raise ValueError("stops gdf must have a CRS set")
    stops = stops.to_crs(projected_crs)
    return unary_union(stops.geometry.buffer(buffer_m).to_list())


def from_points(lon_lat: list[tuple[float, float]],
                buffer_m: float = 400.0) -> BaseGeometry:
    """Quick helper for tests: build a service area from raw (lon, lat) tuples."""
    pts = gpd.GeoDataFrame(
        geometry=[Point(x, y) for x, y in lon_lat],
        crs="EPSG:4326",
    )
    return buffer_stops(pts, buffer_m=buffer_m)
