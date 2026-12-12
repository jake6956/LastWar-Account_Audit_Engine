#!/usr/bin/env python3
"""Verify source ZIP inventory, bytes and modes against one exact Git commit."""
from __future__ import annotations

import argparse
from pathlib import Path
import zipfile

from build_source_snapshot import ROOT, committed_blobs, git_blob_sha1


def validate(archive: str, expected_commit: str, *, root: Path = ROOT) -> int:
    blobs = committed_blobs(expected_commit, root=root)
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        if len(names) != len(set(names)) or set(names) != set(blobs):
            raise RuntimeError("snapshot does not match committed Git tree paths")
        for info in z.infolist():
            mode, digest = blobs[info.filename]
            if info.create_system != 3 or info.external_attr >> 16 != mode:
                raise RuntimeError(f"source mode mismatch: {info.filename}")
            if git_blob_sha1(z.read(info)) != digest:
                raise RuntimeError(f"blob SHA mismatch: {info.filename}")
    return len(blobs)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("archive")
    parser.add_argument("--expected-commit", required=True)
    args = parser.parse_args()
    count = validate(args.archive, args.expected_commit)
    print(f"PASS: exact committed source tree ({count} Git blobs), no generated Python bytecode, at {args.expected_commit}")


if __name__ == "__main__":
    main()
