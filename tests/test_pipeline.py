import json

import pandas as pd
import pytest
import yaml
from pydantic import ValidationError

from crosswalk.config import Config, load_config
from crosswalk.pipeline import Workspace, run


def test_config_paths_are_relative_to_the_file(files):
    cfg = load_config(files)
    assert cfg.geographies["src"].path == (files.parent / "data" / "source.gpkg").resolve()
    assert cfg.output_dir == (files.parent / "out").resolve()
    assert cfg.truth["tgt"].table.name == "truth_target.csv"


@pytest.mark.parametrize(
    "change, message",
    [
        ({"pairs": [{"source": "src", "target": "nope"}]}, "unknown geography"),
        ({"population": {"geography": "nope"}}, "not a geography"),
        ({"population": {"column": "pop"}}, "exactly one"),
        ({"population": {"path": "x.gpkg"}}, "population.id"),
        ({"truth": {"nope": {"table": "t.csv"}}}, "unknown geography"),
        ({"options": {"sliver_share": 2}}, "less than 1"),
    ],
)
def test_config_rejects_mistakes(files, change, message):
    raw = yaml.safe_load(files.read_text())
    raw.update(change)
    with pytest.raises(ValidationError, match=message):
        Config.model_validate(raw)


def test_run_writes_crosswalk_reports_and_scores(files):
    cfg = load_config(files)
    summary = run(cfg)
    out = cfg.output_dir
    table = pd.read_csv(out / "crosswalks" / "src_to_tgt.csv", dtype={"source_id": str})
    assert len(table) == 3
    assert table.groupby("source_id")["population_weight"].sum().tolist() == pytest.approx([1, 1])
    assert (out / "qa" / "src_to_tgt_qa.md").exists()
    assert json.loads((out / "run_summary.json").read_text())["pairs"][0]["status"] == "pass"
    scores = summary["evaluation"][0]["variables"]["population"]
    # The truth tables match the small areas exactly, so population weights
    # are exact and area weights are off by 20 people in each target.
    assert scores["population"]["weighted_absolute_percent_error"] == pytest.approx(0)
    assert scores["area"]["mean_absolute_error"] == pytest.approx(20)
    assert summary["evaluation"][0]["method_difference"]["split_source_units"] == 1


def test_layers_are_cached_between_runs(files):
    cfg = load_config(files)
    Workspace(cfg).layer("src")
    cached = cfg.output_dir / "layers" / "src.gpkg"
    assert cached.exists()
    stamp = cached.stat().st_mtime_ns
    layer = Workspace(cfg).layer("src")
    assert cached.stat().st_mtime_ns == stamp
    assert layer["id"].tolist() == ["A", "B"]


def test_unknown_pair_and_empty_pairs(files):
    cfg = load_config(files)
    with pytest.raises(KeyError, match="unknown geography"):
        Workspace(cfg).layer("nope")
    cfg.pairs = []
    with pytest.raises(ValueError, match="no pairs"):
        run(cfg)


def test_population_from_a_separate_file(files):
    raw = yaml.safe_load(files.read_text())
    raw["population"] = {"path": "small.gpkg", "id": "sa", "column": "pop"}
    files.write_text(yaml.safe_dump(raw))
    cfg = load_config(files)
    summary = run(cfg)
    assert summary["pairs"][0]["population_total"] == 120


def test_scoring_skips_targets_that_are_not_fully_covered(files):
    raw = yaml.safe_load(files.read_text())
    raw["options"] = {"min_coverage": 0.99}
    files.write_text(yaml.safe_dump(raw))
    cfg = load_config(files)
    ws = Workspace(cfg)
    from crosswalk.pipeline import evaluate_pair

    cw = ws.build("src", "tgt")
    cw.target_units.loc[cw.target_units["id"] == "Y", "coverage"] = 0.5
    scored = evaluate_pair(ws, cw)
    assert scored["targets_scored"] == 1
    assert scored["targets_left_out_for_coverage"] == 1
