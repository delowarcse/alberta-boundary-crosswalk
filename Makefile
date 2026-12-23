.PHONY: install lint format test demo fetch alberta results docs app postgis

install:
	pip install -e ".[dev,app,postgis]"

lint:
	ruff check src tests scripts
	ruff format --check src tests scripts

format:
	ruff format src tests scripts

test:
	python -m pytest

demo:
	crosswalk demo

fetch:
	crosswalk fetch

alberta:
	crosswalk build --config configs/alberta.yaml

results:
	python scripts/results.py

docs:
	mkdocs build --strict

app:
	crosswalk app

postgis:
	docker compose up -d db
	crosswalk postgis --source csd --target fsa
