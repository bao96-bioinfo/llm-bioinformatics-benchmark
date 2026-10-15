#!/usr/bin/env python3
"""Download and verify the three public input files used by the notebooks."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import http.client
from pathlib import Path
import sys
import tempfile
import time
import urllib.error
import urllib.request


ROOT = Path(__file__).resolve().parents[1]
DATA_FILES = (
    {
        "name": "GSE103001_RAW.tar",
        "url": "https://ftp.ncbi.nlm.nih.gov/geo/series/GSE103nnn/GSE103001/suppl/GSE103001_RAW.tar",
        "sha256": "420440701f4bbc558e38f472bf141fe6022709eb0d874da650cdfda8dfe460d0",
    },
    {
        "name": "GSE103001_family.soft.txt",
        "url": "https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE103001&targ=all&form=text&view=full",
        "sha256": "ffc8ad5760885c5b72ac44f4b63e9bbd797d217e6db0a82b27b90ec152a65503",
        "bundled_gzip": "artifacts/inputs/GSE103001_family.soft.txt.gz",
    },
    {
        "name": "Homo_sapiens.GRCh37.75.gtf.gz",
        "url": "https://ftp.ensembl.org/pub/release-75/gtf/homo_sapiens/Homo_sapiens.GRCh37.75.gtf.gz",
        "sha256": "770f48d9aecd9bdecdf147fd141c23670b215bccbdbfa459048f45b02581c2ed",
    },
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def save_verified_stream(entry: dict[str, str], stream, destination: Path) -> None:
    """Replace the destination only after the complete input passes SHA256."""
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=destination.parent, prefix=f".{destination.name}.", suffix=".part", delete=False
        ) as temporary:
            temporary_path = Path(temporary.name)
            digest = hashlib.sha256()
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                temporary.write(block)
                digest.update(block)
        if digest.hexdigest() != entry["sha256"]:
            raise ValueError(
                f"SHA256 mismatch for {entry['name']}. The new file was not retained. "
                "Verify the source before updating a hash."
            )
        temporary_path.replace(destination)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def download(entry: dict[str, str], destination: Path, timeout: float) -> None:
    request = urllib.request.Request(
        entry["url"], headers={"User-Agent": "llm-bioinformatics-benchmark/1.0"}
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        save_verified_stream(entry, response, destination)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data" / "wenric_2017")
    parser.add_argument("--verify-only", action="store_true", help="Check local files without network access.")
    parser.add_argument("--replace-invalid", action="store_true", help="Replace an existing file only if a newly downloaded copy passes SHA256.")
    parser.add_argument("--timeout", type=float, default=60, help="Network timeout in seconds (default: 60).")
    parser.add_argument("--attempts", type=int, default=3, help="Attempts per file after transient network errors (default: 3).")
    args = parser.parse_args(argv)
    if args.timeout <= 0:
        parser.error("--timeout must be positive")
    if args.attempts <= 0:
        parser.error("--attempts must be positive")
    directory = args.data_dir.expanduser().resolve()
    if not args.verify_only:
        directory.mkdir(parents=True, exist_ok=True)

    failures = 0
    for entry in DATA_FILES:
        path = directory / entry["name"]
        try:
            if path.exists():
                if sha256_file(path) == entry["sha256"]:
                    print(f"OK       {entry['name']}  SHA256 verified")
                    continue
                if args.verify_only or not args.replace_invalid:
                    print(f"MISMATCH {entry['name']}  (use --replace-invalid to download a verified replacement)", file=sys.stderr)
                    failures += 1
                    continue
            elif args.verify_only:
                print(f"MISSING  {entry['name']}", file=sys.stderr)
                failures += 1
                continue
            snapshot_name = entry.get("bundled_gzip")
            if snapshot_name and (ROOT / snapshot_name).is_file():
                print(f"RESTORE  {entry['name']}  from bundled frozen SOFT snapshot (not a live endpoint)", flush=True)
                with gzip.open(ROOT / snapshot_name, "rb") as snapshot:
                    save_verified_stream(entry, snapshot, path)
                print(f"OK       {entry['name']}  decoded SHA256 verified")
                continue
            print(f"DOWNLOAD {entry['name']}", flush=True)
            for attempt in range(1, args.attempts + 1):
                try:
                    download(entry, path, args.timeout)
                    break
                except (OSError, http.client.HTTPException, urllib.error.URLError):
                    if attempt == args.attempts:
                        raise
                    print(f"RETRY    {entry['name']}  (attempt {attempt + 1}/{args.attempts})", flush=True)
                    time.sleep(min(attempt, 2))
            print(f"OK       {entry['name']}  SHA256 verified")
        except (OSError, EOFError, ValueError, http.client.HTTPException, urllib.error.URLError) as error:
            print(f"ERROR    {entry['name']}: {error}", file=sys.stderr)
            failures += 1
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
