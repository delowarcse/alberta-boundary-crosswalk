# Results

Every number on this page comes from running the code on the public data, and the page itself is written by `scripts/results.py`. To reproduce it:

```bash
crosswalk fetch
crosswalk build --config configs/alberta.yaml
python scripts/results.py
```

Recorded with alberta-boundary-crosswalk 0.1.0 at commit `44c6205`, Python 3.12.7, on data downloaded 2026-12-23. The build is deterministic: the same downloads give the same crosswalks.

## Published crosswalks

| Crosswalk | Rows | Source units | Split (under 99% in one target) | Target units | People allocated | Quality | Build time |
|---|---|---|---|---|---|---|---|
| `csd_to_fsa` | 598 | 423 | 45 | 154 | 4,262,348 | warn | 57 s |
| `fsa_to_csd` | 598 | 154 | 58 | 423 | 4,262,348 | warn | 30 s |
| `cd_to_fsa` | 191 | 19 | 18 | 154 | 4,262,553 | warn | 20 s |
| `fsa_to_cd` | 191 | 154 | 11 | 19 | 4,262,553 | warn | 22 s |
| `da_to_fsa` | 6,203 | 6,203 | 0 | 154 | 4,262,635 | pass | 34 s |
| `csd_to_school_public` | 535 | 423 | 52 | 42 | 4,254,671 | warn | 16 s |
| `csd_to_school_separate` | 232 | 423 | 13 | 17 | 3,775,675 | warn | 4 s |
| `fsa_to_school_public` | 289 | 154 | 48 | 42 | 4,254,908 | warn | 14 s |
| `da_to_school_public` | 6,679 | 6,203 | 200 | 42 | 4,255,074 | warn | 20 s |
| `csd_to_fed` | 461 | 423 | 17 | 34 | 4,262,634 | pass | 14 s |

Every crosswalk passes the weight checks: area and population weights add to 1 for every source unit, and target shares add to 1 for every target unit, within 1e-6. A quality of **warn** means at least one unit is unmatched or partly covered, an empty unit is split, or a dropped sliver held people; the quality reports in `outputs/alberta/qa/` list them.

## Area against population weights, scored on published counts

Where both geographies have 2021 census counts, the source counts were moved to the target with each method and compared with the target's own published counts. The error measure is the weighted absolute percentage error: the sum of absolute errors over the sum of the published counts, so large units count for more than tiny ones.

| Pair | Variable | Targets scored | Area weights | Population weights | Within 10%, area | Within 10%, population |
|---|---|---|---|---|---|---|
| census subdivisions to FSAs | population | 154 | 43.72% | 1.96% | 26.6% | 91.6% |
| census subdivisions to FSAs | dwellings | 154 | 44.65% | 11.07% | 26.0% | 57.8% |
| FSAs to census subdivisions | population | 415 | 45.82% | 0.92% | 2.2% | 96.6% |
| FSAs to census subdivisions | dwellings | 415 | 46.65% | 2.85% | 1.9% | 35.9% |
| census divisions to FSAs | population | 154 | 136.67% | 1.95% | 0.6% | 91.6% |
| census divisions to FSAs | dwellings | 154 | 136.31% | 12.39% | 1.9% | 53.9% |
| FSAs to census divisions | population | 19 | 7.87% | 0.32% | 26.3% | 100.0% |
| FSAs to census divisions | dwellings | 19 | 8.46% | 0.74% | 26.3% | 94.7% |
| dissemination areas to FSAs | population | 154 | 1.95% | 1.95% | 91.6% | 91.6% |
| dissemination areas to FSAs | dwellings | 154 | 1.97% | 1.97% | 92.2% | 92.2% |

![Weighted error by pair and method](img/error_by_pair.png)

### Reading these numbers

