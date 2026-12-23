"""The same crosswalk built in PostGIS with SQL, and compared with GeoPandas.

Both engines start from the same harmonized layers, so any difference comes
from the two implementations of the method, not from the inputs.
"""

from __future__ import annotations

import os

import geopandas as gpd
import numpy as np
import pandas as pd

from .build import COLUMNS, MIN_PEOPLE

DEFAULT_DSN = "postgresql+psycopg://crosswalk:crosswalk@localhost:5432/crosswalk"

CROSSWALK_SQL = """
WITH pieces AS (
    SELECT s.id AS source_id, t.id AS target_id,
           ST_Intersection(s.geometry, t.geometry) AS geom,
           ST_Area(s.geometry) AS source_area,
           ST_Area(t.geometry) AS target_area
    FROM cw_source s
    JOIN cw_target t ON ST_Intersects(s.geometry, t.geometry)
),
measured AS (
    SELECT source_id, target_id, geom, ST_Area(geom) AS area_m2, source_area, target_area
    FROM pieces
    WHERE ST_Area(geom) > 0
),
kept AS (
    -- Same sliver rule as GeoPandas: small for both units means boundary noise.
    SELECT * FROM measured
    WHERE NOT (area_m2 / source_area < %(sliver)s AND area_m2 / target_area < %(sliver)s)
),
allocated AS (
    SELECT k.source_id, k.target_id, k.area_m2,
           COALESCE(SUM(COALESCE(p.population, 0)
                        * ST_Area(ST_Intersection(k.geom, p.geometry))
                        / ST_Area(p.geometry)), 0) AS population
    FROM kept k
    LEFT JOIN cw_population p ON ST_Intersects(k.geom, p.geometry)
    GROUP BY k.source_id, k.target_id, k.area_m2
),
peopled AS (
    -- Same floor as GeoPandas: edge crumbs of a fraction of a person are zero.
    SELECT source_id, target_id, area_m2,
           CASE WHEN population < %(min_people)s THEN 0 ELSE population END AS population
    FROM allocated
),
weighted AS (
    SELECT source_id, target_id, area_m2, population,
           area_m2 / SUM(area_m2) OVER (PARTITION BY source_id) AS area_weight,
           area_m2 / SUM(area_m2) OVER (PARTITION BY target_id) AS target_area_share,
           population / NULLIF(SUM(population) OVER (PARTITION BY source_id), 0) AS pw,
           population / NULLIF(SUM(population) OVER (PARTITION BY target_id), 0) AS tps
    FROM peopled
)
SELECT source_id, target_id, area_m2, population, area_weight, target_area_share,
       COALESCE(pw, area_weight) AS population_weight,
       COALESCE(tps, target_area_share) AS target_population_share,
       CASE WHEN pw IS NULL THEN 'area (no population)' ELSE 'population' END AS weight_basis
FROM weighted
ORDER BY source_id, target_id
"""


def engine(dsn: str | None = None):
    from sqlalchemy import create_engine

    return create_engine(dsn or os.environ.get("CROSSWALK_DSN", DEFAULT_DSN))


def load_layers(
    eng,
    source: gpd.GeoDataFrame,
    target: gpd.GeoDataFrame,
    population: gpd.GeoDataFrame,
) -> None:
    from sqlalchemy import text

    with eng.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
    for name, layer, cols in (
        ("cw_source", source, ["id", "geometry"]),
        ("cw_target", target, ["id", "geometry"]),
        ("cw_population", population, ["id", "population", "geometry"]),
    ):
        layer[cols].to_postgis(name, eng, if_exists="replace", index=False)
        with eng.begin() as conn:
            conn.execute(text(f"CREATE INDEX ON {name} USING GIST (geometry)"))
            conn.execute(text(f"ANALYZE {name}"))


def build_sql(eng, sliver_share: float = 0.001) -> pd.DataFrame:
    with eng.connect() as conn:
        raw = conn.exec_driver_sql(CROSSWALK_SQL, {"sliver": sliver_share, "min_people": MIN_PEOPLE})
        df = pd.DataFrame(raw.fetchall(), columns=list(raw.keys()))
    for c in (
        "area_m2",
        "population",
        "area_weight",
        "target_area_share",
        "population_weight",
        "target_population_share",
    ):
        df[c] = df[c].astype(float)
    return df


WEIGHTS = ("area_weight", "population_weight", "target_area_share", "target_population_share")


def compare_tables(python: pd.DataFrame, sql: pd.DataFrame) -> dict:
    """Largest gap between the two engines for each weight, over shared rows."""
    key = ["source_id", "target_id"]
    a = python[[c for c in COLUMNS if c in python.columns]].copy()
    m = a.merge(sql, on=key, how="outer", suffixes=("_py", "_sql"), indicator=True)
    out: dict = {
        "rows_geopandas": int(len(python)),
        "rows_postgis": int(len(sql)),
        "only_in_geopandas": int((m["_merge"] == "left_only").sum()),
        "only_in_postgis": int((m["_merge"] == "right_only").sum()),
    }
    both = m[m["_merge"] == "both"]
    for col in WEIGHTS:
        out[f"max_diff_{col}"] = float(np.abs(both[f"{col}_py"] - both[f"{col}_sql"]).max())
    rel = np.abs(both["area_m2_py"] - both["area_m2_sql"]) / both["area_m2_py"]
    out["max_relative_diff_area"] = float(rel.max())
    people = np.abs(both["population_py"] - both["population_sql"])
    out["max_relative_diff_population"] = float(
        (people / both["population_py"].where(both["population_py"] > 0)).max()
    )
    out["basis_disagreements"] = int((both["weight_basis_py"] != both["weight_basis_sql"]).sum())
    return out


def agrees(result: dict, tolerance: float = 1e-6) -> bool:
    if result["only_in_geopandas"] or result["only_in_postgis"] or result["basis_disagreements"]:
        return False
    gaps = [result[f"max_diff_{w}"] for w in WEIGHTS]
    gaps += [result["max_relative_diff_area"], result["max_relative_diff_population"]]
    return all(np.nan_to_num(g) <= tolerance for g in gaps)
