#!/usr/bin/env python3
"""Engineering-only exact-commit impact report. Not runtime policy or host proof."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import tempfile
from collections import defaultdict

from validate_policy_registry import audit, PolicyAuditError

ROOT = Path(__file__).resolve().parents[1]
HEX40 = re.compile(r"[0-9a-f]{40}")


def git(root: Path, *args: str) -> bytes:
    return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True).stdout


def materialize(root: Path, commit: str, dest: Path) -> dict:
    """Read only ordinary tracked blobs from an explicit commit, never the checkout."""
    if not HEX40.fullmatch(commit) or git(root, "cat-file", "-t", commit).strip() != b"commit":
        raise ValueError("an exact existing lowercase 40-hex commit is required")
    tree = {}
    for entry in git(root, "ls-tree", "-r", "-z", commit).split(b"\0"):
        if not entry:
            continue
        meta, raw = entry.split(b"\t", 1)
        mode, kind, sha = meta.decode("ascii").split()
        name = raw.decode("utf-8")
        p = PurePosixPath(name)
        if (kind != "blob" or mode not in {"100644", "100755"} or p.is_absolute()
                or not name or any(x in {"", ".", "..", ".git", "__pycache__"} for x in name.split("/"))
                or "\\" in name or name.endswith((".pyc", ".pyo")) or name in tree):
            raise ValueError(f"unsupported or unsafe tracked path: {name}")
        data = git(root, "cat-file", "blob", sha)
        actual = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        if actual != sha:
            raise ValueError(f"blob identity mismatch: {name}")
        out = dest / name
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
        tree[name] = (mode, sha)
    if not tree:
        raise ValueError("empty source tree")
    return tree


def reverse_closure(seeds: set[str], graphs: list[dict[str, list[str]]]) -> set[str]:
    reverse = defaultdict(set)
    for graph in graphs:
        for node, dependencies in graph.items():
            for dep in dependencies:
                reverse[dep].add(node)
    result, pending = set(seeds), list(seeds)
    while pending:
        for node in reverse[pending.pop()]:
            if node not in result:
                result.add(node)
                pending.append(node)
    return result


def read_json(root: Path, path: str) -> dict:
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate JSON key {key} in {path}")
            result[key] = value
        return result
    return json.loads((root / path).read_text(encoding="utf-8"), object_pairs_hook=unique)


def snapshot(root: Path, tree: dict) -> dict:
    registry = read_json(root, "policies/registry.json")
    manifest = read_json(root, "engine/MANIFEST.json")
    plan = read_json(root, "engine/standalone/plan.json")
    report = audit(root, registry)
    modules = {m["module_id"]: m for m in manifest["modules"]}
    controls = {c["id"]: c for c in registry["controls"]}
    deps = {mid: m["dependencies"] for mid, m in modules.items()}
    for mid, ds in deps.items():
        if not isinstance(ds, list) or len(ds) != len(set(ds)) or any(d not in modules for d in ds):
            raise ValueError(f"invalid module dependencies: {mid}")
        if mid in ds:
            raise ValueError(f"self dependency: {mid}")
    # Audit a DAG per snapshot (the old/new union need not be acyclic).
    visiting, done = set(), set()
    def visit(mid):
        if mid in visiting:
            raise ValueError(f"module dependency cycle: {mid}")
        if mid not in done:
            visiting.add(mid)
            for dep in deps[mid]:
                visit(dep)
            visiting.remove(mid)
            done.add(mid)
    for mid in modules:
        visit(mid)
    capsules = {}
    for c in plan["capsules"]:
        if c["path"] in capsules or c["path"] not in tree or not c["owners"] or not set(c["owners"]) <= set(modules):
            raise ValueError("invalid capsule ownership")
        capsules[c["path"]] = set(c["owners"])
    if set().union(*capsules.values()) != set(modules):
        raise ValueError("incomplete capsule ownership")
    owners = {mid: m["path"] for mid, m in modules.items()}
    if len(set(owners.values())) != len(owners):
        raise ValueError("duplicate module source paths")
    for mid, path in owners.items():
        if path not in tree or modules[mid]["integrity"]["digest"] != tree[path][1]:
            raise ValueError(f"module blob mismatch: {mid}")
    if plan["source_module_digests"] != {mid: tree[path][1] for mid, path in owners.items()}:
        raise ValueError("compiler source fingerprints do not match modules")
    bindings = defaultdict(set)
    for cid, c in controls.items():
        for path in [owners[c["owner_module"]], *[p["path"] for p in c["projection_assertions"]], *c["tests"]]:
            if path not in tree:
                raise ValueError(f"untracked policy witness: {path}")
            bindings[path].add(cid)
    return dict(registry=registry, manifest=manifest, plan=plan, modules=modules, controls=controls,
                module_deps=deps, policy_deps={cid: c["depends_on"] for cid, c in controls.items()},
                inverse={mid: set(ids) for mid, ids in report["module_to_policy"].items()},
                bindings=bindings, owners=owners, capsules=capsules, tree=tree)


def compare(old: dict, new: dict) -> dict:
    changed = {p for p in old["tree"].keys() | new["tree"].keys() if old["tree"].get(p) != new["tree"].get(p)}
    controls = set(old["controls"]) | set(new["controls"])
    modules = set(old["modules"]) | set(new["modules"])
    direct_controls = {c for c in controls if old["controls"].get(c) != new["controls"].get(c)}
    direct_modules = {m for m in modules if old["modules"].get(m) != new["modules"].get(m)}
    for m in modules:
        # Applicability can change even if policy JSON was not edited (wildcards).
        direct_controls |= old["inverse"].get(m, set()) ^ new["inverse"].get(m, set())
    registry_metadata_changed = any(old["registry"].get(k) != new["registry"].get(k)
                                    for k in old["registry"].keys() | new["registry"].keys() if k != "controls")
    if registry_metadata_changed:
        direct_controls |= controls
    path_bindings = {}
    for path in sorted(changed):
        bound_controls, bound_modules = set(), set()
        for s in (old, new):
            bound_controls |= s["bindings"].get(path, set())
            bound_modules |= {m for m, p in s["owners"].items() if p == path}
            bound_modules |= s["capsules"].get(path, set())
        direct_controls |= bound_controls
        direct_modules |= bound_modules
        path_bindings[path] = {"change": "added" if path not in old["tree"] else "deleted" if path not in new["tree"] else "modified",
                               "controls": sorted(bound_controls), "modules": sorted(bound_modules)}
    # Map changes in capsule ownership even when the capsule bytes are unchanged.
    for p in old["capsules"].keys() | new["capsules"].keys():
        a, b = old["capsules"].get(p, set()), new["capsules"].get(p, set())
        if a != b:
            direct_modules |= a | b
    for s in (old, new):
        for m in direct_modules:
            direct_controls |= s["inverse"].get(m, set())
    impacted_controls = reverse_closure(direct_controls, [old["policy_deps"], new["policy_deps"]])
    consumers = {m for s in (old, new) for m, cs in s["inverse"].items() if cs & impacted_controls}
    impacted_modules = reverse_closure(direct_modules | consumers, [old["module_deps"], new["module_deps"]])
    # Report reverse coverage for affected modules without asserting every mapped rule changed.
    affected_module_controls = {m: sorted(old["inverse"].get(m, set()) | new["inverse"].get(m, set())) for m in sorted(impacted_modules)}
    evidence = sorted({p for s in (old, new) for p, cs in s["bindings"].items() if cs & impacted_controls})
    capsules = sorted({p for s in (old, new) for p, owners in s["capsules"].items() if owners & impacted_modules})
    return {"changed_paths": path_bindings, "direct_controls": sorted(direct_controls),
            "dependent_controls": sorted(impacted_controls - direct_controls), "direct_modules": sorted(direct_modules),
            "affected_modules": sorted(impacted_modules), "affected_module_controls": affected_module_controls,
            "review_evidence_paths": evidence, "review_capsules": capsules,
            "unbound_changed_paths": [p for p, b in path_bindings.items() if not b["controls"] and not b["modules"]],
            "registry_metadata_changed": registry_metadata_changed,
            "semantic_review": "REQUIRED_FOR_CHANGED_PATHS" if changed else "NO_TRACKED_DIFF",
            "host_compliance": "NOT_ESTABLISHED"}


def report(root: Path, base: str, candidate: str) -> dict:
    with tempfile.TemporaryDirectory(prefix="lwai-impact-") as temp:
        a, b = Path(temp) / "base", Path(temp) / "candidate"
        a.mkdir(); b.mkdir()
        old = snapshot(a, materialize(root, base, a))
        new = snapshot(b, materialize(root, candidate, b))
        return {"base_commit": base, "candidate_commit": candidate, **compare(old, new)}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base", required=True)
    p.add_argument("--candidate", required=True)
    args = p.parse_args()
    try:
        print(json.dumps(report(ROOT, args.base, args.candidate), indent=2, sort_keys=True))
    except (ValueError, OSError, KeyError, TypeError, subprocess.CalledProcessError, PolicyAuditError) as exc:
        raise SystemExit(f"FAIL: policy impact: {exc}") from exc


if __name__ == "__main__":
    main()
