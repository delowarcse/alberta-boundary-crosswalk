import re
from pathlib import Path

import pandas as pd
import pytest

from crosswalk import __version__
from crosswalk.cli import build_parser, main

COMMANDS = ["fetch", "build", "interpolate", "qa", "map", "postgis", "demo", "app", "sources"]


def test_version(capsys):
    with pytest.raises(SystemExit):
        main(["--version"])
    assert __version__ in capsys.readouterr().out


def test_help_lists_every_command():
    text = build_parser().format_help()
    for cmd in COMMANDS:
        assert re.search(rf"^ {{4}}{cmd}(\s|$)", text, re.MULTILINE), cmd


def test_build_from_two_files(tmp_path, files, capsys):
    data = files.parent / "data"
    code = main(
        [
            "build",
            "--source-file",
            str(data / "source.gpkg"),
            "--source-id",
            "code",
            "--source-name",
            "label",
            "--target-file",
            str(data / "target.geojson"),
            "--target-id",
            "tid",
            "--population-file",
            str(data / "small.gpkg"),
            "--population-id",
            "sa",
            "--population-column",
            "pop",
            "--out",
            str(tmp_path / "adhoc"),
        ]
    )
    assert code == 0
    out = capsys.readouterr().out
    assert "source to target: 3 rows, 1 of 2 source units split" in out
    table = pd.read_csv(tmp_path / "adhoc" / "crosswalks" / "source_to_target.csv")
    assert set(table["weight_basis"]) == {"population"}


def test_build_from_config_then_interpolate_and_check(tmp_path, files, capsys):
    assert main(["build", "--config", str(files)]) == 0
    out = capsys.readouterr().out
    assert "src to tgt population: weighted error area 33.33%, population 0.00%" in out
    cw = files.parent / "out" / "crosswalks" / "src_to_tgt.csv"
    values = tmp_path / "v.csv"
    values.write_text("id,people\nA,40\nB,80\n")
    result = tmp_path / "moved.csv"
    assert (
        main(
            [
                "interpolate",
                "--crosswalk",
                str(cw),
                "--values",
                str(values),
                "--columns",
                "people",
                "--out",
                str(result),
            ]
        )
        == 0
    )
    moved = pd.read_csv(result).set_index("target_id")["people"]
    assert moved.to_dict() == {"X": 100, "Y": 20}
    assert main(["qa", "--crosswalk", str(cw)]) == 0
    assert "Overall: **pass**" in capsys.readouterr().out
    assert main(["qa", "--config", str(files), "--source", "src", "--target", "tgt"]) == 0
    assert main(["map", "--config", str(files), "--source", "src", "--target", "tgt"]) == 0
    assert (files.parent / "out" / "maps" / "src_to_tgt.html").exists()


def test_interpolate_to_stdout(files, tmp_path, capsys):
    main(["build", "--config", str(files)])
    capsys.readouterr()
    values = tmp_path / "v.csv"
    values.write_text("id,rate\nA,0.1\nB,0.3\n")
    cw = files.parent / "out" / "crosswalks" / "src_to_tgt.csv"
    main(
        [
            "interpolate",
            "--crosswalk",
            str(cw),
            "--values",
            str(values),
            "--columns",
            "rate",
            "--kind",
            "rate",
        ]
    )
    assert "target_id,target_name,rate,rate_missing_sources" in capsys.readouterr().out


def test_qa_fails_on_broken_weights(tmp_path, capsys):
    bad = tmp_path / "bad.csv"
    bad.write_text("source_id,target_id,area_weight\n1,a,0.7\n")
    assert main(["qa", "--crosswalk", str(bad)]) == 1
    assert "fail" in capsys.readouterr().out


def test_user_errors_exit_cleanly(tmp_path, files, capsys):
    assert main(["build", "--config", str(files), "--source", "src", "--target", "nope"]) == 2
    assert "unknown geography" in capsys.readouterr().err
    with pytest.raises(SystemExit):
        main(["build", "--source-file", "a.gpkg"])
    with pytest.raises(SystemExit):
        main(["build", "--config", str(files), "--source", "src"])
    with pytest.raises(SystemExit):
        main(["qa"])


def test_sources_lists_licences(capsys):
    assert main(["sources"]) == 0
    out = capsys.readouterr().out
    assert "Statistics Canada Open Licence" in out
    assert "Open Government Licence - Alberta" in out


def test_app_command_turns_off_usage_statistics(monkeypatch):
    seen = {}
    monkeypatch.setattr("subprocess.call", lambda cmd: seen.setdefault("cmd", cmd) and 0)
    main(["app", "--port", "8600", "--headless", "--config", "configs/demo.yaml"])
    cmd = seen["cmd"]
    assert cmd[cmd.index("--browser.gatherUsageStats") + 1] == "false"
    assert cmd[cmd.index("--server.port") + 1] == "8600"
    assert Path(cmd[-1]).name == "demo.yaml"


def test_fetch_command_prints_sources(monkeypatch, tmp_path, capsys):
    def fake(out, keys):
        return {"sources": {"csd": {"features": 3, "licence": "L", "downloaded": "2026-12-23"}}}

    monkeypatch.setattr("crosswalk.fetch.fetch_all", fake)
    assert main(["fetch", "--out", str(tmp_path)]) == 0
    assert "csd" in capsys.readouterr().out
