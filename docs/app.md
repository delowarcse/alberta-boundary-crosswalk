# Map app

```bash
crosswalk app                                   # bundled Calgary-area sample
crosswalk app --config configs/alberta.yaml     # the province, after crosswalk fetch
```

![The Map tab for census subdivisions to FSAs on the Calgary-area sample](img/app-map.png)

In the sidebar, choose the source units (what your data is reported on) and target units (what you need), and the weights. The app shows:

- **Map**: source units shaded by the share that goes to their main target, so split units stand out, with target outlines on top. Hover a unit for its largest pieces. Below the map, how much switching between area and population weights moves.
- **Crosswalk**: the table, with a download button.
- **Quality report**: the same report as `crosswalk qa`.
- **Move my data**: upload a CSV with one row per source unit, pick the ID and value columns and whether they are counts or rates, and download the result.

The app runs on your machine. Uploaded files are read in memory and not stored; Streamlit's usage statistics are switched off by `crosswalk app`. Map tiles load from OpenStreetMap in your browser.

![The Crosswalk tab, with the download button](img/app-crosswalk.png)

![The Quality report tab](img/app-quality.png)

The screenshots are taken by `scripts/screenshots.py` from the bundled sample.
