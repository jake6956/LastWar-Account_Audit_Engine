#!/usr/bin/env python3
"""Derive engine-only candidate metadata locally; never validate or promote a release.

All outputs are prepared before writing. The explicit --write operates only on
an engineering checkout; a dirty/interrupted checkout must be reconciled before
retrying. Existing module versions, reviewed digests and schema are not changed.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re

from build_bootstrap_full import compile_bootstrap
from release_identity import version_key

ROOT = Path(__file__).resolve().parents[1]
LATEST = "releases/LATEST.json"
MANIFEST = "engine/MANIFEST.json"
PLAN = "engine/standalone/plan.json"
MIGRATIONS = "releases/MIGRATIONS.json"
LOADER = "engine/BOOTSTRAP.txt"
FULL = "engine/BOOTSTRAP_FULL.txt"


def read_json(root: Path, path: str) -> dict:
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate JSON key {key} in {path}")
            result[key] = value
        return result
    return json.loads((root / path).read_text(encoding="utf-8"), object_pairs_hook=unique)


def json_bytes(obj: dict) -> bytes:
    return (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def archive_of(latest: dict) -> dict:
    return {**latest, "installer": latest["preferred_install_instruction"]}


def validate_release_projections(latest: dict, archive: dict, migrations: dict) -> None:
    """Check the derived archive and the uniquely declared predecessor edge."""
    version = latest["engine_version"]
    version_key(version)
    migration = latest["migration"]
    if version_key(migration["from"]) >= version_key(version):
        raise ValueError("migration predecessor must be older than candidate")
    if archive != archive_of(latest):
        raise ValueError("current versioned release manifest differs from LATEST projection")
    edges = [e for e in migrations["edges"] if e.get("to") == version and e.get("from") == migration["from"]]
    if len(edges) != 1:
        raise ValueError("declared predecessor edge is missing or duplicated")
    if migration["type"].startswith("engine_only") and {k: v for k, v in edges[0].items() if k not in {"to", "tests"}} != migration:
        raise ValueError("current engine-only migration edge differs from LATEST")


def plan_release(root: Path, *, predecessor: str, version: str, kind: str,
                 summary: str, tests: list[str]) -> dict[str, bytes]:
    if version_key(version) <= version_key(predecessor):
        raise ValueError("candidate version must be newer than its explicit predecessor")
    if not re.fullmatch(r"engine_only(?:_[a-z0-9]+)*", kind):
        raise ValueError("only engine-only migration types are supported")
    if not summary.strip() or not tests or any(not re.fullmatch(r"test_[a-zA-Z0-9_]+", name) for name in tests) or len(tests) != len(set(tests)):
        raise ValueError("nonempty summary and distinct regression test names required")
    latest, manifest, plan, migrations = [read_json(root, p) for p in (LATEST, MANIFEST, PLAN, MIGRATIONS)]
    identity = (predecessor, latest["engine_api_version"], latest["schema_version"])
    for value in (latest, manifest, plan):
        if tuple(value[k] for k in ("engine_version", "engine_api_version", "schema_version")) != identity:
            raise ValueError("predecessor/API/schema identity mismatch across release inputs")
    for value in (latest, manifest):
        if value.get("channel") != "Production" or value.get("sanitized") is not True or value.get("account_state_included") is not False:
            raise ValueError("candidate inputs must be sanitized Production")
    if (migrations["engine_api_version"], migrations["workspace_schema_current"]) != identity[1:]:
        raise ValueError("migration graph API/schema mismatch")
    validate_release_projections(latest, read_json(root, f"releases/{predecessor}.json"), migrations)
    archive_path = f"releases/{version}.json"
    if (root / archive_path).exists() or any(e.get("to") == version or e.get("from") == version for e in migrations["edges"]):
        raise ValueError("candidate archive or migration identity already exists")
    loader = (root / LOADER).read_text(encoding="utf-8")
    full = (root / FULL).read_text(encoding="utf-8")
    for body in (loader, full):
        if re.findall(r"^engine_version: (\S+)$", body, re.M) != [predecessor] or re.findall(r"^engine_api_version: (\S+)$", body, re.M) != [identity[1]]:
            raise ValueError("loader/fallback predecessor or API mismatch")
    migration = {"from": predecessor, "type": kind, "schema_from": identity[2], "schema_to": identity[2],
                 "local_state_action": "preserve", "requires_user_reonboarding": False,
                 "requires_account_rewrite": False, "notes": summary}
    latest.update(engine_version=version, migration=migration, notes=summary)
    manifest["engine_version"] = plan["engine_version"] = version
    migrations["edges"].append({**migration, "to": version, "tests": tests})
    archive = archive_of(latest)
    validate_release_projections(latest, archive, migrations)
    # The existing compiler validates reviewed manifest/plan digests; do not auto-bless module changes.
    compiled = compile_bootstrap(plan, manifest, root)
    return {LATEST: json_bytes(latest), MANIFEST: json_bytes(manifest), PLAN: json_bytes(plan),
            MIGRATIONS: json_bytes(migrations), archive_path: json_bytes(archive),
            LOADER: loader.replace(f"engine_version: {predecessor}\n", f"engine_version: {version}\n", 1).encode("utf-8"),
            FULL: compiled.encode("utf-8")}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from", dest="predecessor", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--type", dest="kind", required=True)
    parser.add_argument("--summary", required=True)
    parser.add_argument("--test", dest="tests", action="append", required=True)
    parser.add_argument("--write", action="store_true", help="write prepared outputs; default is read-only preview")
    args = parser.parse_args()
    try:
        outputs = plan_release(ROOT, predecessor=args.predecessor, version=args.version,
                               kind=args.kind, summary=args.summary, tests=args.tests)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.exit(1, f"FAIL: release preparation: {exc}\n")
    if args.write:
        for path, data in outputs.items():
            (ROOT / path).write_bytes(data)
    print(f"{'WROTE' if args.write else 'PREVIEW'}: {args.predecessor} -> {args.version}; {len(outputs)} derived files")
    for path, data in outputs.items():
        print(f"  {path}: {len(data)} B")
    print("Candidate metadata only; existing reviews, changelog, tests, mirrors and promotion still required.")


if __name__ == "__main__":
    main()
