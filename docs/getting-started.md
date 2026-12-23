# Getting started

## Install

Python 3.10 or newer. Once a release is published to PyPI, `pip install alberta-boundary-crosswalk` will work; until then, install from a clone:

```bash
git clone https://github.com/delowarcse/alberta-boundary-crosswalk
cd alberta-boundary-crosswalk
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[app]"
```

GeoPandas installs from wheels on Windows, macOS and Linux; no separate GDAL install is needed.

## Run the demo

```bash
crosswalk demo
```

This uses the bundled sample, Census Division 6 (Calgary, Airdrie, Cochrane, Okotoks, the counties around them and the Tsuu T'ina Nation 145 and Eden Valley 216 reserves), and takes about 10 seconds. It builds six crosswalks into `outputs/demo/`:

- `crosswalks/*.csv`: the crosswalk tables
- `qa/*_qa.md` and `.json`: a quality report for each
- `csd_population_to_fsa.csv`: census subdivision population moved to FSAs by area and by population weights, side by side
- `maps/csd_to_fsa.html` and `.png`: an interactive and a static map

In the sample, only census subdivisions and dissemination areas are whole; FSAs, school authorities and federal districts are clipped at the division edge, so the demo does not score them against published counts.

## Open the app

```bash
crosswalk app
```

Choose a source and target geography, switch between area and population weights, see the map and the quality report, download the crosswalk, or upload a CSV to move your own values. See [Map app](app.md).

## The whole province

```bash
crosswalk fetch                                  # about 4 minutes
crosswalk build --config configs/alberta.yaml    # about 4 minutes
```

The province-wide crosswalks are already committed in `outputs/alberta/crosswalks/`, so you only need this to rebuild them, for example after the school authority boundaries change.

## Docker

```bash
docker build -t crosswalk .
docker run --rm -p 8501:8501 crosswalk
```

opens the app on http://localhost:8501 with the sample. To build crosswalks from files in the current folder:

```bash
docker run --rm --user "$(id -u):$(id -g)" -v "$PWD:/work" -w /work crosswalk \
  crosswalk build --config my-config.yaml
```
