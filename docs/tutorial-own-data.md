# Your own boundaries

You have data reported on one set of boundaries and need it on another. This walks through it with two files.

## What you need

- **Source boundaries**: the geography your data is reported on, as a shapefile, GeoPackage or GeoJSON, with an ID column.
- **Target boundaries**: the geography you need, with an ID column.
- **Optional: small-area population**: polygons much smaller than either (Statistics Canada dissemination areas are a good choice in Canada) with a population count, as a column or a separate CSV. Without it you get area weights only.

Any CRS is fine as long as the files declare one; everything is reprojected to a projected CRS before areas are measured. Outside Alberta, pass `--crs` with an equal-area or local projected CRS for your region (for example EPSG:3347 for all of Canada).

## Two files on the command line

```bash
crosswalk build \
  --source-file regions.gpkg --source-id REGION_ID --source-name REGION_NAME \
  --target-file districts.shp --target-id DIST_CODE \
  --population-file da.gpkg --population-id DAUID --population-column pop2021 \
  --out outputs/regions
```

This writes `outputs/regions/crosswalks/source_to_target.csv` and a quality report in `outputs/regions/qa/`. Read the report first:

```bash
crosswalk qa --crosswalk outputs/regions/crosswalks/source_to_target.csv
```

## A config, for anything you will rerun

```yaml
# my-config.yaml; paths are relative to this file
crs: EPSG:3400
data_dir: data
output_dir: outputs/mine
geographies:
  region:   {path: regions.gpkg, id: REGION_ID, name: REGION_NAME}
  district: {path: districts.shp, id: DIST_CODE}
  da:       {path: da.gpkg, id: DAUID}
population:
  geography: da
  column: pop2021            # a column of da.gpkg; or give table: and table_id: for a CSV
pairs:
  - {source: region, target: district}
```

```bash
crosswalk build --config my-config.yaml
crosswalk map --config my-config.yaml --source region --target district
```

See [Configuration](configuration.md) for every option.

## Move your data

Counts (people, cases, spending) are split and added:

```bash
crosswalk interpolate --crosswalk outputs/mine/crosswalks/region_to_district.csv \
  --values my_counts.csv --id-column REGION_ID --columns clients,visits \
  --kind count --method population --out district_counts.csv
```

Rates and averages are averaged with target-side weights:

```bash
crosswalk interpolate --crosswalk outputs/mine/crosswalks/region_to_district.csv \
  --values my_rates.csv --id-column REGION_ID --columns rate_per_1000 \
  --kind rate --method population --out district_rates.csv
```

Each output column has a `<column>_missing_sources` partner counting the source units that overlap the target but had no value.

## Before you publish

- Read the quality report. Partly covered units have had their weights rescaled; decide whether that is right for them.
- Say which weights you used, and why.
- Suppress small counts after interpolation, not only before: a split can turn a safe count into an identifying one.
- If your data is about First Nations, Metis or Inuit people, read [Indigenous data sovereignty](data-sovereignty.md) first.
