#!/usr/bin/env python3
"""Validate upstream metadata and select exactly the sm_86 Linux release."""
import json
import re
import sys

UPSTREAM = "dunkman/Basalt-Ampere"
TAG_RE = re.compile(r"v\d+\.\d+\.\d+(?:-[0-9A-Za-z.]+)?")
DIGEST_RE = re.compile(r"sha256:([0-9a-f]{64})")


def select(release):
    if release.get("draft") is not False or release.get("prerelease") is not False:
        raise ValueError("Only published stable releases are supported")
    tag = release.get("tag_name", "")
    if not isinstance(tag, str) or not TAG_RE.fullmatch(tag) or len(tag) > 128:
        raise ValueError("Unexpected release tag")
    filename = f"basalt-{tag}-linux-x64.tar.gz"
    assets = [a for a in release.get("assets", []) if a.get("name") == filename]
    if len(assets) != 1:
        raise ValueError(f"Expected exactly one {filename} asset; found {len(assets)}")
    asset = assets[0]
    if asset.get("state") != "uploaded" or not isinstance(asset.get("size"), int) or asset["size"] <= 0:
        raise ValueError("The Linux asset is not fully uploaded")
    digest = DIGEST_RE.fullmatch(asset.get("digest") or "")
    if not digest:
        raise ValueError("Release asset is missing a valid SHA-256 digest")
    url = f"https://github.com/{UPSTREAM}/releases/download/{tag}/{filename}"
    if asset.get("browser_download_url") != url:
        raise ValueError("Unexpected release download URL")
    return {"tag": tag, "url": url, "sha256": digest.group(1)}


def main():
    try:
        with open(sys.argv[1], encoding="utf-8") as source:
            result = select(json.load(source))
        for key, value in result.items():
            print(f"{key}={value}")
    except (OSError, IndexError, TypeError, ValueError) as exc:
        sys.exit(f"Release verification failed: {exc}")


if __name__ == "__main__":
    main()
