# Alberta boundary crosswalk

Different organizations report on different maps: municipalities by census subdivision, postal-code based services by forward sortation area (FSA), school boards by school authority. To compare an indicator across them, each unit of one map has to be shared out among the units of the other. This tool builds those crosswalks from any two boundary files, weights them by area and by where people live, checks them, and moves data through them.

- **Ready-made for Alberta.** Ten province-wide crosswalks between 2021 census geographies, FSAs, federal electoral districts and school authorities are in [`outputs/alberta/crosswalks/`](https://github.com/delowarcse/alberta-boundary-crosswalk/tree/main/outputs/alberta/crosswalks), with a [data dictionary](data-dictionary.md) and a quality report for each.
- **Works on your own boundaries.** Any two shapefiles, GeoPackages or GeoJSON files, plus an optional small-area population layer.
- **Checked.** Weights add to 1 for every unit (tested), unmatched and partly covered units are listed, slivers are measured, and invalid geometries are repaired and counted.
- **Measured.** Against published 2021 census counts, area weighting moved census division populations to FSAs with a weighted error of 136.7%; population weighting, 1.95%. See [Results](results.md).
- **Two engines.** The same crosswalk built with GeoPandas and with PostGIS SQL, compared in CI.
- **Offline once downloaded.** Only `crosswalk fetch` uses the network.

## Start here

- [Getting started](getting-started.md): install and run the demo in five minutes.
- [Your own boundaries](tutorial-own-data.md): a crosswalk between two files you have.
- [Methods](methods.md): what each weight assumes and where it is wrong.
- [Data sources](data.md): every URL, licence, vintage and CRS.
- [Indigenous data sovereignty and OCAP](data-sovereignty.md).
