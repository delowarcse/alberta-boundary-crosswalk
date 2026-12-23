# Crosswalk quality report: csd to fed

Overall: **pass**

- 461 rows linking 423 source units to 34 target units
- 406 source units sit (99% or more) inside one target; 17 are split
- 4,262,634 people allocated

| Check | Status | Detail |
|---|---|---|
| area_weight_sum | pass | Area weights add to 1 for every source unit: largest gap 2.22e-16 |
| population_weight_sum | pass | Population weights add to 1 for every source unit: largest gap 1.11e-16 |
| target_area_share_sum | pass | Area shares add to 1 for every target unit: largest gap 2.22e-16 |
| target_population_share_sum | pass | Population shares add to 1 for every target unit: largest gap 1.11e-16 |
| unmatched_source_units | pass | 0 of 423 source units overlap no target unit |
| partly_covered_source_units | pass | 0 source units have less than 99% of their area covered; their weights are rescaled to the covered part |
| unmatched_target_units | pass | 0 of 34 target units overlap no source unit |
| partly_covered_target_units | pass | 0 target units have less than 99% of their area covered; their weights are rescaled to the covered part |
| slivers | pass | 100 sliver pieces dropped (0.342 km2, 1 people), each under 0.1% of both units |
| area_fallback | pass | 17 source units have no population and use area weights; 0 of them are split across targets |
| layer_csd | pass | csd: 423 units, 3 invalid geometries repaired, 0 duplicate-ID rows merged, 0.000 km2 of self-overlap |
| layer_fed | pass | fed: 34 units, 0 invalid geometries repaired, 0 duplicate-ID rows merged, 0.000 km2 of self-overlap |
