import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import Polygon

from crosswalk.harmonize import (
    describe_missing,
    harmonize,
    load_population,
    population_from_table,
    read_layer,
    self_overlap_area,
)
from tests.conftest import CRS, X0, Y0, layer, rect

BOWTIE = Polygon([(X0, Y0), (X0 + 10, Y0 + 10), (X0 + 10, Y0), (X0, Y0 + 10), (X0, Y0)])


def test_reprojects_and_keeps_ids_as_text(source_raw):
    out, rep = harmonize(source_raw.to_crs(4326), "code", "label", crs=CRS)
    assert out.crs.to_epsg() == 3400
    assert rep["crs_in"] == "EPSG:4326"
    assert list(out["id"]) == ["A", "B"]
    assert out["area_m2"].iloc[0] == pytest.approx(100, rel=1e-6)
    assert list(out.columns) == ["id", "name", "area_m2", "geometry"]


def test_numeric_ids_become_strings_without_decimals():
    g = layer([{"n": 4806001, "geometry": rect(0, 1)}])
    out, _ = harmonize(g, "n")
    assert out["id"].iloc[0] == "4806001"


def test_repairs_self_intersecting_ring():
    g = layer([{"id": "bow", "geometry": BOWTIE}])
    out, rep = harmonize(g, "id")
    assert rep["invalid_geometries_fixed"] == 1
    assert "Self-intersection" in next(iter(rep["invalid_reasons"]))
    assert out.is_valid.all()
    # A bow-tie becomes its two triangles, 25 m2 each.
    assert out["area_m2"].iloc[0] == pytest.approx(50)


def test_drops_empty_geometry_and_missing_ids():
    g = gpd.GeoDataFrame(
        {"id": ["a", None, "c", ""], "geometry": [rect(0, 1), rect(1, 2), None, rect(3, 4)]}, crs=CRS
    )
    out, rep = harmonize(g, "id")
    assert list(out["id"]) == ["a"]
    assert rep["empty_geometries_dropped"] == 1
    assert rep["missing_ids_dropped"] == 2


def test_merges_rows_that_share_an_id():
    g = layer(
        [{"id": "a", "nm": "A", "geometry": rect(0, 1)}, {"id": "a", "nm": "A", "geometry": rect(5, 6)}]
    )
    out, rep = harmonize(g, "id", "nm")
    assert len(out) == 1
    assert rep["duplicate_id_rows_merged"] == 2
    assert out["name"].iloc[0] == "A"
    assert out["area_m2"].iloc[0] == pytest.approx(20)


def test_reports_overlap_within_a_layer():
    g = layer([{"id": "a", "geometry": rect(0, 10)}, {"id": "b", "geometry": rect(5, 15)}])
    out, rep = harmonize(g, "id")
    assert rep["self_overlap_m2"] == pytest.approx(50)
    assert self_overlap_area(out) == pytest.approx(50)


def test_clear_errors_for_bad_input(source_raw, tmp_path):
    with pytest.raises(KeyError, match="ID column"):
        harmonize(source_raw, "nope")
    with pytest.raises(KeyError, match="name column"):
        harmonize(source_raw, "code", "nope")
    with pytest.raises(ValueError, match="no CRS"):
        harmonize(source_raw.set_crs(None, allow_override=True), "code")
    with pytest.raises(FileNotFoundError, match="crosswalk fetch"):
        read_layer(tmp_path / "missing.gpkg")


def test_population_join_keeps_blanks_as_missing(tmp_path):
    sa, _ = harmonize(layer([{"id": "1", "geometry": rect(0, 1)}, {"id": "2", "geometry": rect(1, 2)}]), "id")
    (tmp_path / "p.csv").write_text("code,people\n1,5\n2,\n")
    values = population_from_table(tmp_path / "p.csv", "code", "people")
    pop = load_population(sa, values)
    assert pop["population"].iloc[0] == 5
    assert pd.isna(pop["population"].iloc[1])
    assert describe_missing(pop) == {"units": 2, "units_without_count": 1, "population_total": 5.0}
    with pytest.raises(KeyError):
        population_from_table(tmp_path / "p.csv", "code", "nope")


def test_reads_a_named_layer(tmp_path, source_raw):
    path = tmp_path / "multi.gpkg"
    source_raw.to_file(path, layer="first")
    source_raw.iloc[:1].to_file(path, layer="second")
    assert len(read_layer(path, "second")) == 1
