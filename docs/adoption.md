# Using it in your organization

## Who it is for

- **Analysts in ministries, municipalities and agencies** who receive indicators on one geography and report on another: municipal data onto postal areas, postal-code data onto school authorities, census data onto service regions.
- **Researchers and nonprofits** mapping services or outcomes across Alberta communities.
- **GIS teams** who maintain boundary files and want a repeatable, checked crosswalk instead of a one-off overlay.

## Three ways in

1. **Use a published crosswalk.** Download a CSV from `outputs/alberta/crosswalks/` (or the release assets), join it to your data on `source_id`, multiply by `population_weight` and sum by `target_id`. No code needed beyond a spreadsheet pivot.
2. **Build one from your own boundaries** with the command line or a config; see [Your own boundaries](tutorial-own-data.md).
3. **Run it in a pipeline.** `crosswalk build` and `crosswalk qa` exit with non-zero codes when weights fail, so a scheduled job can rebuild crosswalks when boundary files change and stop if something breaks. The PostGIS path fits teams whose boundaries already live in a spatial database.

## Before adopting

- **Vintages.** A crosswalk is valid only between the boundary versions it was built from. Record them, and rebuild when either changes.
- **Weights.** Choose population weights for things people carry; area weights only for things spread by land. Document the choice.
- **Review.** Read the quality report for every crosswalk you publish with; partly covered and split units are where results are least certain.
- **Privacy.** Interpolated small numbers can identify people. Apply your organization's suppression rules to the output, not only the input.
- **Indigenous data.** See [Indigenous data sovereignty and OCAP](data-sovereignty.md).

## Support

Questions and bug reports go to [GitHub issues](https://github.com/delowarcse/alberta-boundary-crosswalk/issues). If you use it, a short note in an issue about your use case helps decide what to add next.
