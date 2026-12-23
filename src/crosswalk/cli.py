"""Command line: crosswalk fetch | build | interpolate | qa | map | postgis | demo | app."""

from __future__ import annotations

import argparse
import json
import logging
import subprocess
import sys
from pathlib import Path

from . import __version__

REPO = Path(__file__).resolve().parents[2]
DEMO_CONFIG = REPO / "configs" / "demo.yaml"


def demo_config():
    """The demo config from a clone, or the copy packaged inside the wheel."""
    import yaml

    from .config import Config, load_config

    if DEMO_CONFIG.exists():
        return load_config(DEMO_CONFIG)
    packaged = Path(__file__).with_name("sample")
    if not (packaged / "demo.yaml").exists():
        raise SystemExit("the bundled demo sample was not found; reinstall the package")
    raw = yaml.safe_load((packaged / "demo.yaml").read_text(encoding="utf-8"))
    # Installed, the sample sits inside the package and outputs go to the
    # working folder rather than into site-packages.
    raw["data_dir"] = str(packaged)
    raw["output_dir"] = str(Path.cwd() / "outputs" / "demo")
    return Config.model_validate(raw).resolve(packaged)


def _config(path: str | None):
    from .config import load_config

    return demo_config() if path is None else load_config(path)


def _adhoc_config(args):
    """A config for two files named on the command line instead of in YAML."""
    from .config import Config

    geos = {
        "source": {"path": Path(args.source_file).resolve(), "id": args.source_id, "name": args.source_name},
        "target": {"path": Path(args.target_file).resolve(), "id": args.target_id, "name": args.target_name},
    }
    raw: dict = {
        "crs": args.crs,
        "output_dir": Path(args.out or "outputs/custom").resolve(),
        "geographies": geos,
    }
    if args.population_file:
        raw["population"] = {
            "path": Path(args.population_file).resolve(),
            "id": args.population_id,
            "column": args.population_column,
        }
    raw["options"] = {"sliver_share": args.sliver_share}
    return Config.model_validate(raw)


def cmd_fetch(args) -> int:
    from .fetch import fetch_all

    manifest = fetch_all(Path(args.out), args.only or None)
    for key, entry in manifest["sources"].items():
        n = entry.get("features", entry.get("rows"))
        print(f"{key:18} {n:>6}  {entry['licence']}  ({entry['downloaded']})")
    print(f"Saved to {args.out}; sources and licences in {Path(args.out) / 'manifest.json'}")
    return 0


def cmd_build(args) -> int:
    from .pipeline import run

    if args.source_file or args.target_file:
        if not (args.source_file and args.target_file and args.source_id and args.target_id):
            raise SystemExit("--source-file and --target-file both need --source-id and --target-id")
        cfg = _adhoc_config(args)
        pairs = [("source", "target")]
    else:
        cfg = _config(args.config)
        if args.out:
            cfg.output_dir = Path(args.out).resolve()
        if args.source or args.target:
            if not (args.source and args.target):
                raise SystemExit("give both --source and --target, or neither to build every configured pair")
            pairs = [(args.source, args.target)]
        else:
            pairs = None
    summary = run(cfg, pairs)
    for p in summary["pairs"]:
        print(
            f"{p['source']} to {p['target']}: {p['rows']} rows, {p['source_units_split']} of "
            f"{p['source_units']} source units split, quality {p['status']} ({p['seconds']} s)"
        )
    for e in summary["evaluation"]:
        for var, methods in e["variables"].items():
            line = ", ".join(
                f"{m} {r['weighted_absolute_percent_error']:.2f}%"
                for m, r in methods.items()
                if r.get("units")
            )
            if line:
                print(f"  {e['source']} to {e['target']} {var}: weighted error {line}")
    print(f"Outputs in {cfg.output_dir}")
    return 0


def cmd_interpolate(args) -> int:
    import pandas as pd

    from .interpolate import interpolate

    cw = pd.read_csv(args.crosswalk, dtype={"source_id": str, "target_id": str})
    values = pd.read_csv(args.values, dtype={args.id_column: str})
    cols = [c.strip() for c in args.columns.split(",") if c.strip()]
    out = interpolate(cw, values, cols, id_column=args.id_column, kind=args.kind, method=args.method)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        out.to_csv(args.out, index=False, float_format="%.6f")
        print(f"{len(out)} target units written to {args.out}")
    else:
        out.to_csv(sys.stdout, index=False, float_format="%.6f")
    return 0


