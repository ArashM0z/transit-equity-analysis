FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# geopandas needs system libs for gdal / geos / proj
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential git libgdal-dev libgeos-dev libproj-dev \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml ./
COPY src ./src
COPY configs ./configs
COPY README.md LICENSE ./

RUN pip install --upgrade pip setuptools wheel \
 && pip install -e ".[dev]"

ENTRYPOINT ["equity-score"]
CMD ["--demo"]
