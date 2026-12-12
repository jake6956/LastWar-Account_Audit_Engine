#!/usr/bin/env python3
"""Build a deterministic source archive from one immutable Git tree.

Engineering-only source selection and byte verification shared with the
recovery builder and source validator. Neither index nor untracked files
can redefine the declared commit's inventory.
"""
from __future__ import annotations

import argparse
import hashlib
import subprocess
import zipfile
from pathlib import Path

from release_identity import valid_commit_sha

ROOT = Path(__file__).resolve().parents[1]
ZIP_EPOCH = (1980, 1, 1, 0, 0, 0)


def git(*args: str, root: Path = ROOT) -> bytes:
    return subprocess.run(["git", *args], cwd=root, capture_output=True, check=True).stdout


def git_blob_sha1(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\0".encode("ascii") + data).hexdigest()


def committed_blobs(source_commit: str, *, root: Path = ROOT) -> dict[str, tuple[int, str]]:
    """Return exact path -> (regular-file Git mode, blob SHA) from checked-out C."""
    if not valid_commit_sha(source_commit) or git("rev-parse", "HEAD", root=root).decode().strip() != source_commit:
        raise RuntimeError("source checkout SHA mismatch")
    blobs = {}
    for record in git("ls-tree", "-r", "-z", "--full-tree", source_commit, root=root).split(b"\0"):
        if not record:
            continue
        meta, name = record.split(b"\t", 1)
        mode, kind, sha = meta.decode("ascii").split()
        path = name.decode("utf-8")
        if (any(part in ("", ".", "..", ".git", "__pycache__") for part in path.split("/"))
                or "\\" in path or path.endswith((".pyc", ".pyo")) or path in blobs):
            raise RuntimeError(f"unsafe/duplicate committed source path: {path}")
        if kind != "blob" or mode not in ("100644", "100755") or not valid_commit_sha(sha):
            raise RuntimeError(f"unsupported committed source entry: {path}")
        blobs[path] = (int(mode, 8), sha)
    if not blobs:
        raise RuntimeError("empty committed source tree")
    return dict(sorted(blobs.items()))


def exact_source_bytes(path: str, blobs: dict[str, tuple[int, str]], *, root: Path = ROOT) -> bytes:
    """Read a selected committed path and reject missing, redirected or dirty bytes."""
    if path not in blobs:
        raise RuntimeError(f"source path absent from declared commit: {path}")
    work = root.resolve() / path
    if not work.is_file() or work.resolve() != work or work.is_symlink():
        raise RuntimeError(f"missing/symlink committed source file: {path}")
    body = work.read_bytes()
    if git_blob_sha1(body) != blobs[path][1]:
        raise RuntimeError(f"dirty committed source file: {path}")
    return body


def build(output: Path, source_commit: str, *, root: Path = ROOT) -> None:
    blobs = committed_blobs(source_commit, root=root)
    # Verify the entire payload before opening the output, so a failed source
    # check cannot leave a seemingly complete archive at the target path.
    payload = {path: exact_source_bytes(path, blobs, root=root) for path in blobs}
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path, (mode, _) in blobs.items():
            info = zipfile.ZipInfo(path, ZIP_EPOCH)
            info.create_system = 3
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = mode << 16
            archive.writestr(info, payload[path], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    build(Path(args.output), args.source_commit)
    print(f"PASS: deterministic committed-tree source snapshot for {args.source_commit}")


if __name__ == "__main__":
    main()
