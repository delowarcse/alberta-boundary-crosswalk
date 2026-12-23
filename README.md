# alberta-boundary-crosswalk

[![CI](https://github.com/delowarcse/alberta-boundary-crosswalk/actions/workflows/ci.yml/badge.svg)](https://github.com/delowarcse/alberta-boundary-crosswalk/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)
[![Docs](https://img.shields.io/badge/docs-mkdocs-blue.svg)](https://delowarcse.github.io/alberta-boundary-crosswalk/)

Reconciling mismatched geographic boundaries across Alberta ministries and agencies, with reproducible crosswalks, area- and population-weighted interpolation, automated spatial quality checks, and interactive maps. Built only from public boundaries and public census counts.

**Try it online:** the hosted map app is being deployed to Streamlit Community Cloud. Until it is, `crosswalk demo` builds six crosswalks on your computer in about 10 seconds, and `crosswalk app` opens the same app.

## Why this matters

Organizations report on different maps. Municipal data comes by census subdivision, anything tied to a postal code comes by forward sortation area (FSA), school boards report by school authority, and federal data by electoral district. To compare an indicator across them, each unit of one map has to be shared out among the units of the other, and that share is often worked out once, by hand, and never written down. The choice matters: moving 2021 census division populations to Alberta's FSAs by land area gives a weighted error of 136.7% against the published FSA counts, and by where people live, 1.95%. A documented, checked crosswalk lets analysts in different organizations get the same answer and say how they got it.

## What it does

- **Builds a crosswalk between any two boundary files** (shapefile, GeoPackage, GeoJSON): one row per piece where a source unit overlaps a target unit, with area weights, population weights from a small-area population layer, and target-side shares.
- **Harmonizes the layers first**: reprojects both to one projected CRS (EPSG:3400, NAD83 / Alberta 10-TM, by default), repairs invalid geometry, merges duplicate IDs, and reports every change.
- **Checks the result**: weights add to 1 for every source unit and target shares for every target unit; unmatched and partly covered units are listed; slivers from boundaries that trace the same line slightly differently are removed and measured. Every crosswalk gets a Markdown and JSON quality report.
- **Moves data through it**: counts are split and added, rates are averaged with target-side weights, by either method.
- **Measures the method**: where both geographies have published counts, it scores area and population weighting against them.
- **Two engines**: the same crosswalk rebuilt in PostGIS SQL and compared row by row with GeoPandas.
- **Maps and an app**: folium maps, static figures, and a Streamlit app to pick two geographies, switch methods, see the map and quality report, download the crosswalk, or upload a CSV to move your own values.
- **Ready-made Alberta crosswalks**: ten province-wide crosswalk CSVs in [`outputs/alberta/crosswalks/`](outputs/alberta/crosswalks/) with a [data dictionary](docs/data-dictionary.md), usable without running any code.

![The map app: Calgary-area census subdivisions shaded by the share of their people in their main FSA](docs/img/app-map.png)

Every crosswalk comes with a quality report:

![The quality report tab for census subdivisions to FSAs](docs/img/app-quality.png)

## Quick start

Python 3.10 or later. GeoPandas installs from wheels on Windows, macOS and Linux; no separate GDAL install is needed.

```bash
git clone https://github.com/delowarcse/alberta-boundary-crosswalk
cd alberta-boundary-crosswalk
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[app]"

crosswalk demo                     # six crosswalks on the bundled Calgary-area sample
crosswalk app                      # the map app on http://localhost:8501
```

On your own boundaries:

```bash
crosswalk build \
  --source-file regions.gpkg --source-id REGION_ID \
  --target-file districts.shp --target-id DIST_CODE \
  --out outputs/regions
crosswalk qa --crosswalk outputs/regions/crosswalks/source_to_target.csv
crosswalk interpolate --crosswalk outputs/regions/crosswalks/source_to_target.csv \
  --values my_counts.csv --id-column REGION_ID --columns clients \
  --kind count --method area --out district_counts.csv
```

Add `--population-file`, `--population-id` and `--population-column` for population weights. For repeated work, a YAML config lists the geographies, the population layer and the pairs to build; see [Your own boundaries](docs/tutorial-own-data.md) and the [configuration reference](docs/configuration.md). A Dockerfile runs the app without a Python install: `docker build -t crosswalk . && docker run --rm -p 8501:8501 crosswalk`.

The whole province:

```bash
crosswalk fetch                                  # public downloads, about 4 minutes, 71 MB
crosswalk build --config configs/alberta.yaml    # ten crosswalks, about 4 minutes
```

| Command | What it does |
|---|---|
| `crosswalk fetch` | Downloads the public boundaries and census counts, with a manifest of URLs, licences, dates and SHA-256 hashes |
| `crosswalk build` | Builds crosswalks from a config or from two files |
| `crosswalk interpolate` | Moves counts or rates through a crosswalk |
| `crosswalk qa` | Writes the quality report for a crosswalk |
| `crosswalk map` | Writes an interactive HTML map and a static PNG |
| `crosswalk postgis` | Rebuilds a crosswalk in PostGIS and compares it with GeoPandas |
| `crosswalk app` | Opens the map app |

## Method

1. **Harmonize.** Both layers are reprojected to one projected CRS so areas are in square metres, invalid geometries are repaired, and duplicate IDs are merged into one multipart unit. Each layer gets a report of what changed.
2. **Intersect.** A spatial index finds every pair of units whose bounding boxes overlap; each pair is intersected, and pieces with zero area (units that only share an edge) are dropped.
3. **Remove slivers.** A piece smaller than 0.1% of both its source and its target unit is boundary noise, where two publishers trace the same line slightly differently. A piece that is small for one unit but most of the other (a reserve inside a county) is real and kept. Removed slivers are listed with their area and people.
4. **Weight.** The area weight of a piece is its share of the source unit's area. Its population weight is its share of the source unit's people, assuming people are spread evenly within each dissemination area, the smallest unit with published counts. A unit with nobody in it falls back to area weights and is flagged.
5. **Check.** Weights are checked to add to 1 for every unit, and coverage, unmatched units and slivers are reported.

Key decisions and trade-offs:

- **Population weights over area weights by default.** Alberta's rural FSAs and counties are thousands of square kilometres with most people in a few towns, so area weights send people to whichever unit has the most farmland. Population weights are better for anything spread like people, and no better than the even-spread assumption inside each dissemination area.
- **Dissemination areas as the population layer.** They are the smallest geography with public counts and nest in census subdivisions and divisions. Finer data (dissemination blocks, building footprints) would do better in large rural units.
- **Cartographic, not digital, boundary files.** They follow shorelines, so area weights do not count lakes as land.
- **Floating-point crumbs are zero.** Clipping along a shared edge leaves about 1e-10 people in units nobody lives in; pieces under one millionth of a person count as empty, so those units fall back to area weights instead of splitting by rounding error. Both engines apply the same floor.

Assumptions and limits are set out in [Methods](docs/methods.md).

## Results

From `crosswalk fetch`, `crosswalk build --config configs/alberta.yaml` and `python scripts/results.py`, on data downloaded 2026-12-23. The full tables are in [Results](docs/results.md).

**Ten Alberta crosswalks across seven geographies** (6,203 dissemination areas, 423 census subdivisions, 19 census divisions, 154 FSAs, 34 federal electoral districts, 42 public and 17 separate school authorities). In every one, area and population weights add to 1 for every source unit, and target shares to 1 for every target unit, within 1e-6. The full build takes about 4 minutes on a laptop; the largest crosswalk, dissemination areas to public school authorities, has 6,679 rows.

**Area against population weighting, scored on published 2021 counts** (weighted absolute percentage error):

| Moving | Variable | Area weights | Population weights |
|---|---|---|---|
| Census subdivisions to FSAs | population | 43.72% | 1.96% |
| Census subdivisions to FSAs | private dwellings | 44.65% | 11.07% |
| FSAs to census subdivisions | population | 45.82% | 0.92% |
| Census divisions to FSAs | population | 136.67% | 1.95% |
| FSAs to census divisions | population | 7.87% | 0.32% |

![Weighted error by pair and method](docs/img/error_by_pair.png)

Two things keep these numbers honest. Dissemination areas nest in FSAs, yet their counts differ from the published FSA counts by 1.95%, so no method can do better than 1.95% against FSAs. And population weights are built from the same people they are scored on, so private dwellings, which they were not built from, are the fairer test: 11.07% for census subdivisions to FSAs, against 44.65% by area.

**How much the choice moves.** Of the 48 census subdivisions that fall in more than one FSA, switching from area to population weights moves on average 19.0% of a subdivision to a different FSA, up to 82.4%, and changes the FSA that receives the largest share for 19 of them. Going the other way, FSAs to census subdivisions, it moves 62.6% on average.

**GeoPandas and PostGIS agree.** On four crosswalks of the bundled sample, the two engines produce the same rows, and the largest gap in any weight is 7.6e-14.

**Quality findings.** Census subdivisions to public school authorities: Blood 148A overlaps no public school authority, and 20 census subdivisions (national parks, improvement districts and First Nation reserves) are less than 99% covered, because they lie outside provincial school authorities. 162 slivers were removed, 149.8 km2 holding 498 people.

**Tests.** 77 tests with 96% line coverage, including weights summing to 1 on the real sample and the PostGIS comparison when a database is available.

## Data

All inputs are public, published under open licences, and downloaded by `crosswalk fetch`, which records each file's URL, licence, feature count, download date and SHA-256 hash in `data/raw/manifest.json`. The figures here come from files downloaded on **2026-12-23**. Raw downloads are not committed; a Calgary-area sample (Census Division 6) cut from them by `scripts/make_sample.py` is in `data/sample/`.

| Data | Publisher | Vintage | Licence |
|---|---|---|---|
| Dissemination areas, census subdivisions, census divisions, FSAs, federal electoral districts (cartographic boundary files, [map service](https://geo.statcan.gc.ca/geo_wa/rest/services/2021/Cartographic_boundary_files/MapServer)) | Statistics Canada | 2021 Census, reference date 2021-01-01 | [Statistics Canada Open Licence](https://www.statcan.gc.ca/en/reference/licence) |
| Population and private dwellings ([Census Profile web data service](https://www12.statcan.gc.ca/wds-sdw/2021profile-profil2021-eng.cfm)) | Statistics Canada | 2021 Census of Population | Statistics Canada Open Licence |
| Public and separate school authorities ([map service](https://geospatial.alberta.ca/titan/rest/services/nadc/edu_school_and_school_authority_boundary/MapServer), [open data listing](https://open.alberta.ca/opendata/7b748476-27fb-40a1-a382-841f1e04b8a9)) | Government of Alberta, Alberta Education | Live service, read on the download date | [Open Government Licence - Alberta](https://open.alberta.ca/licence) |

Statistics Canada boundaries are published in EPSG:3347 and the Alberta layers in EPSG:3400; all work is done in EPSG:3400. Every URL, layer, CRS and caveat is in [Data sources](docs/data.md).

## Governance and privacy

The project holds no personal information. Its inputs are boundaries and aggregate census counts that Statistics Canada has already published with its own confidentiality rules applied: no record-level data and nothing collected. After `crosswalk fetch`, the only network use is the map tiles your browser loads from OpenStreetMap. The app runs on your own computer, with Streamlit's usage statistics turned off.

Organizations that use it on their own indicators should still treat the outputs with care. Moving a small count into a smaller unit can make it look more precise than it is, and can bring a number below the threshold an organization suppresses at. Under Alberta's Protection of Privacy Act (POPA) and Access to Information Act (ATIA), a public body remains responsible for what it publishes from its data; the quality report and the documented method are meant to support that review, not to replace it. This is not legal advice.

Crosswalks are often used to compare First Nations and Metis communities with others. This project works only with public boundaries and public census counts, consistent with the OCAP principles (ownership, control, access and possession) under which First Nations communities control data about themselves. Health zones, local geographic areas and any health or service indicator are left out on purpose. Eight Alberta reserves, including Tsuu T'ina Nation 145, Saddle Lake 125 and Stoney 142, 143, 144, have no published 2021 count, and the eight Metis Settlements are not separate census subdivisions in the 2021 files, so these crosswalks cannot report on them separately. See [Indigenous data sovereignty and OCAP](docs/data-sovereignty.md).

## Limitations and next steps

- **Even spread within dissemination areas.** Population weights assume people are spread evenly inside each dissemination area; in large rural ones that is wrong. Dissemination block counts or building footprints would tighten it.
- **One year, one province.** 2021 boundaries and counts only. FSAs and school authorities change, and the publisher describes the school authority layers as approximate.
- **Older federal districts.** The 2021 files carry the 2013 Representation Order, replaced at the 2025 election.
- **Only population and dwellings can be scored.** Other indicators (clients, cases, students) may be spread unlike either.
- Next: dissemination block weights, the 2023 federal districts, and the Alberta crosswalk CSVs as release assets.

## Author

Delowar Hossain, PhD. [linkedin.com/in/delowar-hossain-phd-2bb479b9](https://www.linkedin.com/in/delowar-hossain-phd-2bb479b9)
