"""Config-driven runs: prepare layers, build crosswalks, check and score them."""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path

import geopandas as gpd
import pandas as pd

from . import __version__
from .build import Crosswalk, build_crosswalk
from .config import Config, Geography
from .harmonize import harmonize, load_population, population_from_table, read_layer
from .interpolate import compare, interpolate, method_difference
from .qa import run_checks, write_report

log = logging.getLogger(__name__)


class Workspace:
    """Harmonized layers for one config, kept on disk between runs.

    Reading and repairing the dissemination areas takes about half a minute,
    so each harmonized layer is saved as a GeoPackage and reused until its
    source file changes.
    """

    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.layer_dir = cfg.output_dir / "layers"
        self._layers: dict[str, gpd.GeoDataFrame] = {}
        self.reports: dict[str, dict] = {}
        self._population: gpd.GeoDataFrame | None = None

    def _harmonized(self, key: str, geo: Geography) -> gpd.GeoDataFrame:
        cached = self.layer_dir / f"{key}.gpkg"
        report_path = self.layer_dir / f"{key}_report.json"
        source_time = Path(geo.path).stat().st_mtime if Path(geo.path).exists() else 0
        if cached.exists() and report_path.exists() and cached.stat().st_mtime >= source_time:
            report = json.loads(report_path.read_text())
            if report.get("crs") == self.cfg.crs and report.get("id_field") == geo.id:
                self.reports[key] = report
                layer = gpd.read_file(cached)
                layer["id"] = layer["id"].astype("string")
                return layer
        layer, report = harmonize(read_layer(geo.path, geo.layer), geo.id, geo.name, self.cfg.crs)
        report["id_field"] = geo.id
        report["path"] = Path(geo.path).name
        self.layer_dir.mkdir(parents=True, exist_ok=True)
        layer.to_file(cached, driver="GPKG")
        report_path.write_text(json.dumps(report, indent=2) + "\n")
        self.reports[key] = report
        return layer

    def layer(self, key: str) -> gpd.GeoDataFrame:
        if key not in self._layers:
            if key not in self.cfg.geographies:
                raise KeyError(f"unknown geography '{key}'; configured: {sorted(self.cfg.geographies)}")
            log.info("preparing %s", key)
            self._layers[key] = self._harmonized(key, self.cfg.geographies[key])
        return self._layers[key]

    def population(self) -> gpd.GeoDataFrame | None:
        pop_cfg = self.cfg.population
        if pop_cfg is None:
            return None
        if self._population is None:
            if pop_cfg.geography:
                layer = self.layer(pop_cfg.geography)
                raw_id = self.cfg.geographies[pop_cfg.geography].id
                raw_path = self.cfg.geographies[pop_cfg.geography].path
            else:
                layer = self._harmonized("population", Geography(path=pop_cfg.path, id=pop_cfg.id))
                raw_id, raw_path = pop_cfg.id, pop_cfg.path
            if pop_cfg.table is not None:
                values = population_from_table(pop_cfg.table, pop_cfg.table_id, pop_cfg.column)
            else:
                raw = read_layer(raw_path)
                values = pd.Series(
                    pd.to_numeric(raw[pop_cfg.column], errors="coerce").values,
                    index=raw[raw_id].astype(str).str.strip(),
                )
            self._population = load_population(layer, values)
        return self._population

    def build(self, source: str, target: str) -> Crosswalk:
        cw = build_crosswalk(
            self.layer(source),
            self.layer(target),
            self.population(),
            source_key=source,
            target_key=target,
            sliver_share=self.cfg.options.sliver_share,
        )
        cw.layer_reports = {source: self.reports[source], target: self.reports[target]}
        return cw


def write_crosswalk(cw: Crosswalk, out_dir: Path, min_coverage: float = 0.99) -> dict:
    stem = f"{cw.source}_to_{cw.target}"
    (out_dir / "crosswalks").mkdir(parents=True, exist_ok=True)
    path = out_dir / "crosswalks" / f"{stem}.csv"
    table = (
        cw.table
        if cw.has_population
        else cw.table.drop(columns=["population", "population_weight", "target_population_share"])
    )
    table.to_csv(path, index=False, float_format="%.10g")
    report = run_checks(cw, min_coverage)
    write_report(report, out_dir / "qa", stem)
    return {"csv": path.relative_to(out_dir).as_posix(), **report["summary"]}


def evaluate_pair(ws: Workspace, cw: Crosswalk) -> dict | None:
    """Score interpolation against published counts, where both sides have them."""
    truth = ws.cfg.truth
    if cw.source not in truth or cw.target not in truth:
        return None
    src_t, tgt_t = truth[cw.source], truth[cw.target]
    src = pd.read_csv(src_t.table, dtype={src_t.id: str})
    tgt = pd.read_csv(tgt_t.table, dtype={tgt_t.id: str}).set_index(tgt_t.id)
    cols = [c for c in src_t.columns if c in tgt_t.columns]
    # A target that is not wholly covered, or that takes part of a source
    # that is not, cannot be expected to match its published count; scoring
    # it would blame the method for a gap in the boundaries.
    floor = ws.cfg.options.min_coverage
    partial_sources = set(cw.source_units.loc[cw.source_units["coverage"] < floor, "id"])
    tainted = set(cw.table.loc[cw.table["source_id"].isin(partial_sources), "target_id"])
    whole = set(cw.target_units.loc[cw.target_units["coverage"] >= floor, "id"])
    scorable = sorted(whole - tainted)
    results: dict = {
        "source": cw.source,
        "target": cw.target,
        "targets_scored": len(scorable),
        "targets_left_out_for_coverage": int(len(cw.target_units) - len(scorable)),
        "variables": {},
    }
    methods = ["area", "population"] if cw.has_population else ["area"]
    for col in cols:
        results["variables"][col] = {}
        for method in methods:
            pred = interpolate(cw.table, src, [col], id_column=src_t.id, kind="count", method=method)
            pred = pred[pred["target_id"].isin(scorable)]
            scored = compare(pred.set_index("target_id")[col], pd.to_numeric(tgt[col], errors="coerce"))
            scored["targets_with_missing_sources"] = int((pred[f"{col}_missing_sources"] > 0).sum())
            results["variables"][col][method] = scored
    if cw.has_population:
        results["method_difference"] = method_difference(cw.table)
    return results


def run(cfg: Config, pairs: list[tuple[str, str]] | None = None) -> dict:
    pairs = pairs or [(p.source, p.target) for p in cfg.pairs]
    if not pairs:
        raise ValueError("no pairs given; add `pairs:` to the config or pass --source and --target")
    ws = Workspace(cfg)
    out = cfg.output_dir
    out.mkdir(parents=True, exist_ok=True)
    summary: dict = {"version": __version__, "crs": cfg.crs, "pairs": [], "evaluation": []}
    for source, target in pairs:
        t0 = time.perf_counter()
        cw = ws.build(source, target)
        info = write_crosswalk(cw, out, cfg.options.min_coverage)
        info["seconds"] = round(time.perf_counter() - t0, 1)
        summary["pairs"].append(info)
        log.info(
            "%s to %s: %d rows, %s, %.1f s", source, target, info["rows"], info["status"], info["seconds"]
        )
        scored = evaluate_pair(ws, cw)
        if scored:
            summary["evaluation"].append(scored)
    summary["layers"] = ws.reports
    (out / "run_summary.json").write_text(json.dumps(summary, indent=2, default=str) + "\n")
    return summary
