"""Streamlit app: pick two geographies, see the crosswalk on a map, download it.

Run with `crosswalk app` (bundled Calgary-area sample) or
`crosswalk app --config configs/alberta.yaml` after `crosswalk fetch`.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from crosswalk.cli import demo_config
from crosswalk.config import load_config
from crosswalk.interpolate import interpolate, method_difference
from crosswalk.maps import crosswalk_map
from crosswalk.pipeline import Workspace
from crosswalk.qa import run_checks, to_markdown

st.set_page_config(page_title="Alberta boundary crosswalk", layout="wide")


def _config_path() -> str | None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    args, _ = ap.parse_known_args(sys.argv[1:])
    return args.config


@st.cache_resource(show_spinner="Preparing boundary layers...")
def workspace(config_path: str | None) -> Workspace:
    cfg = load_config(config_path) if config_path else demo_config()
    return Workspace(cfg)


@st.cache_data(show_spinner="Intersecting boundaries...")
def build(config_path: str | None, source: str, target: str):
    ws = workspace(config_path)
    cw = ws.build(source, target)
    report = run_checks(cw, ws.cfg.options.min_coverage)
    return cw.table, report


config_path = _config_path()
ws = workspace(config_path)
geos = ws.cfg.geographies
labels = {k: g.label or k for k, g in geos.items()}

st.title("Alberta boundary crosswalk")
st.caption(
    "Public 2021 census boundaries and Alberta school authority boundaries. "
    + ("Bundled sample: Census Division 6 (Calgary and area)." if config_path is None else "")
)

with st.sidebar:
    keys = list(geos)
    source = st.selectbox(
        "From (source units)", keys, index=keys.index("csd") if "csd" in keys else 0, format_func=labels.get
    )
    target_keys = [k for k in keys if k != source]
    default_t = target_keys.index("fsa") if "fsa" in target_keys else 0
    target = st.selectbox("To (target units)", target_keys, index=default_t, format_func=labels.get)
    has_pop = ws.cfg.population is not None
    method = st.radio(
        "Weights",
        ["population", "area"] if has_pop else ["area"],
        help="Population weights split a unit by where its people live; area weights by land area.",
    )
    st.markdown(
        "Weights for each source unit add to 1. Sources: Statistics Canada (Statistics Canada "
        "Open Licence) and Government of Alberta (Open Government Licence - Alberta)."
    )

table, report = build(config_path, source, target)
s = report["summary"]
c1, c2, c3, c4 = st.columns(4)
c1.metric("Crosswalk rows", f"{s['rows']:,}")
c2.metric("Source units split", f"{s['source_units_split']} of {s['source_units']}")
c3.metric("Target units", s["target_units"])
c4.metric("Quality", s["status"])

tab_map, tab_table, tab_qa, tab_move = st.tabs(["Map", "Crosswalk", "Quality report", "Move my data"])

with tab_map:
    m = crosswalk_map(
        ws.layer(source),
        ws.layer(target),
        table,
        weight=f"{method}_weight",
        source_label=labels[source],
        target_label=labels[target],
    )
    html = m.get_root().render()
    if hasattr(st, "iframe"):
        st.iframe(html, height=620)
    else:  # Streamlit before st.iframe
        components.html(html, height=620)
    if has_pop:
        d = method_difference(table)
        if d.get("split_source_units"):
            st.markdown(
                f"Of the {d['split_source_units']} split source units, switching between area and "
                f"population weights moves on average **{d['mean_share_moved_split_units']:.0%}** of a "
                f"unit to a different target, and changes the main target of "
                f"**{d['units_where_main_target_changes']}** units."
            )

with tab_table:
    st.dataframe(table, width="stretch", hide_index=True)
    st.download_button(
        "Download crosswalk CSV",
        table.to_csv(index=False, float_format="%.10g").encode(),
        file_name=f"{source}_to_{target}.csv",
        mime="text/csv",
    )

with tab_qa:
    st.markdown(to_markdown(report, limit=20))

with tab_move:
    st.write(
        f"Upload a CSV with one row per {labels[source].lower()} unit: an ID column and the values to move."
    )
    up = st.file_uploader("Values CSV", type=["csv"])
    if up is not None:
        values = pd.read_csv(up, dtype=str)
        id_col = st.selectbox("ID column", list(values.columns))
        cols = st.multiselect("Columns to move", [c for c in values.columns if c != id_col])
        kind = st.radio(
            "These values are",
            ["count", "rate"],
            help="Counts are split and added; rates are averaged with target-side weights.",
        )
        if cols:
            out = interpolate(table, values, cols, id_column=id_col, kind=kind, method=method)
            st.dataframe(out, width="stretch", hide_index=True)
            st.download_button(
                "Download result",
                out.to_csv(index=False).encode(),
                file_name=f"{target}_values.csv",
                mime="text/csv",
            )
    sample = Path(ws.cfg.truth[source].table) if source in ws.cfg.truth else None
    if sample is not None and sample.exists():
        st.caption(f"Try it with the census counts in {sample.name}.")
