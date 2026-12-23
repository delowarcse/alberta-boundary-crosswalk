# Crosswalk quality report: csd to school_public

Overall: **warn**

- 535 rows linking 423 source units to 42 target units
- 370 source units sit (99% or more) inside one target; 52 are split
- 4,254,671 people allocated

| Check | Status | Detail |
|---|---|---|
| area_weight_sum | pass | Area weights add to 1 for every source unit: largest gap 2.22e-16 |
| population_weight_sum | pass | Population weights add to 1 for every source unit: largest gap 2.22e-16 |
| target_area_share_sum | pass | Area shares add to 1 for every target unit: largest gap 2.22e-16 |
| target_population_share_sum | pass | Population shares add to 1 for every target unit: largest gap 1.11e-16 |
| unmatched_source_units | warn | 1 of 423 source units overlap no target unit |
| partly_covered_source_units | warn | 20 source units have less than 99% of their area covered; their weights are rescaled to the covered part |
| unmatched_target_units | pass | 0 of 42 target units overlap no source unit |
| partly_covered_target_units | pass | 0 target units have less than 99% of their area covered; their weights are rescaled to the covered part |
| slivers | warn | 162 sliver pieces dropped (149.797 km2, 498 people), each under 0.1% of both units |
| area_fallback | warn | 16 source units have no population and use area weights; 4 of them are split across targets |
| layer_csd | pass | csd: 423 units, 3 invalid geometries repaired, 0 duplicate-ID rows merged, 0.000 km2 of self-overlap |
| layer_school_public | pass | school_public: 42 units, 1 invalid geometries repaired, 0 duplicate-ID rows merged, 0.000 km2 of self-overlap |

## unmatched_source_units

- id: 4803803, name: Blood 148A

## partly_covered_source_units

- id: 4815037, name: Improvement District No. 12 Jasper Park, coverage: 0.0016
- id: 4810068, name: Improvement District No. 13 Elk Island, coverage: 0.005
- id: 4803802, name: Blood 148, coverage: 0.0061
- id: 4815802, name: Stoney 142, 143, 144, coverage: 0.0165
- id: 4803003, name: Improvement District No. 4 Waterton, coverage: 0.0995
- id: 4815032, name: Improvement District No. 9 Banff, coverage: 0.116
- id: 4814028, name: Improvement District No. 25 Willmore Wilderness, coverage: 0.1525
- id: 4815815, name: Stoney 142B, coverage: 0.1979
- id: 4815013, name: Kananaskis, coverage: 0.3526
- id: 4815045, name: Ranchland No. 66, coverage: 0.5832
- id: 4815027, name: Ghost Lake, coverage: 0.6536
- id: 4803011, name: Pincher Creek No. 9, coverage: 0.7212
- id: 4815033, name: Jasper, coverage: 0.8
- id: 4814003, name: Yellowhead County, coverage: 0.8487
- id: 4815007, name: Crowsnest Pass, coverage: 0.9005
- and 5 more (see the JSON report)

## area_fallback

- 4806804
- 4812806
- 4813830
- 4815802
