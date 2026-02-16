# Transit Equity Analysis

Quantitative equity scoring of transit service across census tracts.
Measures used:

| Metric | What it captures |
| --- | --- |
| `coverage_total` | fraction of total population within walking distance of transit |
| `coverage_low_income` | same, restricted to the low-income subpopulation |
| `coverage_high_mobility_need` | same, restricted to mobility-disadvantaged residents |
| `equity_gap_low_income` | `coverage_total − coverage_low_income`. Positive ⇒ low-income residents under-served |
| `equity_gap_mobility` | `coverage_total − coverage_high_mobility_need` |
| `access_to_jobs_p50` | median tract-level cumulative jobs reachable in 45 min |
| `access_to_jobs_p90_to_p10_ratio` | inequality in job-access across tracts |

References:
- Levinson (2020), *The 30-Minute City* — cumulative-opportunity access.
- Foth, Manaugh, El-Geneidy (2013), *Transit equity in the GTHA*.
- Karner & Niemeier (2013), *Civil rights guidance and equity analysis*.

## What's in the box

- Service-area builder: walking-shed buffers (default 400 m) around stops.
- Tract loaders for any geofile geopandas can read (GeoPackage, Shapefile,
  GeoJSON, FlatGeobuf).
- Folium-rendered HTML map with choropleth + service-area overlay + a
  text-summary marker.
- MLflow + Weights & Biases logging of every metric and the produced
  artifacts (`equity_report.json`, `equity_map.html`).

## Quickstart

```bash
pip install -e ".[dev]"

# Demo on a 5x5 synthetic grid (low-income concentrated bottom-left)
WANDB_MODE=disabled equity-score --demo
open equity_map.html  # mac

# Real run
equity-score --tracts data/census/tracts_2021.gpkg \
             --stops data/gtfs/stops.geojson \
             --buffer-m 400 --threshold-min 45
```

The CLI emits a JSON report:

```json
{
  "coverage_total": 0.78,
  "coverage_low_income": 0.62,
  "coverage_high_mobility_need": 0.59,
  "equity_gap_low_income": 0.16,
  "access_to_jobs_p50": 184230.0,
  "access_to_jobs_p90_to_p10_ratio": 4.7
}
```

(Numbers are illustrative — see `data/` and your own region for real values.)

## Data requirements

The tracts GeoDataFrame must contain:

| column | description |
| --- | --- |
| `tract_id` | unique tract identifier |
| `population` | total population |
| `low_income_population` | < poverty line |
| `mobility_need_population` | seniors / mobility-impaired |
| `visible_minority_population` | StatsCan / ACS racial-minority count |
| `jobs` | employment count |
| `geometry` | tract polygon |

Stops must be a point GeoDataFrame in any CRS.

## Layout

```
src/equity/
├── score.py          # coverage, equity gap, access-to-jobs
├── service_area.py   # walking-shed builder
├── io.py             # CSV / geofile loaders + synthetic fixture
├── report.py         # Folium map + MLflow + W&B logging
└── cli.py            # equity-score / equity-report entrypoints
configs/              # default.yaml
tests/                # coverage, gap, access, CLI smoke
```
