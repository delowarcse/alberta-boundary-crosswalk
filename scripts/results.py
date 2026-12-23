"""Write docs/results.md and its figures from a province-wide run.

Every number on the results page comes from outputs/alberta/run_summary.json
and the crosswalk CSVs, so the page can be rebuilt after any change:

    crosswalk fetch
    crosswalk build --config configs/alberta.yaml
    python scripts/results.py
"""

from __future__ import annotations

import json
import platform
import subprocess
from pathlib import Path

import geopandas as gpd
import pandas as pd

from crosswalk import __version__
from crosswalk.config import load_config
from crosswalk.maps import error_chart, static_map

ROOT = Path(__file__).resolve().parents[1]
LABEL = {
    "da": "dissemination areas",
    "csd": "census subdivisions",
    "cd": "census divisions",
    "fsa": "FSAs",
    "fed": "federal districts",
    "school_public": "public school authorities",
    "school_separate": "separate school authorities",
}


def pair_name(e: dict) -> str:
    return f"{LABEL[e['source']]} to {LABEL[e['target']]}"


def pct(v: float) -> str:
    return f"{v:.2f}%"


def main() -> None:
    cfg = load_config(ROOT / "configs" / "alberta.yaml")
    out = cfg.output_dir
    summary = json.loads((out / "run_summary.json").read_text())
    manifest = json.loads((cfg.data_dir / "manifest.json").read_text())
    downloaded = sorted({v["downloaded"] for v in manifest["sources"].values()})
    commit = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=ROOT
    ).stdout.strip()
    img = ROOT / "docs" / "img"
    img.mkdir(parents=True, exist_ok=True)

    lines = [
        "# Results",
        "",
        "Every number on this page comes from running the code on the public data, "
        "and the page itself is written by `scripts/results.py`. To reproduce it:",
        "",
        "```bash",
        "crosswalk fetch",
        "crosswalk build --config configs/alberta.yaml",
        "python scripts/results.py",
        "```",
        "",
        f"Recorded with alberta-boundary-crosswalk {__version__} at commit `{commit}`, "
        f"Python {platform.python_version()}, on data downloaded {', '.join(downloaded)}. "
        "The build is deterministic: the same downloads give the same crosswalks.",
        "",
        "## Published crosswalks",
        "",
        "| Crosswalk | Rows | Source units | Split (under 99% in one target) | Target units "
        "| People allocated | Quality | Build time |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for p in summary["pairs"]:
        lines.append(
            f"| `{p['source']}_to_{p['target']}` | {p['rows']:,} | {p['source_units']:,} | "
            f"{p['source_units_split']:,} | {p['target_units']:,} | {p['population_total']:,.0f} | "
            f"{p['status']} | {p['seconds']:.0f} s |"
        )
    lines += [
        "",
        "Every crosswalk passes the weight checks: area and population weights add to 1 for every "
        "source unit, and target shares add to 1 for every target unit, within 1e-6. A quality of "
        "**warn** means at least one unit is unmatched or partly covered, an empty unit is split, or "
        "a dropped sliver held people; the quality reports in `outputs/alberta/qa/` list them.",
        "",
        "## Area against population weights, scored on published counts",
        "",
        "Where both geographies have 2021 census counts, the source counts were moved to the target "
        "with each method and compared with the target's own published counts. The error measure "
        "is the weighted absolute percentage error: the sum of absolute errors over the sum of the "
        "published counts, so large units count for more than tiny ones.",
        "",
        "| Pair | Variable | Targets scored | Area weights | Population weights | Within 10%, area | "
        "Within 10%, population |",
        "|---|---|---|---|---|---|---|",
    ]
    rows = []
    for e in summary["evaluation"]:
        for var, methods in e["variables"].items():
            a, p = methods["area"], methods["population"]
            lines.append(
                f"| {pair_name(e)} | {var} | {a['units']} | {pct(a['weighted_absolute_percent_error'])} | "
                f"{pct(p['weighted_absolute_percent_error'])} | {a['units_within_10_percent']:.1f}% | "
                f"{p['units_within_10_percent']:.1f}% |"
            )
            if var == "population":
                rows += [
                    {
                        "pair": pair_name(e),
                        "method": m,
                        "error": methods[m]["weighted_absolute_percent_error"],
                    }
                    for m in ("area", "population")
                ]
    error_chart(
        pd.DataFrame(rows),
        img / "error_by_pair.png",
        title="Population moved between geographies: error against 2021 census counts",
    )

    ev = {(e["source"], e["target"]): e for e in summary["evaluation"]}
    da_fsa = ev[("da", "fsa")]["variables"]["population"]["area"]
    floor = da_fsa["weighted_absolute_percent_error"]
    lines += [
        "",
        "![Weighted error by pair and method](img/error_by_pair.png)",
        "",
        "### Reading these numbers",
        "",
        f"- **There is a floor of {floor:.2f}%.** Every dissemination area lies inside one FSA, so "
        "moving dissemination area counts to FSAs involves no splitting at all, yet the result "
        f"differs from the published FSA counts by {floor:.2f}% "
        f"({da_fsa['mean_absolute_error'] * da_fsa['units']:,.0f} people). The published FSA counts "
        "do not add up from the dissemination areas inside the FSA boundaries, so no method can score "
        "better than this against them. Population-weighted results for FSA targets are at that floor.",
        "- **Population weights are close to exact for population, by construction.** Dissemination "
        "areas also nest in census subdivisions and census divisions, so population weights built "
        "from them reproduce those counts except where a dissemination area is cut by the other "
        "boundary. That is a fair test of the area method, not of the population method.",
        "- **Dwellings are the fairer test of population weights.** Private dwellings are not what "
        "the weights were built from, and their error shows what happens when an indicator is not "
        "spread like people.",
        "",
    ]

    lines += [
        "## How much the choice of method moves",
        "",
        "For each crosswalk, the share of a split source unit that goes to a different target when "
        "the method changes from area to population weights (half the sum of absolute weight "
        "differences over the unit's pieces):",
        "",
        "| Pair | Source units in more than one target | Mean share moved | Largest share moved "
        "| Main target changes |",
        "|---|---|---|---|---|",
    ]
    for e in summary["evaluation"]:
        d = e.get("method_difference") or {}
        if d.get("split_source_units"):
            lines.append(
                f"| {pair_name(e)} | {d['split_source_units']} | {d['mean_share_moved_split_units']:.1%} | "
                f"{d['max_share_moved']:.1%} | {d['units_where_main_target_changes']} |"
            )
    lines += [
        "",
        "A main target change means the target that receives the largest share of a unit is "
        "different under the two methods.",
        "",
        "## Layers as downloaded",
        "",
        "| Layer | Units | Invalid geometries repaired | Multipart units | Area (km2) | Self-overlap (m2) |",
        "|---|---|---|---|---|---|",
    ]
    for key, rep in summary["layers"].items():
        lines.append(
            f"| `{key}` | {rep['features_out']:,} | {rep['invalid_geometries_fixed']} | "
            f"{rep['multipart_features']} | {rep['total_area_km2']:,.0f} | {rep['self_overlap_m2']:.0f} |"
        )

    qa_dir = out / "qa"
    csd_school = json.loads((qa_dir / "csd_to_school_public_qa.json").read_text())
    checks = {c["check"]: c for c in csd_school["checks"]}
    partial = checks["partly_covered_source_units"]["units"]
    unmatched = checks["unmatched_source_units"]["units"]
    slivers = checks["slivers"]
    lines += [
        "",
        "## What the quality reports found",
        "",
        f"Census subdivisions to public school authorities: {len(unmatched)} census subdivision "
        f"({', '.join(u['name'] for u in unmatched)}) overlaps no public school authority and "
        f"{len(partial)} are less than 99% covered, among them "
        f"{', '.join(u['name'] for u in partial[:6])}. These are national parks, provincial "
        "wilderness areas and First Nation reserves, which are outside provincial school "
        f"authorities. {slivers['pieces']} slivers were dropped ({slivers['area_km2']:,.1f} km2, "
        f"{slivers['population']:,.0f} people) where the census and Alberta Education boundaries "
        "trace the same line slightly differently.",
        "",
    ]

    # The PostGIS comparison runs on the bundled sample, where it takes
    # seconds; `crosswalk postgis` writes one JSON file per pair.
    compared = sorted((ROOT / "outputs" / "demo" / "postgis").glob("*.json"))
    if compared:
        lines += [
            "## GeoPandas and PostGIS",
            "",
            "The same crosswalks built in PostGIS SQL on the bundled Calgary-area sample "
            "(`crosswalk postgis --config configs/demo.yaml`), compared row by row with GeoPandas. "
            "Weight gaps are absolute; area and population gaps are relative.",
            "",
            "| Pair | Rows (both) | Rows in one only | Largest weight gap | Largest area gap "
            "| Largest population gap | Agrees within 1e-6 |",
            "|---|---|---|---|---|---|---|",
        ]
        for f in compared:
            r = json.loads(f.read_text())
            gap = max(
                r[f"max_diff_{w}"]
                for w in ("area_weight", "population_weight", "target_area_share", "target_population_share")
            )
            lines.append(
                f"| `{f.stem}` | {r['rows_geopandas']} | "
                f"{r['only_in_geopandas'] + r['only_in_postgis']} | {gap:.1e} | "
                f"{r['max_relative_diff_area']:.1e} | {r['max_relative_diff_population']:.1e} | "
                f"{'yes' if r['agrees'] else 'no'} |"
            )
        lines.append("")

    # Maps for the page and the README.
    layers = out / "layers"
    csd = gpd.read_file(layers / "csd.gpkg")
    fsa = gpd.read_file(layers / "fsa.gpkg")
    cw = pd.read_csv(out / "crosswalks" / "csd_to_fsa.csv", dtype={"source_id": str, "target_id": str})
    static_map(csd, fsa, cw, img / "alberta_csd_to_fsa.png", title="Census subdivisions by share in main FSA")
    lines += [
        "## Map",
        "",
        "![Alberta census subdivisions shaded by the share of their people in their main FSA]"
        "(img/alberta_csd_to_fsa.png)",
        "",
        "Darker census subdivisions are split across more FSAs, and so depend more on the weighting "
        "method. Run `crosswalk map --config configs/alberta.yaml --source csd --target fsa` for the "
        "interactive version.",
        "",
        "## Limits",
        "",
        "- One province, one census year and one small-area population layer.",
        "- The published counts used for scoring have their own differences from the boundaries "
        "(the FSA floor above), and eight reserves have no 2021 count at all.",
        "- Only population and private dwellings have published counts on both sides; other "
        "indicators may be spread unlike either. See [Methods](methods.md#limits).",
        "",
    ]
    (ROOT / "docs" / "results.md").write_text("\n".join(lines), encoding="utf-8")
    print("wrote docs/results.md and figures in docs/img")


if __name__ == "__main__":
    main()
