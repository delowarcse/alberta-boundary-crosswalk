# Contributing

Thank you for considering a contribution. Bug reports, questions, documentation fixes, new boundary sources, new checks and code are all welcome. You do not need to write code to help: a clearer explanation in the methods page, or a note about how you use a crosswalk at work, is just as useful.

## Set up

```bash
git clone https://github.com/delowarcse/alberta-boundary-crosswalk
cd alberta-boundary-crosswalk
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev,app,postgis]"
```

## Check your change

```bash
make lint      # ruff check and format check
make test      # pytest with coverage, about 2 minutes
make demo      # every step on the bundled sample, about 40 seconds
make docs      # build the documentation site
```

On Windows without `make`, run the commands from the Makefile directly, for example `python -m pytest` or `crosswalk demo`. For the PostGIS test, start the database with `docker compose up -d db`, set `CROSSWALK_DSN=postgresql+psycopg://crosswalk:crosswalk@localhost:5432/crosswalk` and run `python -m pytest -m postgis`.

After changing how crosswalks are built, rebuild the published crosswalks and the results page:

```bash
crosswalk fetch
crosswalk build --config configs/alberta.yaml
python scripts/results.py
```

## Submit

1. Open an issue first for anything larger than a small fix, so we can agree on the approach.
2. Create a branch, make focused commits with clear messages, and add or update tests.
3. Keep the rules of the project:
   - public boundaries and published aggregate counts only; no health, personal or community-owned data;
   - every source cited with its URL, licence, vintage and CRS in `docs/data.md`;
   - every number in the README or docs comes from running the code;
   - weights must still add to 1 for every unit (the tests check this);
   - everything after `crosswalk fetch` runs offline;
   - plain ASCII in documentation.
4. Open a pull request and fill in the template. CI must pass, including the PostGIS comparison.

## Good first issues

Issues labelled `good first issue` are small and self-contained, with pointers to the files involved. Comment on one to claim it.

## Releasing (maintainers)

1. Update `CHANGELOG.md` and the version in `pyproject.toml`, `src/crosswalk/__init__.py` and `CITATION.cff`.
2. Tag `vX.Y.Z` and publish a GitHub release with the Alberta crosswalk CSVs attached. The release workflow builds the package and publishes it to PyPI through trusted publishing, and Zenodo archives the release with a DOI.
