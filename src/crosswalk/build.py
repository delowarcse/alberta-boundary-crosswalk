"""Intersect two geographies and turn the pieces into crosswalk weights.

A crosswalk row is one piece: the part of a source unit that falls inside a
target unit. Its weights say what share of the source unit goes to that
target, measured by land area or by the people living there.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely

# Below this many people a piece counts as empty. Clipping a small area along
# a shared edge leaves floating-point crumbs of about 1e-10 people; without
# this floor a unit with nobody in it (a reserve with no published count)
# would split by the ratio of those crumbs instead of falling back to area.
MIN_PEOPLE = 1e-6

COLUMNS = [
    "source_id",
    "source_name",
    "target_id",
    "target_name",
    "area_m2",
    "population",
    "area_weight",
    "population_weight",
    "target_area_share",
    "target_population_share",
    "weight_basis",
]


@dataclass
class Crosswalk:
    source: str
    target: str
    table: pd.DataFrame
    slivers: pd.DataFrame
    source_units: pd.DataFrame
    target_units: pd.DataFrame
    has_population: bool
    layer_reports: dict = field(default_factory=dict)
    options: dict = field(default_factory=dict)


def intersect(
    source: gpd.GeoDataFrame, target: gpd.GeoDataFrame
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Index pairs and intersection geometry of every overlapping unit pair.

    The spatial index finds candidate pairs by bounding box, so only pairs
    that can touch are intersected; pairs that only share an edge give zero
    area and are dropped.
    """
    s_idx, t_idx = target.sindex.query(source.geometry.values, predicate="intersects")
    pieces = shapely.intersection(source.geometry.values[s_idx], target.geometry.values[t_idx])
    keep = shapely.area(pieces) > 0
    return s_idx[keep], t_idx[keep], pieces[keep]


def allocate_population(pieces: np.ndarray, small_areas: gpd.GeoDataFrame) -> np.ndarray:
    """People in each piece, assuming people are spread evenly within a small area.

    A small area cut by a piece boundary gives the piece the share of its
    people equal to the share of its area. That even-spread assumption is the
    whole of the method's error when small areas do not nest in the pieces.
    """
    p_idx, a_idx = small_areas.sindex.query(pieces, predicate="intersects")
    if len(p_idx) == 0:
        return np.zeros(len(pieces))
    geoms = small_areas.geometry.values
    area = small_areas["area_m2"].to_numpy()[a_idx]
    # Intersecting a large rural piece is the slow step, so the two cheap
    # answers are settled first: a small area wholly inside the piece keeps
    # all of its area, and one that only shares an edge keeps none.
    shapely.prepare(pieces)
    inside = shapely.covers(pieces[p_idx], geoms[a_idx])
    edge_only = shapely.touches(pieces[p_idx], geoms[a_idx])
    overlap = np.where(inside, area, 0.0)
    cut = ~inside & ~edge_only
    overlap[cut] = shapely.area(shapely.intersection(pieces[p_idx[cut]], geoms[a_idx[cut]]))
    people = np.nan_to_num(small_areas["population"].to_numpy(dtype=float))[a_idx]
    alloc = np.bincount(p_idx, weights=people * overlap / area, minlength=len(pieces))
    alloc[alloc < MIN_PEOPLE] = 0.0
    return alloc


def _shares(values: pd.Series, groups: pd.Series) -> pd.Series:
    totals = values.groupby(groups).transform("sum")
    return values / totals.where(totals > 0)


def build_crosswalk(
    source: gpd.GeoDataFrame,
    target: gpd.GeoDataFrame,
    population: gpd.GeoDataFrame | None = None,
    *,
    source_key: str = "source",
    target_key: str = "target",
    sliver_share: float = 0.001,
) -> Crosswalk:
    if source.crs != target.crs:
        raise ValueError(f"CRS differ: {source.crs} and {target.crs}; harmonize both first")
    if population is not None and population.crs != source.crs:
        raise ValueError("population layer is in a different CRS from the geographies")
    if source.crs is not None and not source.crs.is_projected:
        raise ValueError("areas need a projected CRS, such as EPSG:3400 for Alberta")

    s_idx, t_idx, pieces = intersect(source, target)
    df = pd.DataFrame(
        {
            "source_id": source["id"].to_numpy()[s_idx],
            "source_name": source["name"].to_numpy()[s_idx],
            "target_id": target["id"].to_numpy()[t_idx],
            "target_name": target["name"].to_numpy()[t_idx],
            "area_m2": shapely.area(pieces),
        }
    )
    has_pop = population is not None
    df["population"] = allocate_population(pieces, population) if has_pop else np.nan

    src_area = source.set_index("id")["area_m2"]
    tgt_area = target.set_index("id")["area_m2"]
    share_s = df["area_m2"] / df["source_id"].map(src_area)
    share_t = df["area_m2"] / df["target_id"].map(tgt_area)
    # A piece that is a sliver of both units is boundary noise. A piece that
    # is small for one unit but most of the other is real (a reserve inside a
    # county), so both shares must be small.
    sliver = (share_s < sliver_share) & (share_t < sliver_share)
    slivers = df[sliver].assign(source_share=share_s[sliver], target_share=share_t[sliver])
    df = df[~sliver].reset_index(drop=True)

    df["area_weight"] = _shares(df["area_m2"], df["source_id"])
    df["target_area_share"] = _shares(df["area_m2"], df["target_id"])
    if has_pop:
        df["population_weight"] = _shares(df["population"], df["source_id"])
        df["target_population_share"] = _shares(df["population"], df["target_id"])
        no_people = df["population_weight"].isna()
        # A unit with nobody in it (a park, a lake, an empty reserve) has no
        # population split to copy, so its area split stands in and is flagged.
        df.loc[no_people, "population_weight"] = df.loc[no_people, "area_weight"]
        df["weight_basis"] = np.where(no_people, "area (no population)", "population")
        empty_t = df["target_population_share"].isna()
        df.loc[empty_t, "target_population_share"] = df.loc[empty_t, "target_area_share"]
    else:
        df["population_weight"] = np.nan
        df["target_population_share"] = np.nan
        df["weight_basis"] = "area"
    df = df[COLUMNS].sort_values(["source_id", "target_id"]).reset_index(drop=True)

    def units(layer: gpd.GeoDataFrame, id_col: str, all_pieces: pd.DataFrame) -> pd.DataFrame:
        u = pd.DataFrame({"id": layer["id"], "name": layer["name"], "area_m2": layer["area_m2"]})
        covered = all_pieces.groupby(id_col)["area_m2"].sum()
        u["coverage"] = (u["id"].map(covered).fillna(0) / u["area_m2"]).clip(upper=1.0)
        u["pieces"] = u["id"].map(df.groupby(id_col).size()).fillna(0).astype(int)
        if has_pop:
            u["population"] = u["id"].map(df.groupby(id_col)["population"].sum()).fillna(0.0)
        return u

    every = pd.concat(
        [df[["source_id", "target_id", "area_m2"]], slivers[["source_id", "target_id", "area_m2"]]]
    )
    return Crosswalk(
        source=source_key,
        target=target_key,
        table=df,
        slivers=slivers.reset_index(drop=True),
        source_units=units(source, "source_id", every),
        target_units=units(target, "target_id", every),
        has_population=has_pop,
        options={"sliver_share": sliver_share},
    )
