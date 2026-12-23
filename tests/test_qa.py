import json

import pandas as pd

from crosswalk.build import build_crosswalk
from crosswalk.harmonize import harmonize
from crosswalk.qa import check_table, check_weights, run_checks, to_markdown, write_report
from tests.conftest import layer, rect


def by_name(report):
    return {c["check"]: c for c in report["checks"]}


def test_clean_crosswalk_passes(layers):
    s, t, pop = layers
    cw = build_crosswalk(s, t, pop)
    cw.layer_reports = {"src": {"features_out": 2, "invalid_geometries_fixed": 0, "self_overlap_m2": 0}}
    report = run_checks(cw)
    assert report["summary"]["status"] == "pass"
    assert report["summary"]["source_units_split"] == 1
    assert report["summary"]["population_total"] == 120
    assert by_name(report)["area_weight_sum"]["status"] == "pass"


def test_gaps_and_unmatched_units_warn():
    s, _ = harmonize(
        layer([{"id": "A", "geometry": rect(0, 10)}, {"id": "Far", "geometry": rect(50, 60)}]), "id"
    )
    t, _ = harmonize(
        layer([{"id": "X", "geometry": rect(0, 6)}, {"id": "Lonely", "geometry": rect(90, 95)}]), "id"
    )
    report = run_checks(build_crosswalk(s, t))
    checks = by_name(report)
    assert report["summary"]["status"] == "warn"
    assert checks["unmatched_source_units"]["units"][0]["id"] == "Far"
    assert checks["unmatched_target_units"]["units"][0]["id"] == "Lonely"
    assert checks["partly_covered_source_units"]["units"][0]["coverage"] == 0.6
    md = to_markdown(report)
    assert "## unmatched_source_units" in md
    assert "Far" in md


def test_slivers_with_people_warn(layers):
    s, t, pop = layers
    moved, _ = harmonize(
        layer([{"id": "X", "geometry": rect(0, 10.01)}, {"id": "Y", "geometry": rect(10.01, 20)}]), "id"
    )
    # A 1 cm strip of a 5 m small area holding 60,000 people holds 120.
    crowded = pop.assign(population=pop["population"].where(pop["id"] != "c3", 60_000))
    cw = build_crosswalk(s, moved, crowded, sliver_share=0.01)
    sl = by_name(run_checks(cw))["slivers"]
    assert sl["pieces"] == 1
    assert sl["status"] == "warn"
    assert sl["population"] == 120


def test_empty_split_unit_warns_but_empty_nested_unit_does_not(layers):
    s, t, pop = layers
    nobody = pop.assign(population=0.0)
    checks = by_name(run_checks(build_crosswalk(s, t, nobody)))
    # A is empty but inside X only; B is empty and split.
    assert checks["area_fallback"]["units"] == ["B"]
    assert checks["area_fallback"]["status"] == "warn"


def test_check_weights_catches_bad_tables():
    bad = pd.DataFrame(
        {
            "source_id": ["A", "A", "B", "B"],
            "target_id": ["X", "Y", "X", "X"],
            "area_weight": [0.5, 0.4, 1.2, 0.0],
        }
    )
    checks = {c["check"]: c for c in check_weights(bad)}
    assert checks["area_weight_sum"]["status"] == "fail"
    assert checks["area_weight_sum"]["failing"] == {"A": 0.9, "B": 1.2}
    assert checks["area_weight_range"]["status"] == "fail"
    assert checks["duplicate_pairs"]["status"] == "fail"


def test_check_table_reads_any_csv(tmp_path):
    ok = tmp_path / "ok.csv"
    pd.DataFrame({"source_id": ["1", "2"], "target_id": ["a", "a"], "area_weight": [1.0, 1.0]}).to_csv(
        ok, index=False
    )
    assert check_table(ok)["summary"]["status"] == "pass"
    broken = tmp_path / "broken.csv"
    pd.DataFrame({"source_id": ["1"], "weight": [1.0]}).to_csv(broken, index=False)
    try:
        check_table(broken)
    except KeyError as e:
        assert "target_id" in str(e)
    else:
        raise AssertionError("missing columns should raise")


def test_write_report(tmp_path, layers):
    s, t, pop = layers
    report = run_checks(build_crosswalk(s, t, pop, source_key="s", target_key="t"))
    j, m = write_report(report, tmp_path, "s_to_t")
    assert json.loads(j.read_text())["summary"]["source"] == "s"
    assert m.read_text().startswith("# Crosswalk quality report: s to t")
