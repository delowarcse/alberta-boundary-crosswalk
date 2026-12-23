"""Small layers whose crosswalk weights can be worked out by hand.

All shapes are rectangles placed in Alberta 10-TM coordinates. Two source
units A and B (each 10 by 10) sit under targets X and Y:

    x:   0         5        10        15        20
         | A: c1    | A: c2  | B: c3   | B: c4   |
         |-------- X (0 to 15) --------| Y (15-20)|

Small areas c1..c4 (5 wide) carry 10, 30, 60 and 20 people. So A goes wholly
to X; B splits 50/50 by area, and 60/80 to X and 20/80 to Y by population.
"""

from __future__ import annotations

import geopandas as gpd
import pytest
from shapely.geometry import box

CRS = "EPSG:3400"
X0, Y0 = 500_000.0, 6_000_000.0


def rect(x1, x2, y1=0.0, y2=10.0):
    return box(X0 + x1, Y0 + y1, X0 + x2, Y0 + y2)


def layer(rows: list[dict], crs: str = CRS) -> gpd.GeoDataFrame:
    return gpd.GeoDataFrame(rows, geometry="geometry", crs=crs)


@pytest.fixture
def source_raw():
    return layer(
        [
            {"code": "A", "label": "Unit A", "geometry": rect(0, 10)},
            {"code": "B", "label": "Unit B", "geometry": rect(10, 20)},
        ]
    )


@pytest.fixture
def target_raw():
    return layer(
        [
            {"tid": "X", "tname": "Target X", "geometry": rect(0, 15)},
            {"tid": "Y", "tname": "Target Y", "geometry": rect(15, 20)},
        ]
    )


@pytest.fixture
def small_raw():
    return layer(
        [
            {"sa": "c1", "pop": 10, "geometry": rect(0, 5)},
            {"sa": "c2", "pop": 30, "geometry": rect(5, 10)},
            {"sa": "c3", "pop": 60, "geometry": rect(10, 15)},
            {"sa": "c4", "pop": 20, "geometry": rect(15, 20)},
        ]
    )


@pytest.fixture
def layers(source_raw, target_raw, small_raw):
    import pandas as pd

    from crosswalk.harmonize import harmonize, load_population

    s, _ = harmonize(source_raw, "code", "label")
    t, _ = harmonize(target_raw, "tid", "tname")
    sa, _ = harmonize(small_raw, "sa")
    pop = load_population(sa, pd.Series(small_raw["pop"].values, index=small_raw["sa"]))
    return s, t, pop


@pytest.fixture
def files(tmp_path, source_raw, target_raw, small_raw):
    """The same layers written to disk with a config, as a user would have them."""
    d = tmp_path / "data"
    d.mkdir()
    source_raw.to_file(d / "source.gpkg")
    target_raw.to_file(d / "target.geojson", driver="GeoJSON")
    small_raw.to_file(d / "small.gpkg")
    (d / "truth_source.csv").write_text("id,population\nA,40\nB,80\n")
    (d / "truth_target.csv").write_text("id,population\nX,100\nY,20\n")
    cfg = tmp_path / "config.yaml"
    cfg.write_text(
        """
crs: EPSG:3400
data_dir: data
output_dir: out
geographies:
  src: {path: source.gpkg, id: code, name: label}
  tgt: {path: target.geojson, id: tid, name: tname}
  small: {path: small.gpkg, id: sa}
population: {geography: small, column: pop}
truth:
  src: {table: truth_source.csv, columns: [population]}
  tgt: {table: truth_target.csv, columns: [population]}
pairs:
  - {source: src, target: tgt}
"""
    )
    return cfg
