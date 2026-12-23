"""The public boundary and census sources this project downloads.

Every source here is published under an open licence and holds boundaries or
census counts only. Health geographies and anything a community owns are left
out on purpose; see docs/methods.md for why.
"""

from __future__ import annotations

from dataclasses import dataclass, field

STATCAN_LICENCE = "Statistics Canada Open Licence"
STATCAN_LICENCE_URL = "https://www.statcan.gc.ca/en/reference/licence"
ALBERTA_LICENCE = "Open Government Licence - Alberta"
ALBERTA_LICENCE_URL = "https://open.alberta.ca/licence"

STATCAN_CBF = "https://geo.statcan.gc.ca/geo_wa/rest/services/2021/Cartographic_boundary_files/MapServer"
ALBERTA_EDU = (
    "https://geospatial.alberta.ca/titan/rest/services/nadc/"
    "edu_school_and_school_authority_boundary/MapServer"
)
CENSUS_API = "https://api.statcan.gc.ca/census-recensement/profile/sdmx/rest/data/STC_CP"

# Census Profile characteristic codes used by the census API.
POPULATION = "1"
DWELLINGS = "4"


@dataclass(frozen=True)
class BoundarySource:
    key: str
    label: str
    publisher: str
    service: str
    layer: int
    where: str
    id_field: str
    name_field: str | None
    vintage: str
    native_crs: str
    licence: str
    licence_url: str
    page_url: str
    keep: tuple[str, ...] = field(default_factory=tuple)

    @property
    def layer_url(self) -> str:
        return f"{self.service}/{self.layer}"


BOUNDARIES: dict[str, BoundarySource] = {
    s.key: s
    for s in [
        BoundarySource(
            key="da",
            label="Dissemination areas",
            publisher="Statistics Canada",
            service=STATCAN_CBF,
            layer=12,
            where="PRUID='48'",
            id_field="DAUID",
            name_field=None,
            vintage="2021 Census (reference date 2021-01-01)",
            native_crs="EPSG:3347",
            licence=STATCAN_LICENCE,
            licence_url=STATCAN_LICENCE_URL,
            page_url="https://www12.statcan.gc.ca/census-recensement/2021/geo/sip-pis/boundary-limites/index2021-eng.cfm?year=21",
            keep=("DGUID", "LANDAREA"),
        ),
        BoundarySource(
            key="csd",
            label="Census subdivisions (municipalities, reserves, Metis Settlements)",
            publisher="Statistics Canada",
            service=STATCAN_CBF,
            layer=9,
            where="PRUID='48'",
            id_field="CSDUID",
            name_field="CSDNAME",
            vintage="2021 Census (reference date 2021-01-01)",
            native_crs="EPSG:3347",
            licence=STATCAN_LICENCE,
            licence_url=STATCAN_LICENCE_URL,
            page_url="https://www12.statcan.gc.ca/census-recensement/2021/geo/sip-pis/boundary-limites/index2021-eng.cfm?year=21",
            keep=("DGUID", "CSDTYPE", "LANDAREA"),
        ),
        BoundarySource(
            key="cd",
            label="Census divisions",
            publisher="Statistics Canada",
            service=STATCAN_CBF,
            layer=4,
            where="PRUID='48'",
            id_field="CDUID",
            name_field="CDNAME",
            vintage="2021 Census (reference date 2021-01-01)",
            native_crs="EPSG:3347",
            licence=STATCAN_LICENCE,
            licence_url=STATCAN_LICENCE_URL,
            page_url="https://www12.statcan.gc.ca/census-recensement/2021/geo/sip-pis/boundary-limites/index2021-eng.cfm?year=21",
            keep=("DGUID", "CDTYPE", "LANDAREA"),
        ),
        BoundarySource(
            key="fsa",
            label="Forward sortation areas (first three characters of a postal code)",
            publisher="Statistics Canada",
            service=STATCAN_CBF,
            layer=14,
            where="PRUID='48'",
            id_field="CFSAUID",
            name_field=None,
            vintage="2021 Census (reference date 2021-01-01)",
            native_crs="EPSG:3347",
            licence=STATCAN_LICENCE,
            licence_url=STATCAN_LICENCE_URL,
            page_url="https://www12.statcan.gc.ca/census-recensement/2021/geo/sip-pis/boundary-limites/index2021-eng.cfm?year=21",
            keep=("DGUID", "LANDAREA"),
        ),
        BoundarySource(
            key="fed",
            label="Federal electoral districts (2013 Representation Order)",
            publisher="Statistics Canada",
            service=STATCAN_CBF,
            layer=3,
            where="PRUID='48'",
            id_field="FEDUID",
            name_field="FEDENAME",
            vintage="2021 Census boundary files, 2013 Representation Order",
            native_crs="EPSG:3347",
            licence=STATCAN_LICENCE,
            licence_url=STATCAN_LICENCE_URL,
            page_url="https://www12.statcan.gc.ca/census-recensement/2021/geo/sip-pis/boundary-limites/index2021-eng.cfm?year=21",
            keep=("DGUID", "LANDAREA"),
        ),
        BoundarySource(
            key="school_public",
            label="Public school authorities",
            publisher="Government of Alberta (Alberta Education)",
            service=ALBERTA_EDU,
            layer=3,
            where="1=1",
            id_field="Code",
            name_field="Name",
            vintage="Live service, read on the download date",
            native_crs="EPSG:3400",
            licence=ALBERTA_LICENCE,
            licence_url=ALBERTA_LICENCE_URL,
            page_url="https://open.alberta.ca/opendata/7b748476-27fb-40a1-a382-841f1e04b8a9",
        ),
        BoundarySource(
            key="school_separate",
            label="Separate school authorities",
            publisher="Government of Alberta (Alberta Education)",
            service=ALBERTA_EDU,
            layer=7,
            where="1=1",
            id_field="Code",
            name_field="Name",
            vintage="Live service, read on the download date",
            native_crs="EPSG:3400",
            licence=ALBERTA_LICENCE,
            licence_url=ALBERTA_LICENCE_URL,
            page_url="https://open.alberta.ca/opendata/7b748476-27fb-40a1-a382-841f1e04b8a9",
        ),
    ]
}


@dataclass(frozen=True)
class CensusSource:
    key: str
    dataflow: str
    label: str


# Census Profile tables whose geographies match a boundary layer above, so
# interpolated values can be checked against published counts.
CENSUS: dict[str, CensusSource] = {
    "da": CensusSource("da", "DF_DA", "Census Profile 2021, dissemination areas"),
    "csd": CensusSource("csd", "DF_CSD", "Census Profile 2021, census subdivisions"),
    "cd": CensusSource("cd", "DF_CD", "Census Profile 2021, census divisions"),
    "fsa": CensusSource("fsa", "DF_FSA", "Census Profile 2021, forward sortation areas"),
}
CENSUS_PAGE = "https://www12.statcan.gc.ca/wds-sdw/2021profile-profil2021-eng.cfm"
