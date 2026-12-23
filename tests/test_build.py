import geopandas as gpd
import numpy as np
import pandas as pd
import pytest

from crosswalk.build import build_crosswalk
from crosswalk.harmonize import harmonize, load_population
from tests.conftest import CRS, layer, rect


def row(table, s, t):
    r = table[(table.source_id == s) & (table.target_id == t)]
    assert len(r) == 1, f"expected one row for {s} to {t}"
    return r.iloc[0]


def test_hand_worked_weights(layers):
    s, t, pop = layers
    cw = build_crosswalk(s, t, pop)
    tab = cw.table
    assert len(tab) == 3
    assert row(tab, "A", "X").area_weight == pytest.approx(1.0)
    assert row(tab, "B", "X").area_weight == pytest.approx(0.5)
    assert row(tab, "B", "Y").area_weight == pytest.approx(0.5)
    assert row(tab, "B", "X").population_weight == pytest.approx(0.75)
    assert row(tab, "B", "Y").population_weight == pytest.approx(0.25)
    assert row(tab, "B", "X").population == pytest.approx(60)
    # X is 150 m2: 100 from A and 50 from B; 100 people: 40 from A, 60 from B.
    assert row(tab, "A", "X").target_area_share == pytest.approx(100 / 150)
    assert row(tab, "A", "X").target_population_share == pytest.approx(0.4)
    assert row(tab, "B", "Y").target_area_share == pytest.approx(1.0)
    assert set(tab.weight_basis) == {"population"}


def test_weights_sum_to_one_for_every_unit(layers):
    s, t, pop = layers
    tab = build_crosswalk(s, t, pop).table
    for col, by in (
        ("area_weight", "source_id"),
        ("population_weight", "source_id"),
        ("target_area_share", "target_id"),
        ("target_population_share", "target_id"),
    ):
        np.testing.assert_allclose(tab.groupby(by)[col].sum(), 1.0, atol=1e-12)


def test_population_is_conserved(layers):
    s, t, pop = layers
    tab = build_crosswalk(s, t, pop).table
    assert tab.population.sum() == pytest.approx(pop.population.sum())


def test_without_population_only_area_weights(layers):
    s, t, _ = layers
    cw = build_crosswalk(s, t, None)
    assert cw.table.population_weight.isna().all()
    assert set(cw.table.weight_basis) == {"area"}
    assert not cw.has_population


def test_sliver_from_misaligned_boundary_is_dropped():
    s, _ = harmonize(
        layer([{"id": "A", "geometry": rect(0, 10)}, {"id": "B", "geometry": rect(10, 20)}]), "id"
    )
    # The target edge should be at 10 but was digitized 1 cm off.
    t, _ = harmonize(
        layer([{"id": "X", "geometry": rect(0, 10.01)}, {"id": "Y", "geometry": rect(10.01, 20)}]), "id"
    )
    cw = build_crosswalk(s, t, sliver_share=0.01)
    assert len(cw.slivers) == 1
    assert row(cw.table, "B", "Y").area_weight == pytest.approx(1.0)
    assert len(cw.table) == 2


def test_small_unit_inside_large_target_is_not_a_sliver():
    # A tiny reserve inside a huge county: tiny share of the county, but all
    # of the reserve, so it must be kept.
    s, _ = harmonize(layer([{"id": "R", "geometry": rect(1, 1.1, 1, 1.1)}]), "id")
    t, _ = harmonize(layer([{"id": "C", "geometry": rect(0, 1000, 0, 1000)}]), "id")
    cw = build_crosswalk(s, t, sliver_share=0.01)
    assert cw.slivers.empty
    assert row(cw.table, "R", "C").area_weight == pytest.approx(1.0)


def test_unit_with_nobody_falls_back_to_area(layers):
    s, t, pop = layers
    empty = pop.copy()
    empty.loc[empty.id.isin(["c3", "c4"]), "population"] = 0
    tab = build_crosswalk(s, t, empty).table
    b = tab[tab.source_id == "B"]
    assert (b.weight_basis == "area (no population)").all()
    np.testing.assert_allclose(b.population_weight, b.area_weight)


