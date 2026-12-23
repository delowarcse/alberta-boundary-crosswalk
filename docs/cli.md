# Command line

```text
crosswalk fetch [--out data/raw] [--only KEY ...]
crosswalk sources
crosswalk build [--config FILE] [--source KEY --target KEY] [--out DIR]
crosswalk build --source-file F --source-id COL --target-file F --target-id COL
                [--population-file F --population-id COL --population-column COL]
                [--crs EPSG:3400] [--sliver-share 0.001] [--out DIR]
crosswalk interpolate --crosswalk CSV --values CSV --columns A,B
                      [--id-column id] [--kind count|rate] [--method population|area] [--out CSV]
crosswalk qa --crosswalk CSV
crosswalk qa [--config FILE] --source KEY --target KEY
crosswalk map [--config FILE] --source KEY --target KEY [--method population|area] [--out HTML]
crosswalk postgis [--config FILE] --source KEY --target KEY [--dsn URL] [--tolerance 1e-6]
crosswalk demo [--out DIR] [--no-maps]
crosswalk app [--config FILE] [--port N] [--address A] [--headless]
```

Without `--config`, commands use the bundled demo sample. `-v` before the command logs progress.

Exit codes: 0 success; 1 when `qa` finds a failing check or `postgis` finds the engines disagree; 2 for a usage error such as an unknown geography or a missing file.

| Command | Network |
|---|---|
| `fetch` | Downloads from Statistics Canada and the Government of Alberta |
| everything else | None. `map` and the app load map tiles in the browser from OpenStreetMap when the map is viewed. |
