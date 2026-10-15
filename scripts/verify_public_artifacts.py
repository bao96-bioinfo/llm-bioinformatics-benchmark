#!/usr/bin/env python3
"""Verify published artifact bytes without installing scientific packages."""

import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    manifest = json.loads((ROOT / "provenance" / "public_artifacts_sha256.json").read_text())
    failures = []
    for relative, expected in manifest["files"].items():
        path = (ROOT / relative).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file():
            failures.append(relative)
            continue
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for block in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(block)
        if digest.hexdigest() != expected:
            failures.append(relative)
    if failures:
        print("Artifact verification failed:", *failures, sep="\n", file=sys.stderr)
        return 1
    print(f"PASS: {len(manifest['files'])} public artifact files match the release manifest.")
    print("This verifies included public bytes. Historical hashes do not verify omitted private transport files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
