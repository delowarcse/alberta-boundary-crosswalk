"""Interactive and static maps of a crosswalk.

The interactive map shades each source unit by how much of it the largest
target receives, so the units that are actually split (and so depend on the
weighting method) stand out from the ones that nest cleanly.
"""

from __future__ import annotations

import html
from pathlib import Path

import folium
import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

BLUE = "#257de0"
ORANGE = "#f47230"
INK = "#1f1f1f"
MUTED = "#6b6b6b"
GRID = "#e7e7e7"
# Ordinal steps of one blue ramp (700 to 250): darker means more split.
RAMP = ["#0e3d7e", "#1757ac", "#257de0", "#519ced", "#84b9f3"]


def _web(layer: gpd.GeoDataFrame, tolerance_m: float) -> gpd.GeoDataFrame:
    # Simplify in metres before going to WGS84, or the tolerance would be in
    # degrees and differ between the south and north of the province.
    out = layer.copy()
    out["geometry"] = out.geometry.simplify(tolerance_m, preserve_topology=True)
    return out.to_crs(4326)


def _source_summary(table: pd.DataFrame, weight: str) -> pd.DataFrame:
    top = table.sort_values(weight, ascending=False).groupby("source_id").head(3)
    lines = top.groupby("source_id").apply(
        lambda d: "<br>".join(
            # Names come from whatever boundary file was loaded and end up
            # inside the map's HTML, so they are escaped.
            html.escape(f"{r.target_id} {'' if pd.isna(r.target_name) else r.target_name}: {r[weight]:.1%}")
            for _, r in d.iterrows()
        ),
        include_groups=False,
    )
    return pd.DataFrame(
        {
            "main_share": table.groupby("source_id")[weight].max(),
            "targets": table.groupby("source_id").size(),
            "top_targets": lines,
        }
    )


def _colour(share: float) -> str:
    if pd.isna(share):
        return "#c2c2c2"
    for limit, colour in zip((0.5, 0.7, 0.9, 0.99), RAMP[:-1], strict=True):
        if share < limit:
            return colour
    return RAMP[-1]


def crosswalk_map(
    source: gpd.GeoDataFrame,
    target: gpd.GeoDataFrame,
    table: pd.DataFrame,
    *,
    weight: str = "population_weight",
    tolerance_m: float = 50.0,
    source_label: str = "Source",
    target_label: str = "Target",
) -> folium.Map:
    if weight not in table.columns or table[weight].isna().all():
        weight = "area_weight"
    summary = _source_summary(table, weight)
    src = _web(source, tolerance_m).merge(summary, left_on="id", right_index=True, how="left")
    src["label"] = src["name"].fillna(src["id"]).astype(str).map(html.escape)
    src["main_share_text"] = src["main_share"].map(lambda v: "none" if pd.isna(v) else f"{v:.1%}")
    src["top_targets"] = src["top_targets"].fillna("no target")
    src["targets"] = src["targets"].fillna(0).astype(int)
    tgt = _web(target, tolerance_m)
    tgt["label"] = tgt["name"].fillna(tgt["id"]).astype(str).map(html.escape)

    bounds = src.total_bounds
    m = folium.Map(tiles="OpenStreetMap", control_scale=True)
    m.fit_bounds([[bounds[1], bounds[0]], [bounds[3], bounds[2]]])
    folium.GeoJson(
        src[["id", "label", "targets", "main_share", "main_share_text", "top_targets", "geometry"]],
        name=f"{source_label} (shaded by share kept by the main target)",
        style_function=lambda f: {
            "fillColor": _colour(f["properties"]["main_share"]),
            "color": "#ffffff",
            "weight": 0.6,
            "fillOpacity": 0.65,
        },
        highlight_function=lambda f: {"weight": 2.5, "color": INK},
        tooltip=folium.GeoJsonTooltip(
            fields=["label", "id", "targets", "main_share_text", "top_targets"],
            aliases=[source_label, "ID", "Targets", "Main target share", "Largest pieces"],
            sticky=True,
        ),
    ).add_to(m)
    folium.GeoJson(
        tgt[["id", "label", "geometry"]],
        name=f"{target_label} (outlines)",
        style_function=lambda f: {"fillOpacity": 0, "color": ORANGE, "weight": 1.6},
        tooltip=folium.GeoJsonTooltip(fields=["label", "id"], aliases=[target_label, "ID"]),
    ).add_to(m)
    legend = (
        "<div style='position:fixed;bottom:24px;left:24px;z-index:9999;background:#fff;"
        "padding:8px 10px;border:1px solid #c2c2c2;font:12px sans-serif;color:#1f1f1f'>"
        f"<b>Share of each {html.escape(source_label.lower())} unit in its main target</b><br>"
        + "".join(
            f"<span style='display:inline-block;width:12px;height:12px;background:{c};"
            f"margin-right:4px'></span>{t}<br>"
            for c, t in zip(
                RAMP, ["under 50%", "50 to 70%", "70 to 90%", "90 to 99%", "99% or more"], strict=True
            )
        )
        + f"<span style='display:inline-block;width:12px;height:2px;background:{ORANGE};"
        f"margin:0 4px 3px 0'></span>{html.escape(target_label)} boundary</div>"
    )
    m.get_root().html.add_child(folium.Element(legend))
    folium.LayerControl(collapsed=True).add_to(m)
    return m


