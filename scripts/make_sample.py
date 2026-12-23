"""Cut the bundled demo sample out of the full downloads.

The sample is Census Division 6 (Calgary and the municipalities, county and
First Nation reserve around it). Census subdivisions and dissemination areas
nest in the division, so they are whole and their published counts still
apply. The other layers are clipped to the division's outline, so their
published counts do not, and the demo config gives no truth for them.

Usage: python scripts/make_sample.py [--raw data/raw] [--out data/sample]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd

DIVISION = "4806"
LAYERS = {
    "da": "DAUID",
    "csd": "CSDUID",
    "fsa": "CFSAUID",
    "fed": "FEDUID",
    "school_public": "Code",
    "school_separate": "Code",
}
# A clipped unit that keeps less than this share of its area inside the
# division is boundary noise from a neighbour, not part of the sample.
MIN_INSIDE = 0.01
CRS = "EPSG:3400"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, default=Path("data/raw"))
    ap.add_argument("--out", type=Path, default=Path("data/sample"))
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    gpkg = args.out / "division6.gpkg"
    gpkg.unlink(missing_ok=True)

    csd = gpd.read_file(args.raw / "csd.geojson").to_crs(CRS)
    csd["geometry"] = csd.geometry.make_valid()
    area = csd[csd["CSDUID"].str.startswith(DIVISION)].union_all()
    study = gpd.GeoDataFrame(geometry=[area], crs=CRS)

    counts = {}
    for key, id_field in LAYERS.items():
        layer = gpd.read_file(args.raw / f"{key}.geojson").to_crs(CRS)
        layer["geometry"] = layer.geometry.make_valid()
        if key in ("da", "csd"):
            # These nest in census divisions, so select whole units by code
            # instead of clipping and risking hairline edits to their shapes.
            code = "DAUID" if key == "da" else "CSDUID"
            part = layer[layer[code].str.startswith(DIVISION)].copy()
            part["share_inside"] = 1.0
        else:
            full_area = layer.geometry.area
            part = gpd.clip(layer, study)
            part = part[part.geom_type.isin(["Polygon", "MultiPolygon"])].copy()
            part["share_inside"] = (part.geometry.area / full_area.loc[part.index]).round(4)
            part = part[part["share_inside"] >= MIN_INSIDE]
        part = part.reset_index(drop=True)
        part.to_file(gpkg, layer=key, driver="GPKG")
        counts[key] = len(part)
        if key in ("da", "csd"):
            census = pd.read_csv(args.raw / f"census_{key}.csv", dtype={"id": str})
            census[census["id"].isin(part[id_field])].to_csv(args.out / f"census_{key}.csv", index=False)

    manifest = json.loads((args.raw / "manifest.json").read_text())
    keep = {k: v for k, v in manifest["sources"].items() if k in LAYERS or k in ("census_da", "census_csd")}
    (args.out / "sources.json").write_text(
        json.dumps({"division": DIVISION, "features": counts, "sources": keep}, indent=2) + "\n"
    )
    print(json.dumps(counts))


if __name__ == "__main__":
    main()
