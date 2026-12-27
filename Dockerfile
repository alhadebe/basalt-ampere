# syntax=docker/dockerfile:1
ARG CUDA_VERSION=13.0.2
ARG UV_VERSION=0.12.19
FROM ghcr.io/astral-sh/uv:${UV_VERSION} AS uv
FROM nvidia/cuda:${CUDA_VERSION}-runtime-ubuntu24.04

ARG BASALT_VERSION
ARG BASALT_SHA256
ARG SOURCE_URL=https://github.com/alhadebe/basalt-ampere
LABEL org.opencontainers.image.source="${SOURCE_URL}" \
      org.opencontainers.image.title="Basalt-Ampere" \
      org.opencontainers.image.description="Basalt-Ampere for NVIDIA sm_86 GPUs, packaged from the upstream Linux release" \
      org.opencontainers.image.version="${BASALT_VERSION}" \
      org.opencontainers.image.url="https://github.com/dunkman/Basalt-Ampere/releases/tag/${BASALT_VERSION}" \
      io.github.alhadebe.basalt.archive.sha256="${BASALT_SHA256}"

RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates python3 libstdc++6 libavcodec60 libavformat60 libavutil58 libswscale7 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /opt/basalt
# BuildKit mounts the verified archive without embedding the compressed copy
# in an additional final-image layer.
RUN --mount=type=bind,source=dist/basalt.tar.gz,target=/tmp/basalt.tar.gz,ro \
    test -n "$BASALT_VERSION" && test -n "$BASALT_SHA256" \
    && echo "$BASALT_SHA256  /tmp/basalt.tar.gz" | sha256sum -c - \
    && tar --extract --gzip --file=/tmp/basalt.tar.gz --strip-components=1 --no-same-owner \
    && test -x bin/basalt && test -x bin/basalt-bench \
    && test -f pyproject.toml && test -f uv.lock && test -f LICENSE

# Match upstream's locked environment; do not download a second Python.
# uv is a build-time tool, not stored in the image.
RUN --mount=type=bind,from=uv,source=/uv,target=/usr/local/bin/uv,ro \
    UV_PYTHON_DOWNLOADS=never UV_PYTHON_PREFERENCE=only-system \
    /usr/local/bin/uv sync --locked --no-dev --no-cache --python /usr/bin/python3 \
    && /opt/basalt/.venv/bin/python -c "import numpy, jinja2, regex, yaml, PIL, pypdf, psutil"

# Same UID/GID and runtime layout as the upstream Dockerfile.
RUN if getent passwd ubuntu >/dev/null; then userdel ubuntu && rm -rf /home/ubuntu; fi \
    && if getent group ubuntu >/dev/null; then groupdel ubuntu; fi \
    && groupadd --gid 1000 basalt \
    && useradd --uid 1000 --gid basalt --home-dir /data --no-create-home --shell /usr/sbin/nologin basalt \
    && mkdir -p /data /models && chown basalt:basalt /data

ENV HOME=/data \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH=/opt/basalt/bin:$PATH

USER 1000:1000
EXPOSE 8080

# Explicit commands work too: --version, doctor, serve PACK, etc.
ENTRYPOINT ["basalt"]
CMD ["serve", "--config", "/data/basalt_config.json", "--host", "0.0.0.0"]