- **There is a floor of 1.95%.** Every dissemination area lies inside one FSA, so moving dissemination area counts to FSAs involves no splitting at all, yet the result differs from the published FSA counts by 1.95% (83,084 people). The published FSA counts do not add up from the dissemination areas inside the FSA boundaries, so no method can score better than this against them. Population-weighted results for FSA targets are at that floor.
- **Population weights are close to exact for population, by construction.** Dissemination areas also nest in census subdivisions and census divisions, so population weights built from them reproduce those counts except where a dissemination area is cut by the other boundary. That is a fair test of the area method, not of the population method.
- **Dwellings are the fairer test of population weights.** Private dwellings are not what the weights were built from, and their error shows what happens when an indicator is not spread like people.

## How much the choice of method moves

For each crosswalk, the share of a split source unit that goes to a different target when the method changes from area to population weights (half the sum of absolute weight differences over the unit's pieces):

| Pair | Source units in more than one target | Mean share moved | Largest share moved | Main target changes |
|---|---|---|---|---|
| census subdivisions to FSAs | 48 | 19.0% | 82.4% | 19 |
| FSAs to census subdivisions | 66 | 62.6% | 96.6% | 53 |
| census divisions to FSAs | 19 | 42.2% | 78.5% | 10 |
| FSAs to census divisions | 13 | 25.4% | 54.2% | 6 |

A main target change means the target that receives the largest share of a unit is different under the two methods.

## Layers as downloaded

| Layer | Units | Invalid geometries repaired | Multipart units | Area (km2) | Self-overlap (m2) |
|---|---|---|---|---|---|
| `csd` | 423 | 3 | 24 | 662,715 | 0 |
| `fsa` | 154 | 1 | 26 | 662,715 | 0 |
| `da` | 6,203 | 10 | 0 | 662,715 | 0 |
| `cd` | 19 | 0 | 0 | 662,715 | 0 |
| `school_public` | 42 | 1 | 9 | 630,636 | 0 |
| `school_separate` | 17 | 1 | 14 | 70,962 | 0 |
| `fed` | 34 | 0 | 0 | 662,715 | 0 |

## What the quality reports found

Census subdivisions to public school authorities: 1 census subdivision (Blood 148A) overlaps no public school authority and 20 are less than 99% covered, among them Improvement District No. 12 Jasper Park, Improvement District No. 13 Elk Island, Blood 148, Stoney 142, 143, 144, Improvement District No. 4 Waterton, Improvement District No. 9 Banff. These are national parks, provincial wilderness areas and First Nation reserves, which are outside provincial school authorities. 162 slivers were dropped (149.8 km2, 498 people) where the census and Alberta Education boundaries trace the same line slightly differently.

## GeoPandas and PostGIS

The same crosswalks built in PostGIS SQL on the bundled Calgary-area sample (`crosswalk postgis --config configs/demo.yaml`), compared row by row with GeoPandas. Weight gaps are absolute; area and population gaps are relative.

| Pair | Rows (both) | Rows in one only | Largest weight gap | Largest area gap | Largest population gap | Agrees within 1e-6 |
|---|---|---|---|---|---|---|
| `csd_to_fsa` | 77 | 0 | 7.6e-14 | 9.2e-14 | 3.5e-12 | yes |
| `csd_to_school_public` | 28 | 0 | 3.3e-16 | 3.8e-15 | 3.0e-16 | yes |
| `da_to_csd` | 2059 | 0 | 4.4e-16 | 2.6e-15 | 3.4e-15 | yes |
| `fsa_to_csd` | 77 | 0 | 7.6e-14 | 3.7e-14 | 3.5e-12 | yes |

## Map

![Alberta census subdivisions shaded by the share of their people in their main FSA](img/alberta_csd_to_fsa.png)

Darker census subdivisions are split across more FSAs, and so depend more on the weighting method. Run `crosswalk map --config configs/alberta.yaml --source csd --target fsa` for the interactive version.

## Limits

- One province, one census year and one small-area population layer.
- The published counts used for scoring have their own differences from the boundaries (the FSA floor above), and eight reserves have no 2021 count at all.
- Only population and private dwellings have published counts on both sides; other indicators may be spread unlike either. See [Methods](methods.md#limits).