def cmd_qa(args) -> int:
    from .qa import check_table, run_checks, to_markdown, write_report

    if args.crosswalk:
        report = check_table(Path(args.crosswalk))
    else:
        from .pipeline import Workspace

        if not (args.source and args.target):
            raise SystemExit("give --crosswalk FILE, or --source and --target from a config")
        cfg = _config(args.config)
        cw = Workspace(cfg).build(args.source, args.target)
        report = run_checks(cw, cfg.options.min_coverage)
        j, m = write_report(report, cfg.output_dir / "qa", f"{args.source}_to_{args.target}")
        print(f"Reports written to {j} and {m}\n")
    print(to_markdown(report, limit=args.limit))
    return 1 if report["summary"]["status"] == "fail" else 0


def cmd_map(args) -> int:
    import pandas as pd

    from .maps import crosswalk_map
    from .pipeline import Workspace

    cfg = _config(args.config)
    ws = Workspace(cfg)
    path = cfg.output_dir / "crosswalks" / f"{args.source}_to_{args.target}.csv"
    if path.exists() and not args.rebuild:
        table = pd.read_csv(path, dtype={"source_id": str, "target_id": str})
    else:
        table = ws.build(args.source, args.target).table
    g = cfg.geographies
    m = crosswalk_map(
        ws.layer(args.source),
        ws.layer(args.target),
        table,
        weight=f"{args.method}_weight",
        source_label=g[args.source].label or args.source,
        target_label=g[args.target].label or args.target,
    )
    out = Path(args.out) if args.out else cfg.output_dir / "maps" / f"{args.source}_to_{args.target}.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    m.save(str(out))
    print(f"Map written to {out}")
    return 0


def cmd_postgis(args) -> int:
    from . import postgis
    from .pipeline import Workspace

    cfg = _config(args.config)
    ws = Workspace(cfg)
    pop = ws.population()
    if pop is None:
        raise SystemExit("the PostGIS comparison needs a population layer in the config")
    cw = ws.build(args.source, args.target)
    eng = postgis.engine(args.dsn)
    postgis.load_layers(eng, ws.layer(args.source), ws.layer(args.target), pop)
    sql = postgis.build_sql(eng, cfg.options.sliver_share)
    result = postgis.compare_tables(cw.table, sql)
    result["agrees_within"] = args.tolerance
    result["agrees"] = postgis.agrees(result, args.tolerance)
    out = cfg.output_dir / "postgis" / f"{args.source}_to_{args.target}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + "\n")
    sql.to_csv(out.with_suffix(".csv"), index=False, float_format="%.10g")
    print(json.dumps(result, indent=2))
    return 0 if result["agrees"] else 1


def cmd_demo(args) -> int:
    import pandas as pd

    from .interpolate import interpolate
    from .maps import crosswalk_map, static_map
    from .pipeline import Workspace, run

    cfg = demo_config()
    if args.out:
        cfg.output_dir = Path(args.out).resolve()
    summary = run(cfg)
    ws = Workspace(cfg)
    for p in summary["pairs"]:
        print(f"{p['source']} to {p['target']}: {p['rows']} rows, quality {p['status']}")
    # Show the two methods on one transfer: census subdivision population
    # moved to postal areas.
    cw = pd.read_csv(
        cfg.output_dir / "crosswalks" / "csd_to_fsa.csv", dtype={"source_id": str, "target_id": str}
    )
    census = pd.read_csv(cfg.truth["csd"].table, dtype={"id": str})
    both = interpolate(cw, census, ["population"], kind="count", method="area")[["target_id", "population"]]
    pop = interpolate(cw, census, ["population"], kind="count", method="population")
    both = both.rename(columns={"population": "by_area"}).assign(by_population=pop["population"].values)
    both["difference"] = both["by_population"] - both["by_area"]
    both.to_csv(cfg.output_dir / "csd_population_to_fsa.csv", index=False, float_format="%.1f")
    big = both.reindex(both["difference"].abs().sort_values(ascending=False).index).head(5)
    print("\nCensus subdivision population moved to postal areas, largest differences between methods:")
    for r in big.itertuples():
        print(f"  {r.target_id}: by area {r.by_area:,.0f}, by population {r.by_population:,.0f}")
    if not args.no_maps:
        maps = cfg.output_dir / "maps"
        maps.mkdir(parents=True, exist_ok=True)
        crosswalk_map(
            ws.layer("csd"),
            ws.layer("fsa"),
            cw,
            source_label="Census subdivision",
            target_label="Postal area (FSA)",
        ).save(str(maps / "csd_to_fsa.html"))
        static_map(
            ws.layer("csd"),
            ws.layer("fsa"),
            cw,
            maps / "csd_to_fsa.png",
            title="Census subdivisions shaded by share in their main postal area",
        )
        print(f"\nMaps in {maps}")
    print(f"Crosswalks and quality reports in {cfg.output_dir}")
    return 0


