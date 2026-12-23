"""Download the public boundaries and census counts into a local folder.

Boundaries come from ArcGIS REST map services, read page by page as GeoJSON
(always WGS84) and stored unchanged; reprojection happens later in
`harmonize`, so the raw files stay exactly what the publisher served.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import logging
import time
from datetime import date
from pathlib import Path

import requests

from .sources import (
    BOUNDARIES,
    CENSUS,
    CENSUS_API,
    CENSUS_PAGE,
    DWELLINGS,
    POPULATION,
    STATCAN_LICENCE,
    STATCAN_LICENCE_URL,
    BoundarySource,
)

log = logging.getLogger(__name__)

USER_AGENT = "alberta-boundary-crosswalk (+https://github.com/delowarcse/alberta-boundary-crosswalk)"
PAGE_SIZE = 1000


def _get(session: requests.Session, url: str, params: dict | None = None, **kw) -> requests.Response:
    # Public map services drop the odd request under load; three tries with a
    # pause is enough in practice and keeps a failed run from hanging.
    for attempt in range(3):
        try:
            r = session.get(url, params=params, timeout=180, **kw)
            r.raise_for_status()
            return r
        except requests.RequestException:
            if attempt == 2:
                raise
            time.sleep(5 * (attempt + 1))
    raise AssertionError("unreachable")


def fetch_boundary(src: BoundarySource, out_dir: Path, session: requests.Session) -> dict:
    fields = ",".join(dict.fromkeys([src.id_field, *([src.name_field] if src.name_field else []), *src.keep]))
    features: list[dict] = []
    offset = 0
    while True:
        params = {
            "where": src.where,
            "outFields": fields,
            "returnGeometry": "true",
            "orderByFields": "OBJECTID",
            "resultOffset": offset,
            "resultRecordCount": PAGE_SIZE,
            "f": "geojson",
        }
        page = _get(session, f"{src.layer_url}/query", params).json()
        if "error" in page:
            raise RuntimeError(f"{src.key}: service error {page['error']}")
        batch = page.get("features", [])
        features.extend(batch)
        log.info("%s: %d features so far", src.key, len(features))
        if len(batch) < PAGE_SIZE and not page.get("exceededTransferLimit"):
            break
        offset += len(batch)
    path = out_dir / f"{src.key}.geojson"
    body = json.dumps({"type": "FeatureCollection", "features": features}).encode()
    path.write_bytes(body)
    return {
        "key": src.key,
        "label": src.label,
        "publisher": src.publisher,
        "url": f"{src.layer_url}/query?where={src.where}",
        "page": src.page_url,
        "licence": src.licence,
        "licence_url": src.licence_url,
        "vintage": src.vintage,
        "native_crs": src.native_crs,
        "served_crs": "EPSG:4326",
        "features": len(features),
        "file": path.name,
        "sha256": hashlib.sha256(body).hexdigest(),
    }


def fetch_census(key: str, out_dir: Path, session: requests.Session) -> dict:
    src = CENSUS[key]
    url = f"{CENSUS_API},{src.dataflow}/A5..1.{POPULATION}+{DWELLINGS}.1"
    r = _get(session, url, headers={"Accept": "application/vnd.sdmx.data+csv;version=1.0.0"})
    rows: dict[str, dict[str, str]] = {}
    for rec in csv.DictReader(io.StringIO(r.text)):
        if rec["PROV_TERR"] != "48":
            continue
        row = rows.setdefault(rec["ALT_GEO_CODE"], {"id": rec["ALT_GEO_CODE"]})
        name = "population" if rec["CHARACTERISTIC"] == POPULATION else "dwellings"
        # A blank value is a suppressed or incompletely enumerated area, not a
        # zero; keep it blank so it is never counted as nobody living there.
        row[name] = rec["OBS_VALUE"]
    path = out_dir / f"census_{key}.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["id", "population", "dwellings"])
        w.writeheader()
        for row in sorted(rows.values(), key=lambda x: x["id"]):
            w.writerow({k: row.get(k, "") for k in ("id", "population", "dwellings")})
    return {
        "key": f"census_{key}",
        "label": src.label,
        "publisher": "Statistics Canada",
        "url": url,
        "page": CENSUS_PAGE,
        "licence": STATCAN_LICENCE,
        "licence_url": STATCAN_LICENCE_URL,
        "vintage": "2021 Census of Population",
        "rows": len(rows),
        "file": path.name,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }


def fetch_all(out_dir: Path, keys: list[str] | None = None) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    keys = keys or list(BOUNDARIES)
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    manifest_path = out_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    manifest.setdefault("sources", {})
    for key in keys:
        log.info("downloading %s", key)
        entry = fetch_boundary(BOUNDARIES[key], out_dir, session)
        entry["downloaded"] = date.today().isoformat()
        manifest["sources"][key] = entry
        if key in CENSUS:
            entry = fetch_census(key, out_dir, session)
            entry["downloaded"] = date.today().isoformat()
            manifest["sources"][entry["key"]] = entry
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest
