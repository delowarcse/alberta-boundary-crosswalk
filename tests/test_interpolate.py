import numpy as np
import pandas as pd
import pytest

from crosswalk.build import build_crosswalk
from crosswalk.interpolate import compare, interpolate, method_difference


@pytest.fixture
def table(layers):
    s, t, pop = layers
    return build_crosswalk(s, t, pop).table


def values(**cols):
    return pd.DataFrame({"id": ["A", "B"], **cols})


def by_target(df, col):
    return df.set_index("target_id")[col].to_dict()


def test_counts_by_area_and_by_population(table):
    v = values(people=[40, 80])
    area = interpolate(table, v, ["people"], kind="count", method="area")
    pop = interpolate(table, v, ["people"], kind="count", method="population")
    assert by_target(area, "people") == pytest.approx({"X": 80, "Y": 40})
    assert by_target(pop, "people") == pytest.approx({"X": 100, "Y": 20})
    # Counts are only moved, never created or lost.
    assert area["people"].sum() == pytest.approx(120)
    assert pop["people"].sum() == pytest.approx(120)


def test_rates_are_weighted_averages(table):
    v = values(rate=[0.10, 0.30])
    out = interpolate(table, v, ["rate"], kind="rate", method="population")
    # X holds 40 people from A and 60 from B; Y only people from B.
    assert by_target(out, "rate") == pytest.approx({"X": 0.4 * 0.10 + 0.6 * 0.30, "Y": 0.30})
    area = interpolate(table, v, ["rate"], kind="rate", method="area")
    assert by_target(area, "rate")["X"] == pytest.approx((100 * 0.10 + 50 * 0.30) / 150)


def test_missing_source_values_are_counted(table):
    v = values(people=[40, None])
    out = interpolate(table, v, ["people"], kind="count", method="area")
    assert by_target(out, "people_missing_sources") == {"X": 1, "Y": 1}
    assert by_target(out, "people")["X"] == pytest.approx(40)
    rate = interpolate(table, values(r=[0.2, None]), ["r"], kind="rate", method="area")
    assert by_target(rate, "r")["X"] == pytest.approx(0.2)
    assert np.isnan(by_target(rate, "r")["Y"])


def test_ids_are_matched_as_text(table):
    v = pd.DataFrame({"code": ["A", "B"], "n": ["1", "2"]})
    out = interpolate(table, v, ["n"], id_column="code")
    assert out["n"].sum() == pytest.approx(3)


def test_input_errors(table, layers):
    with pytest.raises(KeyError, match="not in values"):
        interpolate(table, values(people=[1, 2]), ["other"])
    dup = pd.DataFrame({"id": ["A", "A"], "n": [1, 2]})
    with pytest.raises(ValueError, match="duplicate"):
        interpolate(table, dup, ["n"])
    s, t, _ = layers
    area_only = build_crosswalk(s, t).table
    with pytest.raises(ValueError, match="population layer"):
        interpolate(area_only, values(n=[1, 2]), ["n"], method="population")


def test_compare_scores_errors():
    pred = pd.Series({"X": 110.0, "Y": 20.0, "Z": 5.0})
    truth = pd.Series({"X": 100.0, "Y": 20.0})
    r = compare(pred, truth)
    assert r["units"] == 2
    assert r["mean_absolute_error"] == pytest.approx(5)
    assert r["weighted_absolute_percent_error"] == pytest.approx(10 / 120 * 100)
    assert r["units_within_5_percent"] == pytest.approx(50)
    assert r["units_within_10_percent"] == pytest.approx(100)
    assert compare(pd.Series(dtype=float), truth) == {"units": 0}


def test_method_difference(table):
    d = method_difference(table)
    assert d["source_units"] == 2
    assert d["split_source_units"] == 1
    # B sends 50% to X by area and 75% by population: a quarter moves.
    assert d["mean_share_moved_split_units"] == pytest.approx(0.25)
    assert d["units_where_main_target_changes"] == 0
    assert method_difference(table.assign(population_weight=np.nan)) == {}
