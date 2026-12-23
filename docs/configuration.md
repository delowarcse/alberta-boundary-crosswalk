# Configuration

A YAML file; paths are relative to the file. `configs/alberta.yaml` and `configs/demo.yaml` are complete examples.

| Key | Default | Meaning |
|---|---|---|
| `crs` | `EPSG:3400` | Projected CRS all layers are reprojected to before areas are measured. Must be projected (metres or feet). |
| `data_dir` | `.` | Folder that geography, population and truth paths are relative to. |
| `output_dir` | `outputs` | Where crosswalks, quality reports, maps and cached layers go. |
| `geographies.<key>.path` | required | Boundary file: anything GeoPandas reads (shapefile, GeoPackage, GeoJSON, ...). |
| `geographies.<key>.id` | required | Column with the unit ID. Read as text. |
| `geographies.<key>.name` | none | Column with the unit name. |
| `geographies.<key>.layer` | none | Layer name in a multi-layer file such as a GeoPackage. |
| `geographies.<key>.label` | key | Label for maps and the app. |
| `population.geography` | none | A geography key whose units carry population (usually dissemination areas). |
| `population.path`, `population.id` | none | Or a separate boundary file and its ID column. Give `geography` or `path`, not both. |
| `population.column` | `population` | The count, in the boundary file or in `table`. |
| `population.table`, `population.table_id` | none, `id` | A CSV holding the count, joined on `table_id`. |
| `truth.<key>.table` | none | Published counts for a geography, used only to score interpolation. |
| `truth.<key>.id`, `.columns` | `id`, `[population, dwellings]` | ID column and the columns to score. |
| `pairs` | `[]` | Source and target keys that `crosswalk build` builds when no `--source` is given. |
| `options.sliver_share` | `0.001` | A piece smaller than this share of both its units is a sliver and is dropped. |
| `options.min_coverage` | `0.99` | Units with less of their area covered are reported, and left out of scoring. |

Harmonized layers are cached as GeoPackages in `<output_dir>/layers/` and reused until the source file changes; delete the folder to force a rebuild.
