"""Transit equity scoring across census tracts.

Provides quantitative measures of how transit service is distributed across
populations:
- Access-to-jobs index (cumulative-opportunity measure, Levinson 2020)
- Coverage of low-income / mobility-disadvantaged populations
- Equity gap between protected and reference groups
"""

from equity.score import (
    EquityReport,
    access_to_jobs,
    coverage_index,
    equity_gap,
    score_region,
)

__all__ = [
    "EquityReport",
    "access_to_jobs",
    "coverage_index",
    "equity_gap",
    "score_region",
]
__version__ = "0.3.0"
