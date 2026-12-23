# Crosswalk quality report: da to school_public

Overall: **warn**

- 6679 rows linking 6203 source units to 42 target units
- 5999 source units sit (99% or more) inside one target; 200 are split
- 4,255,074 people allocated

| Check | Status | Detail |
|---|---|---|
| area_weight_sum | pass | Area weights add to 1 for every source unit: largest gap 2.22e-16 |
| population_weight_sum | pass | Population weights add to 1 for every source unit: largest gap 2.22e-16 |
| target_area_share_sum | pass | Area shares add to 1 for every target unit: largest gap 2.22e-16 |
| target_population_share_sum | pass | Population shares add to 1 for every target unit: largest gap 1.11e-16 |
| unmatched_source_units | warn | 4 of 6203 source units overlap no target unit |
| partly_covered_source_units | warn | 51 source units have less than 99% of their area covered; their weights are rescaled to the covered part |
| unmatched_target_units | pass | 0 of 42 target units overlap no source unit |
| partly_covered_target_units | pass | 0 target units have less than 99% of their area covered; their weights are rescaled to the covered part |
| slivers | warn | 343 sliver pieces dropped (57.055 km2, 95 people), each under 0.1% of both units |
| area_fallback | warn | 104 source units have no population and use area weights; 15 of them are split across targets |
| layer_da | pass | da: 6203 units, 10 invalid geometries repaired, 0 duplicate-ID rows merged, 0.000 km2 of self-overlap |
| layer_school_public | pass | school_public: 42 units, 1 invalid geometries repaired, 0 duplicate-ID rows merged, 0.000 km2 of self-overlap |

## unmatched_source_units

- id: 48030117, name: nan
- id: 48030118, name: nan
- id: 48030123, name: nan
- id: 48030171, name: nan

## partly_covered_source_units

- id: 48150087, name: nan, coverage: 0.0016
- id: 48030124, name: nan, coverage: 0.0021
- id: 48100200, name: nan, coverage: 0.005
- id: 48030116, name: nan, coverage: 0.0065
- id: 48030141, name: nan, coverage: 0.0068
- id: 48030122, name: nan, coverage: 0.0078
- id: 48150119, name: nan, coverage: 0.0078
- id: 48150120, name: nan, coverage: 0.0086
- id: 48030119, name: nan, coverage: 0.0095
- id: 48150117, name: nan, coverage: 0.0173
- id: 48150116, name: nan, coverage: 0.0242
- id: 48150126, name: nan, coverage: 0.0246
- id: 48030144, name: nan, coverage: 0.0354
- id: 48150124, name: nan, coverage: 0.072
- id: 48030170, name: nan, coverage: 0.0995
- and 36 more (see the JSON report)

## area_fallback

- 48030143
- 48062395
- 48062444
- 48062445
- 48062446
- 48062477
- 48062479
- 48062793
- 48100309
- 48112754
- 48120241
- 48130337
- 48150119
- 48150120
- 48160264
