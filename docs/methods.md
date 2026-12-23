# Methods

This page explains how a crosswalk is built, what each weight assumes, and where the method is known to be wrong. The numbers quoted come from [Results](results.md).

## The problem

Two organizations report on different maps. A municipality publishes counts by census subdivision, a postal-code based service by forward sortation area (FSA), a school board by school authority. To put one indicator on the other's map, each source unit has to be shared out among the target units it overlaps. A crosswalk is the table of those shares.

## Steps

### 1. Harmonize

Every layer is read with GeoPandas and brought to the same form (`crosswalk.harmonize`):

- **One projected CRS.** All areas are measured in EPSG:3400, NAD83 / Alberta 10-TM (Forest), in metres. Statistics Canada publishes its boundaries in EPSG:3347 (Statistics Canada Lambert) and Alberta its school authorities in EPSG:3400; the map services serve both as WGS84 GeoJSON, and the raw files are kept exactly as served. Areas computed in a geographic CRS (degrees) would be meaningless, so `build` refuses one.
- **Valid geometry.** Self-intersecting rings are repaired with `make_valid`, keeping only polygon parts. In the Alberta downloads this touched 10 dissemination areas, 3 census subdivisions, 1 FSA and 1 polygon in each school authority layer, and changed total area by less than 0.0001 m2 per layer.
- **One row per ID.** Rows that share an ID are merged; empty geometries and rows without an ID are dropped. Every change is counted in the layer report.
- **Self-overlap.** The area where two units of the same layer overlap is measured, because overlapping units would be counted twice when values are added up. None of the Alberta layers overlap.

### 2. Intersect

Source and target are intersected pair by pair (a spatial index finds candidate pairs; `shapely.intersection` computes each piece). Pieces with zero area, from units that only share an edge, are dropped.

**Slivers.** Boundaries drawn from different base maps rarely coincide exactly, so two lines that should be the same leave thin pieces along them. A piece is a sliver when it is less than `sliver_share` (default 0.1%) of **both** its source and its target unit; it is dropped and reported. Both shares must be small: a First Nation reserve inside a county is a tiny share of the county but all of the reserve, and must be kept. In the Alberta census subdivision to FSA crosswalk, 264 slivers were dropped, holding 287 people out of 4,262,635.

### 3. Weight

For each piece, two weights say what share of its source unit goes to that target:

- **Area weight** = piece area / source unit area covered by targets.
- **Population weight** = people in the piece / people in the source unit covered by targets.

People in a piece come from a small-area population layer (2021 dissemination areas, about 400 to 700 people each). A dissemination area cut by the piece boundary gives the piece the same share of its people as of its area: people are assumed to be spread evenly *within* a dissemination area, which is a much weaker assumption than spreading them evenly within a whole municipality or postal area.

A source unit with nobody in it (a park, a lake, an empty industrial area) has no population split to copy, so its population weights are its area weights and the row is flagged `area (no population)`.

The target-side shares (`target_area_share`, `target_population_share`) are the same pieces divided by the target unit's total instead; they are used to average rates.

Weights are rescaled to the part of each unit that is covered. A source unit only 60% covered by targets still has weights adding to 1, and the quality report lists it, because the rescaling assumes the uncovered part belongs with the covered part.

### 4. Interpolate

- **Counts** (people, cases, dollars): each source value is split by the source-side weights and the pieces are added up per target. Totals are conserved.
- **Rates and averages** (per cent, per 1,000, mean age): a target's value is the average of its sources' values, weighted by the target-side shares. Rates cannot be split and added.

Sources with no value are left out of the sum and counted in `<column>_missing_sources`, so a low total can be told apart from an incomplete one.

### 5. Check

`crosswalk qa` reports, for every crosswalk:

| Check | Fails or warns when |
|---|---|
| Weight sums | any unit's weights do not add to 1 within 1e-6 (fail) |
| Weight range | a weight is below 0 or above 1 (fail) |
| Duplicate pairs | a source and target pair appears twice (fail) |
| Unmatched units | a unit overlaps nothing on the other side (warn) |
| Partly covered units | less than `min_coverage` (99%) of a unit is covered (warn) |
| Slivers | dropped slivers held at least one person (warn) |
| Area fallback | an empty source unit is split across targets (warn) |
| Layer reports | a layer overlaps itself or had duplicate IDs (warn) |

## Why population weighting matters

Area weighting assumes people are spread evenly across a unit. Alberta's rural FSAs and counties are thousands of square kilometres with most people in a few towns, so area weights send most of a county's people to whichever postal area has the most farmland. Against published 2021 counts, area weighting moved census division populations to FSAs with a weighted error of 136.7%, and population weighting with 1.95%. See [Results](results.md) for all pairs.

## Limits

- **Even spread within a dissemination area.** Where a dissemination area is split, its people are split by area. This is the only source of error when the small areas nest in neither geography.
- **The published counts are not a perfect check.** Statistics Canada's FSA counts differ from the sum of the dissemination areas inside the FSA boundaries by 1.95% (83,084 people across the province), even though every dissemination area falls inside one FSA. No weighting method can get closer than that against the FSA counts.
- **Reserves without a 2021 count.** Eight Alberta reserves, including Tsuu T'ina Nation 145, Saddle Lake 125 and Stoney 142, 143, 144, have no published 2021 population (21 dissemination areas are blank). Blanks are never filled, so for weighting those dissemination areas count as nobody, and population weights send nothing to the parts of a source unit they cover. When a reserve is a whole source unit, it falls back to area weights and is flagged. Scores against published counts leave these units out, because there is nothing to compare with.
- **Population is not every indicator.** Population weights are right for things people carry with them. For indicators tied to something else (dwellings, jobs, land use), the right weight is that thing. Moving private dwelling counts from FSAs to census subdivisions with population weights gives a weighted error of 2.85%, but a median error of 14.6% in small places where households are larger or smaller than average.
- **Boundaries change.** The 2021 census boundaries, the 2013 federal electoral districts and the school authorities as served on the download date are different vintages. A crosswalk is only valid between the vintages it was built from; rebuild it when either side changes.
- **School authority boundaries are approximate.** Alberta Education describes the layer as an approximated visualization that may contain gaps, slivers and unattributed polygons; its legal boundaries are set by Ministerial Order.
- **Rescaling hides gaps.** A partly covered unit's weights still add to 1. The quality report lists every such unit; read it before publishing.

## Indigenous data sovereignty

See [Indigenous data sovereignty and OCAP](data-sovereignty.md) for how this project treats First Nations reserves and Metis Settlements, and what it deliberately leaves out.
