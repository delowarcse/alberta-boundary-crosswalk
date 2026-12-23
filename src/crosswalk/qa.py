"""Quality checks for a crosswalk, as a JSON report and a readable Markdown one.

Each check ends as pass, warn or fail. A fail means the weights cannot be
used as they are (they do not add up); a warn means they can, but something
about the boundaries deserves a look before results are published.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from .build import Crosswalk

TOLERANCE = 1e-6


def _check(name: str, status: str, detail: str, **data) -> dict:
    return {"check": name, "status": status, "detail": detail, **data}


def check_weights(table: pd.DataFrame, tolerance: float = TOLERANCE) -> list[dict]:
    """Checks that need only the crosswalk table, so any crosswalk CSV can be tested."""
    out = []
    pairs = [
        ("area_weight", "source_id", "Area weights add to 1 for every source unit"),
        ("population_weight", "source_id", "Population weights add to 1 for every source unit"),
        ("target_area_share", "target_id", "Area shares add to 1 for every target unit"),
        ("target_population_share", "target_id", "Population shares add to 1 for every target unit"),
    ]
    for col, by, title in pairs:
        if col not in table.columns or table[col].isna().all():
            continue
        sums = table.groupby(by)[col].sum()
        worst = float((sums - 1).abs().max())
        bad = sums[(sums - 1).abs() > tolerance]
        out.append(
            _check(
                f"{col}_sum",
                "pass" if bad.empty else "fail",
                f"{title}: largest gap {worst:.2e}"
                + ("" if bad.empty else f"; {len(bad)} units off by more than {tolerance:g}"),
                units=int(len(sums)),
                failing=bad.round(9).to_dict(),
            )
        )
    for col in ("area_weight", "population_weight"):
        if col in table.columns:
            neg = table[(table[col] < 0) | (table[col] > 1 + TOLERANCE)]
            if not neg.empty:
                out.append(_check(f"{col}_range", "fail", f"{len(neg)} weights outside 0 to 1"))
    dup = table.duplicated(["source_id", "target_id"]).sum()
    if dup:
        out.append(_check("duplicate_pairs", "fail", f"{dup} source and target pairs appear twice"))
    return out


def run_checks(cw: Crosswalk, min_coverage: float = 0.99) -> dict:
    checks = check_weights(cw.table)
    for side, units in (("source", cw.source_units), ("target", cw.target_units)):
        other = "target" if side == "source" else "source"
        none = units[units["pieces"] == 0]
        checks.append(
            _check(
                f"unmatched_{side}_units",
                "pass" if none.empty else "warn",
                f"{len(none)} of {len(units)} {side} units overlap no {other} unit",
                units=none[["id", "name"]].astype(str).to_dict("records"),
            )
        )
        partial = units[(units["pieces"] > 0) & (units["coverage"] < min_coverage)]
        checks.append(
            _check(
                f"partly_covered_{side}_units",
                "pass" if partial.empty else "warn",
                f"{len(partial)} {side} units have less than {min_coverage:.0%} of their area "
                f"covered; their weights are rescaled to the covered part",
                units=partial.sort_values("coverage")[["id", "name", "coverage"]]
                .assign(coverage=lambda d: d["coverage"].round(4))
                .astype({"id": str, "name": str})
                .to_dict("records"),
            )
        )
    sl = cw.slivers
    sliver_pop = float(sl["population"].sum()) if cw.has_population and not sl.empty else 0.0
    checks.append(
        _check(
            "slivers",
            # Dropping boundary noise is the method working; it needs a look
            # only when the noise had people living in it.
            "warn" if sliver_pop >= 1 or (not cw.has_population and not sl.empty) else "pass",
            f"{len(sl)} sliver pieces dropped ({sl['area_m2'].sum() / 1e6:.3f} km2"
            + (f", {sliver_pop:.0f} people" if cw.has_population else "")
            + f"), each under {cw.options.get('sliver_share', 0):.1%} of both units",
            pieces=int(len(sl)),
            area_km2=round(float(sl["area_m2"].sum()) / 1e6, 3),
            population=round(sliver_pop, 1),
        )
    )
    if cw.has_population:
        fallback = cw.table[cw.table["weight_basis"] != "population"]
        empty = fallback["source_id"].unique()
        # An empty unit that sits inside one target loses nothing by falling
        # back to area; only a split one sends its values by a different rule.
        split = fallback.groupby("source_id").size()
        split = split[split > 1].index
        checks.append(
            _check(
                "area_fallback",
                "pass" if len(split) == 0 else "warn",
                f"{len(empty)} source units have no population and use area weights; "
                f"{len(split)} of them are split across targets",
                units=[str(x) for x in split],
            )
        )
    for key, rep in cw.layer_reports.items():
        fixed = rep.get("invalid_geometries_fixed", 0)
        overlap = rep.get("self_overlap_m2", 0)
        dup = rep.get("duplicate_id_rows_merged", 0)
        status = "warn" if overlap > 1 or dup else "pass"
        checks.append(
            _check(
                f"layer_{key}",
                status,
                f"{key}: {rep.get('features_out')} units, {fixed} invalid geometries repaired, "
                f"{dup} duplicate-ID rows merged, {overlap / 1e6:.3f} km2 of self-overlap",
                **rep,
            )
        )
    t = cw.table
    nested = (t.groupby("source_id")["area_weight"].max() >= 0.99).sum()
    summary = {
        "source": cw.source,
        "target": cw.target,
        "rows": int(len(t)),
        "source_units": int(len(cw.source_units)),
        "target_units": int(len(cw.target_units)),
        "source_units_nested": int(nested),
        "source_units_split": int(t["source_id"].nunique() - nested),
        "population_total": round(float(t["population"].sum()), 1) if cw.has_population else None,
        "status": _overall(checks),
    }
    return {"summary": summary, "checks": checks}


def _overall(checks: list[dict]) -> str:
    states = {c["status"] for c in checks}
    return "fail" if "fail" in states else "warn" if "warn" in states else "pass"


def to_markdown(report: dict, limit: int = 15) -> str:
    s = report["summary"]
    lines = [
        f"# Crosswalk quality report: {s.get('source', 'source')} to {s.get('target', 'target')}",
        "",
        f"Overall: **{s['status']}**",
        "",
    ]
    if "rows" in s:
        lines += [
            f"- {s['rows']} rows linking {s.get('source_units', '?')} source units "
            f"to {s.get('target_units', '?')} target units",
        ]
    if s.get("source_units_nested") is not None:
        lines.append(
            f"- {s['source_units_nested']} source units sit (99% or more) inside one target; "
            f"{s['source_units_split']} are split"
        )
    if s.get("population_total") is not None:
        lines.append(f"- {s['population_total']:,.0f} people allocated")
    lines += ["", "| Check | Status | Detail |", "|---|---|---|"]
    for c in report["checks"]:
        lines.append(f"| {c['check']} | {c['status']} | {c['detail']} |")
    for c in report["checks"]:
        units = c.get("units")
        if isinstance(units, list) and units and c["status"] != "pass":
            lines += ["", f"## {c['check']}", ""]
            for u in units[:limit]:
                lines.append(f"- {u if isinstance(u, str) else ', '.join(f'{k}: {v}' for k, v in u.items())}")
            if len(units) > limit:
                lines.append(f"- and {len(units) - limit} more (see the JSON report)")
    return "\n".join(lines) + "\n"


def check_table(path: Path) -> dict:
    table = pd.read_csv(path, dtype={"source_id": str, "target_id": str})
    missing = {"source_id", "target_id", "area_weight"} - set(table.columns)
    if missing:
        raise KeyError(f"{path} is missing columns {sorted(missing)}")
    checks = check_weights(table)
    return {
        "summary": {
            "source": "source",
            "target": "target",
            "rows": int(len(table)),
            "source_units": int(table["source_id"].nunique()),
            "target_units": int(table["target_id"].nunique()),
            "status": _overall(checks),
        },
        "checks": checks,
    }


def write_report(report: dict, out_dir: Path, stem: str) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    j = out_dir / f"{stem}_qa.json"
    m = out_dir / f"{stem}_qa.md"
    j.write_text(json.dumps(report, indent=2, default=str) + "\n", encoding="utf-8")
    m.write_text(to_markdown(report), encoding="utf-8")
    return j, m
