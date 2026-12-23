# Crosswalk quality report: csd to school_separate

Overall: **warn**

- 232 rows linking 423 source units to 17 target units
- 200 source units sit (99% or more) inside one target; 13 are split
- 3,775,675 people allocated

| Check | Status | Detail |
|---|---|---|
| area_weight_sum | pass | Area weights add to 1 for every source unit: largest gap 1.11e-16 |
| population_weight_sum | pass | Population weights add to 1 for every source unit: largest gap 1.11e-16 |
| target_area_share_sum | pass | Area shares add to 1 for every target unit: largest gap 2.22e-16 |
| target_population_share_sum | pass | Population shares add to 1 for every target unit: largest gap 1.11e-16 |
| unmatched_source_units | warn | 210 of 423 source units overlap no target unit |
| partly_covered_source_units | warn | 105 source units have less than 99% of their area covered; their weights are rescaled to the covered part |
| unmatched_target_units | pass | 0 of 17 target units overlap no source unit |
| partly_covered_target_units | pass | 0 target units have less than 99% of their area covered; their weights are rescaled to the covered part |
| slivers | warn | 40 sliver pieces dropped (16.643 km2, 186 people), each under 0.1% of both units |
| area_fallback | warn | 6 source units have no population and use area weights; 1 of them are split across targets |
| layer_csd | pass | csd: 423 units, 3 invalid geometries repaired, 0 duplicate-ID rows merged, 0.000 km2 of self-overlap |
| layer_school_separate | pass | school_separate: 17 units, 1 invalid geometries repaired, 0 duplicate-ID rows merged, 0.000 km2 of self-overlap |

## unmatched_source_units

- id: 4801009, name: Foremost
- id: 4802002, name: Coutts
- id: 4802004, name: Milk River
- id: 4802006, name: Warner
- id: 4802014, name: Nobleford
- id: 4802016, name: Barons
- id: 4802029, name: Vauxhall
- id: 4803001, name: Cardston County
- id: 4803002, name: Magrath
- id: 4803003, name: Improvement District No. 4 Waterton
- id: 4803004, name: Cardston
- id: 4803006, name: Glenwood
- id: 4803008, name: Hill Spring
- id: 4803016, name: Cowley
- id: 4803018, name: Willow Creek No. 26
- and 195 more (see the JSON report)

## partly_covered_source_units

- id: 4815037, name: Improvement District No. 12 Jasper Park, coverage: 0.0007
- id: 4817095, name: Mackenzie County, coverage: 0.0007
- id: 4815032, name: Improvement District No. 9 Banff, coverage: 0.0011
- id: 4812038, name: Improvement District No. 349, coverage: 0.0016
- id: 4812806, name: Saddle Lake 125, coverage: 0.0022
- id: 4805802, name: Siksika 146, coverage: 0.0027
- id: 4811804, name: Enoch Cree Nation, coverage: 0.0029
- id: 4806804, name: Tsuu T'ina Nation 145, coverage: 0.003
- id: 4812808, name: White Fish Lake 128, coverage: 0.0045
- id: 4817833, name: Sawridge 150H, coverage: 0.0047
- id: 4819826, name: Duncan's 151A, coverage: 0.0056
- id: 4808811, name: Samson 137, coverage: 0.0061
- id: 4812810, name: Cold Lake 149, coverage: 0.0064
- id: 4815802, name: Stoney 142, 143, 144, coverage: 0.0067
- id: 4804004, name: Special Area No. 2, coverage: 0.0068
- and 90 more (see the JSON report)

## area_fallback

- 4815802
