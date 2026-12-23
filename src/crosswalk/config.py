"""Run configuration, read from YAML.

Paths in a config file are relative to that file, so a config and its data
can be moved together.
"""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, Field, model_validator


class Geography(BaseModel):
    path: Path
    id: str
    name: str | None = None
    label: str | None = None
    layer: str | None = None


class Population(BaseModel):
    """Where the small-area population used for population weights lives.

    Either `geography` names one of the configured geographies, or `path`
    points at a boundary file directly. The count is `column` in that layer,
    or in `table` (a CSV joined on `table_id`) when the boundaries have none.
    """

    geography: str | None = None
    path: Path | None = None
    id: str | None = None
    column: str = "population"
    table: Path | None = None
    table_id: str = "id"

    @model_validator(mode="after")
    def _one_source(self):
        if (self.geography is None) == (self.path is None):
            raise ValueError("population needs exactly one of 'geography' or 'path'")
        if self.path is not None and self.id is None:
            raise ValueError("population.path needs population.id")
        return self


class Truth(BaseModel):
    """Published counts for a geography, used to score interpolation."""

    table: Path
    id: str = "id"
    columns: list[str] = Field(default_factory=lambda: ["population", "dwellings"])


class Pair(BaseModel):
    source: str
    target: str


class Options(BaseModel):
    # A piece is a sliver when it is less than this share of both its source
    # and its target. Slivers come from boundaries drawn from different base
    # maps that should coincide but do not quite.
    sliver_share: float = Field(0.001, ge=0, lt=1)
    # Below this share of its area covered, a unit is reported as partly
    # unmatched rather than silently rescaled.
    min_coverage: float = Field(0.99, gt=0, le=1)


class Config(BaseModel):
    crs: str = "EPSG:3400"
    data_dir: Path = Path(".")
    output_dir: Path = Path("outputs")
    geographies: dict[str, Geography]
    population: Population | None = None
    truth: dict[str, Truth] = Field(default_factory=dict)
    pairs: list[Pair] = Field(default_factory=list)
    options: Options = Field(default_factory=Options)

    @model_validator(mode="after")
    def _known_keys(self):
        keys = set(self.geographies)
        if self.population and self.population.geography and self.population.geography not in keys:
            raise ValueError(f"population.geography '{self.population.geography}' is not a geography")
        for p in self.pairs:
            for k in (p.source, p.target):
                if k not in keys:
                    raise ValueError(f"pair uses unknown geography '{k}'")
        for k in self.truth:
            if k not in keys:
                raise ValueError(f"truth given for unknown geography '{k}'")
        return self

    def resolve(self, base: Path) -> Config:
        def r(p: Path | None, root: Path) -> Path | None:
            if p is None:
                return None
            return p if p.is_absolute() else (root / p).resolve()

        data = r(self.data_dir, base)
        out = self.model_copy(deep=True)
        out.data_dir = data
        out.output_dir = r(self.output_dir, base)
        for g in out.geographies.values():
            g.path = r(g.path, data)
        if out.population:
            out.population.path = r(out.population.path, data)
            out.population.table = r(out.population.table, data)
        for t in out.truth.values():
            t.table = r(t.table, data)
        return out


def load_config(path: str | Path) -> Config:
    path = Path(path)
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return Config.model_validate(raw).resolve(path.parent.resolve())