def test_crumbs_of_people_count_as_nobody():
    # Clipping along a shared edge leaves floating-point crumbs of people in
    # a unit nobody lives in. Without a floor its population weights would be
    # the ratio of two crumbs; with it, the unit falls back to area weights.
    s, _ = harmonize(layer([{"id": "R", "geometry": rect(0, 10)}]), "id")
    t, _ = harmonize(layer([{"id": "X", "geometry": rect(0, 4)}, {"id": "Y", "geometry": rect(4, 10)}]), "id")
    sa, _ = harmonize(layer([{"id": "s", "geometry": rect(0, 10)}]), "id")
    tab = build_crosswalk(s, t, load_population(sa, pd.Series({"s": 1e-9}))).table
    assert (tab.population == 0).all()
    assert (tab.weight_basis == "area (no population)").all()
    np.testing.assert_allclose(tab.population_weight, tab.area_weight)


def test_partly_covered_source_is_rescaled_and_reported():
    s, _ = harmonize(layer([{"id": "A", "geometry": rect(0, 10)}]), "id")
    t, _ = harmonize(layer([{"id": "X", "geometry": rect(0, 6)}]), "id")
    cw = build_crosswalk(s, t)
    assert row(cw.table, "A", "X").area_weight == pytest.approx(1.0)
    assert cw.source_units.set_index("id").loc["A", "coverage"] == pytest.approx(0.6)


def test_unit_overlapping_nothing_has_no_rows():
    s, _ = harmonize(
        layer([{"id": "A", "geometry": rect(0, 10)}, {"id": "Far", "geometry": rect(100, 110)}]), "id"
    )
    t, _ = harmonize(layer([{"id": "X", "geometry": rect(0, 10)}]), "id")
    cw = build_crosswalk(s, t)
    assert "Far" not in set(cw.table.source_id)
    assert cw.source_units.set_index("id").loc["Far", "pieces"] == 0


def test_touching_units_make_no_piece():
    s, _ = harmonize(layer([{"id": "A", "geometry": rect(0, 10)}]), "id")
    t, _ = harmonize(layer([{"id": "X", "geometry": rect(10, 20)}]), "id")
    assert build_crosswalk(s, t).table.empty


def test_population_split_by_area_within_a_small_area():
    s, _ = harmonize(layer([{"id": "A", "geometry": rect(0, 4)}, {"id": "B", "geometry": rect(4, 10)}]), "id")
    t, _ = harmonize(layer([{"id": "X", "geometry": rect(0, 10)}]), "id")
    sa, _ = harmonize(layer([{"id": "s", "geometry": rect(0, 10)}]), "id")
    pop = load_population(sa, pd.Series({"s": 100.0}))
    cw = build_crosswalk(s, t, pop)
    # The single small area is cut 40/60, so its 100 people are too.
    assert row(cw.table, "A", "X").population == pytest.approx(40)
    assert cw.table.target_population_share.sum() == pytest.approx(1.0)


def test_crs_must_match_and_be_projected(layers):
    s, t, pop = layers
    with pytest.raises(ValueError, match="CRS differ"):
        build_crosswalk(s, t.to_crs(4326), pop)
    with pytest.raises(ValueError, match="different CRS"):
        build_crosswalk(s, t, pop.to_crs(3347))
    geo = s.to_crs(4326)
    with pytest.raises(ValueError, match="projected"):
        build_crosswalk(geo, t.to_crs(4326))


def test_layer_order_does_not_change_pieces(layers):
    s, t, pop = layers
    a = build_crosswalk(s, t, pop).table
    b = build_crosswalk(t, s, pop).table
    merged = a.merge(b, left_on=["source_id", "target_id"], right_on=["target_id", "source_id"])
    assert len(merged) == len(a)
    np.testing.assert_allclose(merged.area_m2_x, merged.area_m2_y)
    np.testing.assert_allclose(merged.population_x, merged.population_y)


def test_multipart_units_are_handled():
    from shapely.geometry import MultiPolygon

    mp = MultiPolygon([rect(0, 5), rect(15, 20)])
    s = gpd.GeoDataFrame({"id": ["M"]}, geometry=[mp], crs=CRS)
    s, _ = harmonize(s, "id")
    t, _ = harmonize(
        layer([{"id": "X", "geometry": rect(0, 10)}, {"id": "Y", "geometry": rect(10, 20)}]), "id"
    )
    tab = build_crosswalk(s, t).table
    assert row(tab, "M", "X").area_weight == pytest.approx(0.5)
    assert row(tab, "M", "Y").area_weight == pytest.approx(0.5)
