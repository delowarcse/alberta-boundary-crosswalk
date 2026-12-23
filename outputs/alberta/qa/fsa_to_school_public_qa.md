# Crosswalk quality report: fsa to school_public

Overall: **warn**

- 289 rows linking 154 source units to 42 target units
- 106 source units sit (99% or more) inside one target; 48 are split
- 4,254,908 people allocated

| Check | Status | Detail |
|---|---|---|
| area_weight_sum | pass | Area weights add to 1 for every source unit: largest gap 2.22e-16 |
| population_weight_sum | pass | Population weights add to 1 for every source unit: largest gap 2.22e-16 |
| target_area_share_sum | pass | Area shares add to 1 for every target unit: largest gap 2.22e-16 |
| target_population_share_sum | pass | Population shares add to 1 for every target unit: largest gap 2.22e-16 |
| unmatched_source_units | pass | 0 of 154 source units overlap no target unit |
| partly_covered_source_units | warn | 6 source units have less than 99% of their area covered; their weights are rescaled to the covered part |
| unmatched_target_units | pass | 0 of 42 target units overlap no source unit |
| partly_covered_target_units | pass | 0 target units have less than 99% of their area covered; their weights are rescaled to the covered part |
| slivers | warn | 88 sliver pieces dropped (56.007 km2, 260 people), each under 0.1% of both units |
| area_fallback | pass | 0 source units have no population and use area weights; 0 of them are split across targets |
| layer_fsa | pass | fsa: 154 units, 1 invalid geometries repaired, 0 duplicate-ID rows merged, 0.000 km2 of self-overlap |
| layer_school_public | pass | school_public: 42 units, 1 invalid geometries repaired, 0 duplicate-ID rows merged, 0.000 km2 of self-overlap |

## partly_covered_source_units

- id: T0E, name: nan, coverage: 0.5002
- id: T0L, name: nan, coverage: 0.6077
- id: T7V, name: nan, coverage: 0.7128
- id: T1W, name: nan, coverage: 0.8145
- id: T0K, name: nan, coverage: 0.9312
- id: T7E, name: nan, coverage: 0.9848
