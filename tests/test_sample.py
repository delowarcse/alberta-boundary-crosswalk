"""Checks on the real boundaries in the bundled Calgary-area sample."""

import numpy as np
import pandas as pd
import pytest

from crosswalk.cli import demo_config, main
from crosswalk.pipeline import Workspace


@pytest.fixture(scope="module")
def ws(tmp_path_factory):
    cfg = demo_config()
    cfg.output_dir = tmp_path_factory.mktemp("sample")
    return Workspace(cfg)


@pytest.mark.parametrize("source, target", [("csd", "fsa"), ("fsa", "csd"), ("csd", "school_public")])
def test_real_weights_sum_to_one(ws, source, target):
    tab = ws.build(source, target).table
    for col, by in (
        ("area_weight", "source_id"),
        ("population_weight", "source_id"),
        ("target_area_share", "target_id"),
        ("target_population_share", "target_id"),
    ):
        np.testing.assert_allclose(tab.groupby(by)[col].sum(), 1.0, atol=1e-9)
    assert ((tab["area_weight"] > 0) & (tab["area_weight"] <= 1 + 1e-12)).all()


def test_nested_units_get_exact_counts(ws):
    # Dissemination areas nest in census subdivisions, so moving their
    # published counts up must reproduce the subdivision counts exactly.
    tab = ws.build("da", "csd").table
    assert (tab.groupby("source_id").size() == 1).all()
    da = pd.read_csv(ws.cfg.truth["da"].table, dtype={"id": str})
    csd = pd.read_csv(ws.cfg.truth["csd"].table, dtype={"id": str}).set_index("id")
    from crosswalk.interpolate import interpolate

    moved = interpolate(tab, da, ["population"], method="area").set_index("target_id")["population"]
    complete = csd["population"].dropna().index
    np.testing.assert_allclose(moved[complete], csd.loc[complete, "population"])


def test_sample_layers_are_clean(ws):
    for key in ("da", "csd", "fsa", "school_public"):
        layer = ws.layer(key)
        assert layer.is_valid.all()
        assert layer.crs.to_epsg() == 3400
        assert ws.reports[key]["self_overlap_m2"] < 1


def test_demo_command(tmp_path, capsys):
    assert main(["demo", "--out", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "csd to fsa:" in out
    assert (tmp_path / "maps" / "csd_to_fsa.html").exists()
    assert (tmp_path / "maps" / "csd_to_fsa.png").exists()
    moved = pd.read_csv(tmp_path / "csd_population_to_fsa.csv")
    assert moved["by_area"].sum() == pytest.approx(moved["by_population"].sum(), rel=1e-6)