def cmd_app(args) -> int:
    app = Path(__file__).with_name("app.py")
    cmd = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        str(app),
        # Streamlit sends usage statistics unless told not to; this tool
        # stays offline unless the user fetches data on purpose.
        "--browser.gatherUsageStats",
        "false",
        "--client.toolbarMode",
        "minimal",
    ]
    if args.port:
        cmd += ["--server.port", str(args.port)]
    if args.address:
        cmd += ["--server.address", args.address]
    if args.headless:
        cmd += ["--server.headless", "true"]
    if args.config:
        cmd += ["--", "--config", str(Path(args.config).resolve())]
    return subprocess.call(cmd)


def cmd_sources(args) -> int:
    from .sources import BOUNDARIES, CENSUS, CENSUS_PAGE

    for s in BOUNDARIES.values():
        pad = " " * 17
        print(f"{s.key:16} {s.label}\n{pad}{s.publisher}, {s.vintage}\n{pad}{s.licence}: {s.licence_url}\n")
    print(f"Census counts: {', '.join(c.label for c in CENSUS.values())}\n  {CENSUS_PAGE}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="crosswalk",
        description="Crosswalks between boundary sets, with area and population weights.",
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    p.add_argument("-v", "--verbose", action="store_true", help="log progress")
    sub = p.add_subparsers(dest="command", required=True)

    f = sub.add_parser("fetch", help="download public Alberta boundaries and census counts")
    f.add_argument("--out", default="data/raw")
    f.add_argument("--only", nargs="*", help="keys to download (default all; see `crosswalk sources`)")
    f.set_defaults(func=cmd_fetch)

    b = sub.add_parser("build", help="build crosswalks from a config, or from two files")
    b.add_argument("--config", help="YAML config (default: the bundled demo)")
    b.add_argument("--source", help="source geography key from the config")
    b.add_argument("--target", help="target geography key from the config")
    b.add_argument("--out", help="output folder")
    g = b.add_argument_group("two files instead of a config")
    g.add_argument("--source-file")
    g.add_argument("--source-id")
    g.add_argument("--source-name")
    g.add_argument("--target-file")
    g.add_argument("--target-id")
    g.add_argument("--target-name")
    g.add_argument("--population-file", help="small areas with a population column")
    g.add_argument("--population-id")
    g.add_argument("--population-column", default="population")
    g.add_argument("--crs", default="EPSG:3400", help="projected CRS for areas (default EPSG:3400)")
    g.add_argument("--sliver-share", type=float, default=0.001)
    b.set_defaults(func=cmd_build)

    i = sub.add_parser("interpolate", help="move values from source to target units through a crosswalk")
    i.add_argument("--crosswalk", required=True)
    i.add_argument("--values", required=True, help="CSV with one row per source unit")
    i.add_argument("--columns", required=True, help="comma-separated columns to move")
    i.add_argument("--id-column", default="id")
    i.add_argument("--kind", choices=["count", "rate"], default="count")
    i.add_argument("--method", choices=["area", "population"], default="population")
    i.add_argument("--out")
    i.set_defaults(func=cmd_interpolate)

    q = sub.add_parser("qa", help="quality report for a crosswalk")
    q.add_argument("--crosswalk", help="check any crosswalk CSV on its own")
    q.add_argument("--config")
    q.add_argument("--source")
    q.add_argument("--target")
    q.add_argument("--limit", type=int, default=15, help="units listed per check")
    q.set_defaults(func=cmd_qa)

    m = sub.add_parser("map", help="interactive HTML map of a crosswalk")
    m.add_argument("--config")
    m.add_argument("--source", required=True)
    m.add_argument("--target", required=True)
    m.add_argument("--method", choices=["area", "population"], default="population")
    m.add_argument("--rebuild", action="store_true", help="rebuild instead of reading the saved CSV")
    m.add_argument("--out")
    m.set_defaults(func=cmd_map)

    pg = sub.add_parser("postgis", help="rebuild a crosswalk in PostGIS and compare with GeoPandas")
    pg.add_argument("--config")
    pg.add_argument("--source", required=True)
    pg.add_argument("--target", required=True)
    pg.add_argument("--dsn", help="SQLAlchemy URL (default: $CROSSWALK_DSN or the docker-compose database)")
    pg.add_argument("--tolerance", type=float, default=1e-6)
    pg.set_defaults(func=cmd_postgis)

    d = sub.add_parser("demo", help="run every step on the bundled Calgary-area sample")
    d.add_argument("--out")
    d.add_argument("--no-maps", action="store_true")
    d.set_defaults(func=cmd_demo)

    a = sub.add_parser("app", help="open the map app in a browser")
    a.add_argument("--config")
    a.add_argument("--port", type=int)
    a.add_argument("--address")
    a.add_argument("--headless", action="store_true")
    a.set_defaults(func=cmd_app)

    s = sub.add_parser("sources", help="list the public sources and their licences")
    s.set_defaults(func=cmd_sources)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    try:
        return args.func(args)
    except (FileNotFoundError, KeyError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
