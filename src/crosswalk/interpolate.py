"""Move values from source units to target units through a crosswalk.

Counts (people, cases, dollars) are split across targets by the source-side
weights and added up. Rates and averages cannot be split; a target's rate is
the average of its sources' rates, weighted by how much of the target each
source makes up.
"""

from __future__ import annotations

from typing import Literal

import numpy as np
import pandas as pd

Kind = Literal["count", "rate"]
Method = Literal["area", "population"]

_WEIGHT = {
    ("count", "area"): "area_weight",
    ("count", "population"): "population_weight",
    ("rate", "area"): "target_area_share",
    ("rate", "population"): "target_population_share",
}


def interpolate(
    crosswalk: pd.DataFrame,
    values: pd.DataFrame,
    columns: list[str],
    *,
    id_column: str = "id",
    kind: Kind = "count",
    method: Method = "area",
) -> pd.DataFrame:
    """Return one row per target unit with the interpolated columns.

    For each column, `<column>_missing_sources` counts the sources that
    overlap the target but had no value, so a low total can be told apart
    from an incomplete one.
    """
    weight = _WEIGHT[(kind, method)]
    if weight not in crosswalk.columns or crosswalk[weight].isna().all():
        raise ValueError(f"crosswalk has no '{weight}' column; build it with a population layer")
    missing_cols = [c for c in columns if c not in values.columns]
    if missing_cols:
        raise KeyError(f"columns not in values: {missing_cols}")
    vals = values.assign(**{id_column: values[id_column].astype(str)}).set_index(id_column)
    if vals.index.duplicated().any():
        raise ValueError(f"values have duplicate IDs in '{id_column}'")

    cw = crosswalk[["source_id", "target_id", "target_name", weight]].copy()
    cw["source_id"] = cw["source_id"].astype(str)
    out = cw.groupby("target_id", sort=True)["target_name"].first().to_frame()
    for col in columns:
        v = cw["source_id"].map(pd.to_numeric(vals[col], errors="coerce"))
        has = v.notna()
        w = cw[weight].where(has, 0.0)
        if kind == "count":
            total = (v.fillna(0) * w).groupby(cw["target_id"]).sum()
        else:
            # Sources with no rate are left out and the rest rescaled, so a
            # target's rate is the average of the sources that have one.
            num = (v.fillna(0) * w).groupby(cw["target_id"]).sum()
            den = w.groupby(cw["target_id"]).sum()
            total = num / den.where(den > 0)
        out[col] = total
        out[f"{col}_missing_sources"] = (~has).groupby(cw["target_id"]).sum().astype(int)
    out.index.name = "target_id"
    return out.reset_index()


def compare(predicted: pd.Series, truth: pd.Series) -> dict:
    """Error of interpolated values against published ones, on shared IDs."""
    df = pd.DataFrame({"pred": predicted, "truth": truth}).dropna()
    if df.empty:
        return {"units": 0}
    err = df["pred"] - df["truth"]
    rel = err.abs() / df["truth"].where(df["truth"] > 0)
    return {
        "units": int(len(df)),
        "truth_total": float(df["truth"].sum()),
        "mean_absolute_error": float(err.abs().mean()),
        # Error as a share of everything counted, so a few large units do not
        # vanish behind many tiny ones, as they would in a mean of percentages.
        "weighted_absolute_percent_error": float(100 * err.abs().sum() / df["truth"].sum()),
        "median_absolute_percent_error": float(100 * rel.median()),
        "units_within_5_percent": float(100 * (rel <= 0.05).mean()),
        "units_within_10_percent": float(100 * (rel <= 0.10).mean()),
        "largest_absolute_error": float(err.abs().max()),
    }


def method_difference(crosswalk: pd.DataFrame) -> dict:
    """How far apart area and population weights are for the same crosswalk."""
    cw = crosswalk.dropna(subset=["population_weight"])
    if cw.empty:
        return {}
    diff = (cw["area_weight"] - cw["population_weight"]).abs()
    # Each source unit's weights sum to 1 under both methods, so half the sum
    # of absolute differences is the share of the unit that moves to a
    # different target when the method changes.
    moved = diff.groupby(cw["source_id"]).sum() / 2
    top_area = cw.loc[cw.groupby("source_id")["area_weight"].idxmax(), ["source_id", "target_id"]]
    top_pop = cw.loc[cw.groupby("source_id")["population_weight"].idxmax(), ["source_id", "target_id"]]
    changed = top_area.set_index("source_id")["target_id"] != top_pop.set_index("source_id")["target_id"]
    split = cw.groupby("source_id").size() > 1
    return {
        "source_units": int(moved.size),
        "split_source_units": int(split.sum()),
        "mean_share_moved_split_units": float(moved[split].mean()) if split.any() else 0.0,
        "max_share_moved": float(moved.max()),
        "units_where_main_target_changes": int(changed.sum()),
        "pieces_weight_diff_over_0_1": int((diff > 0.1).sum()),
        "median_weight_diff": float(np.median(diff)),
    }
