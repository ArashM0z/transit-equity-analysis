.PHONY: install dev lint type test demo score map docker clean

install:
	pip install -e .

dev:
	pip install -e ".[dev]"

lint:
	ruff check src tests

type:
	mypy src

test:
	pytest --cov=equity --cov-report=term-missing

demo:
	WANDB_MODE=disabled equity-score --demo

score:
	WANDB_MODE=disabled equity-score --tracts data/census/tracts.gpkg --stops data/gtfs/stops.geojson

docker:
	docker build -t transit-equity:latest .

clean:
	rm -rf build dist *.egg-info .pytest_cache .mypy_cache .ruff_cache mlruns wandb
