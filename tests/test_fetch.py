import json

import pytest
import requests

from crosswalk import fetch
from crosswalk.sources import BOUNDARIES, CENSUS


class FakeResponse:
    def __init__(self, payload=None, text=""):
        self._payload = payload
        self.text = text

    def raise_for_status(self):
        pass

    def json(self):
        return self._payload


def feature(i):
    return {
        "type": "Feature",
        "properties": {"CSDUID": f"48{i:05d}", "CSDNAME": f"Place {i}"},
        "geometry": {
            "type": "Polygon",
            "coordinates": [[[-114, 51], [-113.9, 51], [-113.9, 51.1], [-114, 51]]],
        },
    }


CENSUS_CSV = (
    "DATAFLOW,REF_AREA,CHARACTERISTIC,OBS_VALUE,ALT_GEO_CODE,PROV_TERR\n"
    "x,a,1,100,4800001,48\n"
    "x,a,4,40,4800001,48\n"
    "x,b,1,,4800002,48\n"
    "x,c,1,999,3500001,35\n"
)


class FakeSession:
    def __init__(self, total=2500):
        self.total = total
        self.calls = []
        self.headers = {}

    def get(self, url, params=None, timeout=None, headers=None):
        self.calls.append((url, params))
        if "census-recensement" in url:
            return FakeResponse(text=CENSUS_CSV)
        start, n = params["resultOffset"], params["resultRecordCount"]
        feats = [feature(i) for i in range(start, min(start + n, self.total))]
        return FakeResponse({"type": "FeatureCollection", "features": feats})


def test_boundaries_are_read_page_by_page(tmp_path):
    session = FakeSession(total=2500)
    entry = fetch.fetch_boundary(BOUNDARIES["csd"], tmp_path, session)
    assert entry["features"] == 2500
    assert [p["resultOffset"] for _, p in session.calls] == [0, 1000, 2000]
    assert session.calls[0][1]["where"] == "PRUID='48'"
    data = json.loads((tmp_path / "csd.geojson").read_text())
    assert len(data["features"]) == 2500
    assert entry["licence"] == "Statistics Canada Open Licence"
    assert len(entry["sha256"]) == 64


def test_census_keeps_alberta_and_blank_values(tmp_path):
    entry = fetch.fetch_census("csd", tmp_path, FakeSession())
    rows = (tmp_path / "census_csd.csv").read_text().splitlines()
    assert rows == ["id,population,dwellings", "4800001,100,40", "4800002,,"]
    assert entry["rows"] == 2
    assert CENSUS["csd"].dataflow in entry["url"]


def test_fetch_all_writes_a_manifest(tmp_path, monkeypatch):
    monkeypatch.setattr(requests, "Session", lambda: FakeSession(total=3))
    manifest = fetch.fetch_all(tmp_path, ["csd", "school_public"])
    assert set(manifest["sources"]) == {"csd", "census_csd", "school_public"}
    on_disk = json.loads((tmp_path / "manifest.json").read_text())
    assert on_disk["sources"]["school_public"]["licence"] == "Open Government Licence - Alberta"
    assert on_disk["sources"]["csd"]["downloaded"]


def test_service_errors_are_raised(tmp_path):
    class ErrorSession(FakeSession):
        def get(self, url, params=None, timeout=None, headers=None):
            return FakeResponse({"error": {"code": 400, "message": "bad where"}})

    with pytest.raises(RuntimeError, match="service error"):
        fetch.fetch_boundary(BOUNDARIES["csd"], tmp_path, ErrorSession())


def test_retries_then_gives_up(monkeypatch):
    monkeypatch.setattr(fetch.time, "sleep", lambda s: None)
    calls = []

    class Flaky:
        def get(self, *a, **k):
            calls.append(1)
            raise requests.ConnectionError("down")

    with pytest.raises(requests.ConnectionError):
        fetch._get(Flaky(), "http://example.invalid")
    assert len(calls) == 3


def test_every_source_has_a_licence_and_page():
    for s in BOUNDARIES.values():
        assert s.licence and s.licence_url.startswith("https://")
        assert s.page_url.startswith("https://")
        assert s.layer_url.startswith("https://")
