# Data sources

Every input is public and published under an open licence. `crosswalk fetch` downloads all of them (about 4 minutes, 71 MB) into `data/raw/` and writes `data/raw/manifest.json` with each file's URL, licence, feature count, download date and SHA-256 hash. Raw downloads are not committed; the bundled sample in `data/sample/` is cut from them by `scripts/make_sample.py`.

The figures in this repository come from files downloaded on **2026-12-23**.

## Boundaries

| Key | Geography | Units in Alberta | Publisher and vintage | Native CRS | Licence |
|---|---|---|---|---|---|
| `da` | Dissemination areas | 6,203 | Statistics Canada, 2021 Census cartographic boundary file `lda_000b21s_e` | EPSG:3347 | [Statistics Canada Open Licence](https://www.statcan.gc.ca/en/reference/licence) |
| `csd` | Census subdivisions (municipalities and First Nation reserves) | 423 | Statistics Canada, 2021 Census (`lcsd000b21s_e`) | EPSG:3347 | Statistics Canada Open Licence |
| `cd` | Census divisions | 19 | Statistics Canada, 2021 Census (`lcd_000b21s_e`) | EPSG:3347 | Statistics Canada Open Licence |
| `fsa` | Forward sortation areas | 154 | Statistics Canada, 2021 Census (`lfsa000b21s_e`) | EPSG:3347 | Statistics Canada Open Licence |
| `fed` | Federal electoral districts, 2013 Representation Order | 34 | Statistics Canada, 2021 Census boundary files (`lfed000b21s_e`) | EPSG:3347 | Statistics Canada Open Licence |
| `school_public` | Public school authorities | 42 | Government of Alberta, Alberta Education, live service read on the download date | EPSG:3400 | [Open Government Licence - Alberta](https://open.alberta.ca/licence) |
| `school_separate` | Separate school authorities | 17 | Government of Alberta, Alberta Education, live service read on the download date | EPSG:3400 | Open Government Licence - Alberta |

Statistics Canada boundaries are read from its [2021 cartographic boundary file map service](https://geo.statcan.gc.ca/geo_wa/rest/services/2021/Cartographic_boundary_files/MapServer) with `where=PRUID='48'` (Alberta); the same files can be downloaded by hand from the [2021 Census boundary files page](https://www12.statcan.gc.ca/census-recensement/2021/geo/sip-pis/boundary-limites/index2021-eng.cfm?year=21). Cartographic files are generalized and follow shorelines, where the digital boundary files extend into water; reference date 2021-01-01. Layer names in the table are the service layer names.

The school authority layers are read from the Government of Alberta [school and school authority boundary service](https://geospatial.alberta.ca/titan/rest/services/nadc/edu_school_and_school_authority_boundary/MapServer) (layers 3 and 7), listed on the Alberta open data portal as [Education - Authorities District](https://open.alberta.ca/opendata/7b748476-27fb-40a1-a382-841f1e04b8a9) and [Education - Authorities Public](https://open.alberta.ca/opendata/2381fb1c-0d52-4ac4-882d-44abb448435e). The publisher describes them as an approximated visualization that "contains a number of problems that can impact display and analysis", including gaps and slivers; legal boundaries are set by Ministerial Order. Public authorities cover 630,636 km2 of the 662,715 km2 the census boundaries cover; national parks, some improvement districts and most reserves lie outside them.

The 2013 federal electoral districts are the only federal districts in the 2021 boundary files. They were replaced by the 2023 Representation Order at the 2025 election, so the `csd_to_fed` crosswalk is for data reported on the older districts.

## Census counts

Population and total private dwellings, 2021 Census of Population, from the [Census Profile web data service](https://www12.statcan.gc.ca/wds-sdw/2021profile-profil2021-eng.cfm) (SDMX), characteristics 1 and 4:

| Key | Table | Alberta rows | Blank population |
|---|---|---|---|
| `census_da` | `DF_DA`, dissemination areas | 6,203 | 21 |
| `census_csd` | `DF_CSD`, census subdivisions | 423 | 8 (all reserves) |
| `census_cd` | `DF_CD`, census divisions | 19 | 0 |
| `census_fsa` | `DF_FSA`, forward sortation areas | 154 | 0 |

Blank values are areas that were incompletely enumerated or suppressed. They are kept blank, never treated as zero; see [Methods](methods.md#limits). Statistics Canada Open Licence.

The Alberta total is 4,262,635 people in all three tables.

## Manual fallback

If a service is down, download the same files by hand:

1. From the 2021 Census boundary files page, choose **Cartographic boundary files**, the geographic level, **Shapefile** and English, and save the zip. Unzip, keep Alberta (`PRUID == "48"`), and save as `data/raw/<key>.geojson` (any format GeoPandas can read works if you change the path in `configs/alberta.yaml`).
2. For school authorities, the open data pages above link to `SchoolJurisdictions.zip`.
3. For census counts, download the Census Profile CSV for the geographic level from the 2021 Census Profile pages on the Statistics Canada website, and write `id,population,dwellings` files as `data/raw/census_<key>.csv`.

## What is not used

- **No health geographies.** Health zones and local geographic areas are left out on purpose; see [Indigenous data sovereignty](data-sovereignty.md).
- **No personal data.** All inputs are boundaries and published aggregate counts.
