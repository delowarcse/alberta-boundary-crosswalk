import os

import numpy as np
import pandas as pd
import pytest

from crosswalk import postgis
from crosswalk.build import build_crosswalk
from crosswalk.maps import crosswalk_map, error_chart, static_map


def test_interactive_map_escapes_names(layers):
    s, t, pop = layers
    t = t.assign(name=["<script>alert(1)</script>", "Y"])
    table = build_crosswalk(s, t, pop).table
    html = crosswalk_map(s, t, table, source_label="Units", target_label="Areas").get_root().render()
    assert "<script>alert(1)</script>" not in html
    # Escaped once by us, then JSON-encoded by folium.
    assert "\\u0026lt;script\\u0026gt;" in html
    assert "Share of each units unit" in html


def test_map_falls_back_to_area_weights(layers):
    s, t, _ = layers
    table = build_crosswalk(s, t).table
    assert crosswalk_map(s, t, table) is not None


def test_static_outputs(tmp_path, layers):
    s, t, pop = layers
    table = build_crosswalk(s, t, pop).table
    png = static_map(s, t, table, tmp_path / "m.png", title="Test")
    assert png.stat().st_size > 1000
    rows = pd.DataFrame(
        {"pair": ["a to b", "a to b"], "method": ["area", "population"], "error": [40.0, 2.0]}
    )
    chart = error_chart(rows, tmp_path / "c.png", title="Errors")
    assert chart.stat().st_size > 1000


def test_compare_tables_and_agreement(layers):
    s, t, pop = layers
    py = build_crosswalk(s, t, pop).table
    sql = py.drop(columns=["source_name", "target_name"]).copy()
    result = postgis.compare_tables(py, sql)
    assert result["only_in_geopandas"] == 0
    assert result["max_diff_area_weight"] == 0
    assert postgis.agrees(result)
    sql.loc[0, "area_weight"] += 1e-3
    assert not postgis.agrees(postgis.compare_tables(py, sql))
    assert not postgis.agrees(postgis.compare_tables(py, sql.iloc[1:]))


@pytest.mark.postgis
@pytest.mark.skipif(not os.environ.get("CROSSWALK_DSN"), reason="needs CROSSWALK_DSN")
def test_postgis_matches_geopandas(layers):
    s, t, pop = layers
    eng = postgis.engine()
    postgis.load_layers(eng, s, t, pop)
    sql = postgis.build_sql(eng)
    result = postgis.compare_tables(build_crosswalk(s, t, pop).table, sql)
    assert postgis.agrees(result), result
    assert np.isclose(sql["population"].sum(), 120)
