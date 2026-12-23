# Serves the map app with the bundled Calgary-area sample on port 8501:
#   docker build -t crosswalk .
#   docker run --rm -p 8501:8501 crosswalk
# To build crosswalks from your own files, mount a folder and pass a command:
#   docker run --rm --user "$(id -u):$(id -g)" -v "$PWD:/work" -w /work crosswalk \
#     crosswalk build --config my-config.yaml
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    MPLCONFIGDIR=/tmp/matplotlib

WORKDIR /app
# The wheel packages the demo sample and config, so they are copied before
# the install.
COPY pyproject.toml README.md LICENSE CHANGELOG.md ./
COPY src ./src
COPY configs ./configs
COPY data/sample ./data/sample
RUN pip install ".[app,postgis]"

RUN useradd --create-home --uid 1000 crosswalk
USER crosswalk
# Outputs go to the working folder, so it must be one the user can write to.
WORKDIR /home/crosswalk

EXPOSE 8501
# Inside a container the app must listen beyond localhost for -p to reach it.
CMD ["crosswalk", "app", "--address", "0.0.0.0", "--headless"]
