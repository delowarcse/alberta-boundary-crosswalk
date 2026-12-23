# Data dictionary

## Crosswalk CSV

`outputs/alberta/crosswalks/<source>_to_<target>.csv`, and every file `crosswalk build` writes. One row per piece: the part of a source unit that falls inside a target unit.

| Column | Type | Meaning |
|---|---|---|
| `source_id` | text | ID of the source unit, as in the source layer (for example `CSDUID` 4806016 for Calgary) |
| `source_name` | text | Name of the source unit, if the layer has names |
| `target_id` | text | ID of the target unit |
| `target_name` | text | Name of the target unit, if the layer has names |
| `area_m2` | number | Area of the piece in square metres, in EPSG:3400 |
| `population` | number | People in the piece, from 2021 dissemination area counts spread evenly within each dissemination area (fractional) |
| `area_weight` | 0 to 1 | Share of the source unit's covered area in this target. Adds to 1 over each `source_id` |
| `population_weight` | 0 to 1 | Share of the source unit's people in this target. Adds to 1 over each `source_id` |
| `target_area_share` | 0 to 1 | Share of the target unit's covered area that comes from this source. Adds to 1 over each `target_id` |
| `target_population_share` | 0 to 1 | Share of the target unit's people that come from this source. Adds to 1 over each `target_id` |
| `weight_basis` | text | `population`; or `area (no population)` when the source unit has nobody in it and its population weights are its area weights; or `area` when the crosswalk was built without a population layer |

IDs are text: keep leading zeros (school authority codes such as `0052`) by reading them as strings, for example `pd.read_csv(path, dtype={"source_id": str, "target_id": str})`.

Weights are written with 10 significant digits, so sums read back from the CSV are within 1e-9 of 1.

### Which weight to use

| You are moving | From source to target | Use |
|---|---|---|
| A count (people, cases, dollars, dwellings) | split each source value | `population_weight` (or `area_weight` for things spread by land, such as crop area) |
| A rate or average (per cent, per 1,000, mean) | average into each target | `target_population_share` (or `target_area_share`) |

`crosswalk interpolate --kind count|rate --method population|area` picks the column for you.

### Published Alberta crosswalks

| File | Rows | Use it to move data reported by | onto |
|---|---|---|---|
| `csd_to_fsa.csv` | 598 | municipality or reserve | postal area (FSA) |
| `fsa_to_csd.csv` | 598 | postal area | municipality or reserve |
| `cd_to_fsa.csv` | 191 | census division | postal area |
| `fsa_to_cd.csv` | 191 | postal area | census division |
| `da_to_fsa.csv` | 6,203 | dissemination area | postal area |
| `csd_to_school_public.csv` | 535 | municipality or reserve | public school authority |
| `csd_to_school_separate.csv` | 232 | municipality or reserve | separate school authority |
| `fsa_to_school_public.csv` | 289 | postal area | public school authority |
| `da_to_school_public.csv` | 6,679 | dissemination area | public school authority |
| `csd_to_fed.csv` | 461 | municipality or reserve | federal electoral district (2013 order) |

## Quality report

`outputs/alberta/qa/<pair>_qa.json` and `.md`. The JSON has a `summary` (rows, units, units split, population allocated, overall status) and a list of `checks`, each with `check`, `status` (`pass`, `warn` or `fail`), `detail`, and for some checks the affected `units`. The checks are described in [Methods](methods.md#5-check).

## Run summary

`outputs/alberta/run_summary.json` lists each pair with its row count, status and build time, the layer reports (invalid geometries repaired, duplicate IDs merged, self-overlap), and, where both geographies have published counts, the scores against them (see [Results](results.md)).

## Layer report fields

| Field | Meaning |
|---|---|
| `features_in`, `features_out` | Units read and kept |
| `crs_in`, `crs` | CRS as read and after reprojection |
| `empty_geometries_dropped`, `missing_ids_dropped` | Rows dropped |
| `invalid_geometries_fixed`, `invalid_reasons` | Geometries repaired and GEOS's reason for each |
| `area_change_from_fixes_m2` | Rough size of the repairs |
| `duplicate_id_rows_merged` | Rows merged because they shared an ID |
| `multipart_features` | Units made of more than one polygon |
| `total_area_km2` | Total area after harmonizing |
| `self_overlap_m2` | Area where two units of the layer overlap |
