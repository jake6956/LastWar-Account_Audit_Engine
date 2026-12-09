#!/usr/bin/env python3
"""Verify source ZIP entries equal one exact Git commit without runner artifacts."""
from __future__ import annotations
import argparse,hashlib,subprocess,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def git(*args):return subprocess.run(["git",*args],cwd=ROOT,check=True,capture_output=True).stdout

def validate(archive: str, expected_commit: str):
    sha=git("rev-parse","HEAD").decode().strip()
    if sha!=expected_commit:raise RuntimeError("source checkout SHA mismatch")
    paths=[x.decode() for x in git("ls-files","-z").split(b"\0") if x]
    with zipfile.ZipFile(archive) as z:
        names=z.namelist()
        if len(names)!=len(set(names)) or sorted(names)!=sorted(paths):
            raise RuntimeError("snapshot does not match tracked Git tree paths")
        for name in names:
            p=Path(name)
            if p.is_absolute() or ".." in p.parts or "__pycache__" in p.parts or name.endswith((".pyc",".pyo")):
                raise RuntimeError(f"unsafe/generated file in source archive: {name}")
            body=z.read(name)
            digest=hashlib.sha1(f"blob {len(body)}\0".encode()+body).hexdigest()
            if git("rev-parse",f"HEAD:{name}").decode().strip()!=digest:
                raise RuntimeError(f"blob SHA mismatch: {name}")
    return len(paths)

def main():
    p=argparse.ArgumentParser();p.add_argument("archive");p.add_argument("--expected-commit",required=True)
    a=p.parse_args();count=validate(a.archive,a.expected_commit)
    print(f"PASS: exact source tree ({count} Git blobs), no generated Python bytecode, at {a.expected_commit}")
if __name__=="__main__":main()
