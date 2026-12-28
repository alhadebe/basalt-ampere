# Basalt-Ampere Docker

[![Build and publish](https://github.com/alhadebe/basalt-ampere/actions/workflows/build.yml/badge.svg)](https://github.com/alhadebe/basalt-ampere/actions/workflows/build.yml)

Unofficial Docker packaging of [dunkman/Basalt-Ampere](https://github.com/dunkman/Basalt-Ampere) for Linux amd64 with NVIDIA Ampere **sm_86** GPUs (RTX 3090, 3080, 3070 and compatible RTX A-series cards). This repository contains packaging only; all engine and model development belongs to the upstream project.

## Automatic releases

- Checks the upstream latest **stable** release hourly at minute 17 UTC, as well as on relevant changes to this repository.
- Downloads the exact upstream `linux-x64.tar.gz` release archive (not Windows or the separate sm_80/A100 build), verifies its published SHA-256 digest and installs the upstream locked Python environment. No GPU or CUDA compilation is required for the image build.
- Smoke-tests the binary, Python dependencies and non-root runtime before publishing.
- Publishes `ghcr.io/alhadebe/basalt-ampere:<upstream-tag>` and promotes the current upstream latest release to `:latest`.
- Skips already-published version tags. A manual run with **force** can rebuild a version (e.g. if upstream replaces an asset under the same tag).
- Only promotes an image to `:latest` if that version is still the upstream latest release. Older manual builds do not roll it back.
- Uses GitHub Actions' repository-scoped `GITHUB_TOKEN`; no PAT or registry secret is required for the build.

This is polling, not a webhook. GitHub can delay scheduled runs, and multiple releases between polls may be skipped; you can build an older stable release manually. GitHub can also [disable scheduled workflows after 60 days of repository inactivity](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule); re-enable the workflow from Actions if that happens.

### Manual builds

Go to [Actions → Build and publish Basalt-Ampere](https://github.com/alhadebe/basalt-ampere/actions/workflows/build.yml) and choose **Run workflow**:

- Leave **tag** blank to build the current latest stable release.
- Enter an exact upstream tag, such as `v0.11.0-ampere.4`, to build that stable version.
- Enable **force** to rebuild one that already exists.

The image defaults to NVIDIA CUDA 13.0.2 and the upstream project's pinned uv 0.12.19. If a future upstream release requires a newer runtime or uv, define `BASALT_CUDA_VERSION` or `BASALT_UV_VERSION` as repository Actions variables and force a rebuild. GPU architecture is determined by the upstream sm_86 binary, not a Docker build flag. No model files are included.

**First publication:** GHCR packages in personal accounts start private. After the first successful build, open the package's settings and set its visibility to Public if you want anonymous pulls. Public visibility is irreversible; see [GitHub's package visibility documentation](https://docs.github.com/en/packages/learn-github-packages/configuring-a-packages-access-control-and-visibility). The workflow itself does not change package visibility.

## Run on an RTX 3090

Requires a compatible NVIDIA driver (upstream CUDA 13.0.2 archives require Linux driver 580.95.05 or newer), Docker, and the NVIDIA Container Toolkit.

```bash
docker pull ghcr.io/alhadebe/basalt-ampere:latest
docker run --rm ghcr.io/alhadebe/basalt-ampere:latest --version
docker run --rm --gpus all ghcr.io/alhadebe/basalt-ampere:latest doctor
```

To pin a version:

```bash
docker pull ghcr.io/alhadebe/basalt-ampere:v0.11.0-ampere.4
```

If the package is still private, sign in to GHCR with a token that has package read access before pulling.

### Start a model

Download a Basalt pack, rather than an ordinary GGUF, from the upstream model repositories:

- [Muse Glimmer 1.5](https://huggingface.co/jesdga/Muse-Glimmer-1.5-Basalt)
- [Qwen4-35B-A3B](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt)
- [Qwen3.8-Flash-Next](https://huggingface.co/jesdga/Qwen3.8-Flash-Next-Basalt)
- [Mistral 5 Nano (NemoChonk)](https://huggingface.co/jesdga/Mistral-5-Nano-Basalt)
- [Inkling 2 Mini](https://huggingface.co/jesdga/Inkling-2-Mini-Basalt)

For example, with the Hugging Face CLI installed:

```bash
mkdir -p "$HOME/dockerdata/basalt" "$HOME/dockerdata/models"
hf download jesdga/Muse-Glimmer-1.5-Basalt \
  Muse-Glimmer-1.5-30B-NVFP4.basalt --local-dir "$HOME/dockerdata/models"
```

The image runs as user/group 1000; ensure the model is readable and the data directory is writable by that user. Set an API key in your shell:

```bash
read -rs -p 'Basalt API key: ' BASALT_API_KEY; echo
docker run --rm --name basalt --gpus all \
  -p 127.0.0.1:8080:8080 \
  -v "$HOME/dockerdata/basalt:/data" \
  -v "$HOME/dockerdata/models:/models:ro" \
  ghcr.io/alhadebe/basalt-ampere:latest \
  serve /models/Muse-Glimmer-1.5-30B-NVFP4.basalt \
  --alias muse-glimmer-1.5 --host 0.0.0.0 --port 8080 \
  --api-key "$BASALT_API_KEY" --gpu 0 --max-context 32768 \
  --max-running 1 --kv int8 --spec 16 --vision dynamic
```

Use the OpenAI-compatible endpoint at `http://127.0.0.1:8080/v1`. Check `/health` and its loaded field before a request. An alternative config-file example is in [examples/basalt_config.json](examples/basalt_config.json); copy it to the mounted data directory as `basalt_config.json` and use `serve --config /data/basalt_config.json --host 0.0.0.0 --api-key "$BASALT_API_KEY"` after the image name.

### llama-swap

See [examples/llama-swap.yaml](examples/llama-swap.yaml) for reusable macros and model blocks for Muse Glimmer 1.5, Qwen4-35B-A3B, Qwen3.8-Flash-Next and Mistral 5 Nano (NemoChonk). Merge them into your existing config rather than replacing it. The example uses 32K context and a single slot as conservative RTX 3090 starting settings; increase both the engine context and the advertised capability only after measuring memory use. Pull the image periodically (a local `:latest` tag does not update itself).

The larger Qwen3.8 Flash-Next and NemoChonk packs rely on CPU expert offloading; allow sufficient free system RAM and monitor memory usage. Their examples use the bundled MTP drafters (`--spec 8` and `--spec 4`, respectively). Download the exact packs referenced in those examples:

```bash
hf download jesdga/Qwen3.8-Flash-Next-Basalt Qwen3.8-FN-NVFP4-DQ6_K.basalt --local-dir "$HOME/dockerdata/models"
hf download jesdga/Mistral-5-Nano-Basalt Mistral-5-Nano-Preview-MXFP4.basalt --local-dir "$HOME/dockerdata/models"
```

## Build locally

Fetch the official archive and its metadata (requires `gh`, `curl`, Python and a current Docker BuildKit):

```bash
mkdir -p dist
gh api repos/dunkman/Basalt-Ampere/releases/latest > dist/release.json
python3 scripts/select_release.py dist/release.json > dist/metadata.env
# The selector validates all values before emitting them.
. dist/metadata.env
curl -fsSL --retry 3 "$url" -o dist/basalt.tar.gz
echo "$sha256  dist/basalt.tar.gz" | sha256sum -c -
docker buildx build --load --platform linux/amd64 \
  --build-arg BASALT_VERSION="$tag" --build-arg BASALT_SHA256="$sha256" \
  -t basalt-ampere:local .
docker run --rm basalt-ampere:local --version
```

Run the release selection unit tests with `python3 -m unittest discover -s tests -v`.

## Credits

All engine binaries and supported model architectures come from [Basalt-Ampere](https://github.com/dunkman/Basalt-Ampere), a community fork of [Basalt-Ada](https://github.com/KurrynDev13/Basalt-Ada) and [Basalt](https://github.com/jesdga95/basalt). Upstream licences and third-party notices are retained in the image under `/opt/basalt`. This wrapper is independently maintained and does not claim affiliation with the upstream project.
