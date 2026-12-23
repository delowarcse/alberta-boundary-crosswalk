# Changelog

All notable changes are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-12-23

### Added

- `crosswalk fetch`: downloads 2021 census boundaries (dissemination areas, census subdivisions, census divisions, FSAs, federal electoral districts) and census counts from Statistics Canada, and public and separate school authorities from the Government of Alberta, with a manifest of URLs, licences, dates and hashes.
- Harmonizing of any polygon layer: reprojection to one projected CRS, repair of invalid geometry, merging of duplicate IDs, and a report of every change.
- `crosswalk build`: crosswalks with area weights, population weights from a small-area population layer, target-side shares, sliver removal and coverage, from a config or from two files.
- `crosswalk interpolate`: moves counts and rates through a crosswalk by either method.
- `crosswalk qa`: weight sums, ranges, duplicates, unmatched and partly covered units, slivers, empty units, and layer reports, as Markdown and JSON.
- Scoring against published counts where both geographies have them.
- `crosswalk postgis`: the same crosswalk in PostGIS SQL, compared with GeoPandas; docker-compose for the database.
- `crosswalk map` and a Streamlit app (`crosswalk app`) with folium maps, downloads and uploads.
- Ten published Alberta crosswalks with quality reports, a bundled Calgary-area sample, a documentation site, a Dockerfile and CI.