def static_map(
    source: gpd.GeoDataFrame,
    target: gpd.GeoDataFrame,
    table: pd.DataFrame,
    out: Path,
    *,
    weight: str = "population_weight",
    title: str = "",
) -> Path:
    if weight not in table.columns or table[weight].isna().all():
        weight = "area_weight"
    main = table.groupby("source_id")[weight].max()
    src = source.merge(main.rename("main_share"), left_on="id", right_index=True, how="left")
    fig, ax = plt.subplots(figsize=(7, 8), dpi=150)
    src.assign(colour=src["main_share"].map(_colour)).plot(
        ax=ax, color=src["main_share"].map(_colour), edgecolor="#ffffff", linewidth=0.3
    )
    target.boundary.plot(ax=ax, color=ORANGE, linewidth=0.9)
    ax.set_axis_off()
    if title:
        ax.set_title(title, loc="left", color=INK, fontsize=11)
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in RAMP] + [
        plt.Line2D([0], [0], color=ORANGE, linewidth=1.5)
    ]
    labels = ["under 50%", "50 to 70%", "70 to 90%", "90 to 99%", "99% or more", "target boundary"]
    ax.legend(
        handles,
        labels,
        loc="lower left",
        frameon=False,
        fontsize=8,
        title="Share in main target",
        title_fontsize=8,
    )
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    return out


def error_chart(rows: pd.DataFrame, out: Path, title: str = "") -> Path:
    """Horizontal bars of weighted error by pair, area against population weights.

    `rows` needs columns pair, method and error (percent).
    """
    pairs = list(dict.fromkeys(rows["pair"]))
    fig, ax = plt.subplots(figsize=(7, 0.55 * len(pairs) + 1.2), dpi=150)
    height = 0.36
    for i, (method, colour) in enumerate((("area", BLUE), ("population", ORANGE))):
        sub = rows[rows["method"] == method].set_index("pair").reindex(pairs)
        y = [p + (i - 0.5) * (height + 0.04) for p in range(len(pairs))]
        ax.barh(y, sub["error"], height=height, color=colour, label=f"{method} weights")
        for yy, v in zip(y, sub["error"], strict=True):
            ax.text(v + 1, yy, f"{v:.1f}%", va="center", fontsize=8, color=INK)
    ax.set_yticks(range(len(pairs)), pairs, fontsize=9, color=INK)
    ax.invert_yaxis()
    ax.set_xlabel("Weighted absolute error against published counts (%)", color=MUTED, fontsize=9)
    ax.grid(axis="x", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#c2c2c2")
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    if title:
        ax.set_title(title, loc="left", color=INK, fontsize=10)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    return out
