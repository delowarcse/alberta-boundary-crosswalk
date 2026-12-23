"""Read any polygon layer and bring it to one clean, comparable form.

Every layer leaves here in the same projected CRS, with string IDs, valid
polygon geometry and one row per ID, plus a report of what had to be changed
so the fixes are visible rather than silent.
"""

from __future__ import annotations

import logging
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely

log = logging.getLogger(__name__)


def read_layer(path: Path, layer: str | None = None) -> gpd.GeoDataFrame:
    if not Path(path).exists():
        raise FileNotFoundError(f"{path} does not exist; run `crosswalk fetch` or fix the config")
    return gpd.read_file(path, layer=layer) if layer else gpd.read_file(path)


def _polygonal(geom):
    """Keep only the polygon parts of a repaired geometry.

    make_valid can turn a bow-tie ring into a polygon plus a stray line or
    point; those parts have no area and would only confuse an overlay.
    """
    if geom is None or geom.is_empty:
        return None
    if geom.geom_type in ("Polygon", "MultiPolygon"):
        return geom
    parts = [g for g in getattr(geom, "geoms", []) if g.geom_type in ("Polygon", "MultiPolygon")]
    if not parts:
        return None
    return shapely.union_all(parts)


def self_overlap_area(gdf: gpd.GeoDataFrame) -> float:
    """Total area where two features of the same layer overlap.

    Units of one geography should tile without overlap; any overlap would be
    counted twice when values are added up, so it is reported.
    """
    geoms = gdf.geometry.values
    left, right = gdf.sindex.query(geoms, predicate="intersects")
    keep = left < right
    if not keep.any():
        return 0.0
    inter = shapely.intersection(geoms[left[keep]], geoms[right[keep]])
    return float(shapely.area(inter).sum())


def harmonize(
    gdf: gpd.GeoDataFrame,
    id_field: str,
    name_field: str | None = None,
    crs: str = "EPSG:3400",
) -> tuple[gpd.GeoDataFrame, dict]:
    if id_field not in gdf.columns:
        raise KeyError(f"ID column '{id_field}' not found; columns are {list(gdf.columns)}")
    if name_field and name_field not in gdf.columns:
        raise KeyError(f"name column '{name_field}' not found; columns are {list(gdf.columns)}")
    if gdf.crs is None:
        raise ValueError("layer has no CRS; set one before building a crosswalk")
    report: dict = {"features_in": int(len(gdf)), "crs_in": gdf.crs.to_string()}

    out = gpd.GeoDataFrame(
        {
            "id": gdf[id_field].astype("string").str.strip(),
            "name": gdf[name_field].astype("string") if name_field else pd.NA,
        },
        geometry=gdf.geometry.values,
        crs=gdf.crs,
    )
    empty = out.geometry.isna() | out.geometry.is_empty
    report["empty_geometries_dropped"] = int(empty.sum())
    no_id = out["id"].isna() | (out["id"] == "")
    report["missing_ids_dropped"] = int((no_id & ~empty).sum())
    out = out[~empty & ~no_id]

    out = out.to_crs(crs)
    report["crs"] = crs

    invalid = ~out.is_valid
    report["invalid_geometries_fixed"] = int(invalid.sum())
    report["invalid_reasons"] = (
        pd.Series([shapely.is_valid_reason(g).split("[")[0] for g in out.geometry[invalid]])
        .value_counts()
        .to_dict()
    )
    if invalid.any():
        before = out.geometry[invalid].area.sum()
        fixed = [_polygonal(g) for g in shapely.make_valid(out.geometry[invalid].values)]
        out.loc[invalid, "geometry"] = gpd.GeoSeries(fixed, index=out.index[invalid], crs=crs)
        after = out.geometry[invalid].area.sum()
        # Area of a self-intersecting ring is not well defined, so this is a
        # rough size of the repair, not an exact error.
        report["area_change_from_fixes_m2"] = float(abs(after - before))
        lost = out.geometry.isna() | out.geometry.is_empty
        report["geometries_lost_in_fix"] = int(lost.sum())
        out = out[~lost]

    dup = out["id"].duplicated(keep=False)
    report["duplicate_id_rows_merged"] = int(dup.sum())
    if dup.any():
        names = out.groupby("id")["name"].first()
        out = out.dissolve(by="id", as_index=False)
        out["name"] = out["id"].map(names)

    out = out.reset_index(drop=True)
    out["area_m2"] = out.geometry.area
    report["features_out"] = int(len(out))
    report["multipart_features"] = int((out.geom_type == "MultiPolygon").sum())
    report["total_area_km2"] = round(float(out["area_m2"].sum()) / 1e6, 3)
    report["self_overlap_m2"] = round(self_overlap_area(out), 3)
    return out[["id", "name", "area_m2", "geometry"]], report


def load_population(
    layer: gpd.GeoDataFrame,
    values: pd.Series,
) -> gpd.GeoDataFrame:
    """Attach a population count to a harmonized small-area layer.

    Units with no published count keep NaN, which later counts as zero people
    for weighting but is reported, because a blank is not the same as nobody.
    """
    out = layer.copy()
    out["population"] = out["id"].map(values).astype(float)
    return out


def population_from_table(table: Path, id_column: str, column: str) -> pd.Series:
    df = pd.read_csv(table, dtype={id_column: str})
    if column not in df.columns:
        raise KeyError(f"column '{column}' not in {table}")
    return pd.Series(pd.to_numeric(df[column], errors="coerce").values, index=df[id_column].str.strip())


def describe_missing(pop: gpd.GeoDataFrame) -> dict:
    missing = pop["population"].isna()
    return {
        "units": int(len(pop)),
        "units_without_count": int(missing.sum()),
        "population_total": float(np.nansum(pop["population"].values)),
    }
