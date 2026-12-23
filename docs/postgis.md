# PostGIS

The same crosswalk can be built in PostGIS with one SQL query (`crosswalk/postgis.py`), and compared with the GeoPandas result. Both start from the same harmonized layers, so a difference would come from the method, not the inputs.

## Run it

```bash
pip install -e ".[postgis]"
docker compose up -d db
crosswalk postgis --source csd --target fsa
```

`docker-compose.yml` starts PostGIS 16 with PostGIS 3.4 on `127.0.0.1:5432`, with a throwaway user and password that match the default connection string. Set `CROSSWALK_DSN` (or `--dsn`) to use another database, for example `postgresql+psycopg://user:password@host:5432/db`.

The command loads three tables (`cw_source`, `cw_target`, `cw_population`, each with a GiST index), runs the query, writes the SQL result to `outputs/demo/postgis/<pair>.csv`, and prints a comparison:

| Field | Meaning |
|---|---|
| `rows_geopandas`, `rows_postgis` | Rows from each engine |
| `only_in_geopandas`, `only_in_postgis` | Pieces one engine kept and the other did not |
| `max_diff_<weight>` | Largest absolute difference in each weight |
| `max_relative_diff_area`, `max_relative_diff_population` | Largest relative difference in piece area and people |
| `basis_disagreements` | Rows where the engines disagree on the weight basis |
| `agrees` | All of the above within `--tolerance` (default 1e-6) |

It exits with 1 if the engines disagree, so it can gate a pipeline.

## The query

The SQL follows the same steps as GeoPandas: `ST_Intersection` for every pair found by `ST_Intersects`, zero-area pieces dropped, the same sliver rule, people allocated from `cw_population` by the share of each small area inside the piece, and window functions (`SUM(...) OVER (PARTITION BY source_id)`) for the weights. Empty units fall back to area weights with `COALESCE`.

## In CI

The `postgis` job in `.github/workflows/ci.yml` starts a PostGIS service container and compares four demo crosswalks on every push; the comparison files are uploaded as the `postgis-comparison` artifact. See [Results](results.md) for the figures.
