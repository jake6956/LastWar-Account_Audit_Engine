#!/usr/bin/env python3
"""Fail-closed, source-bound audit of LWAI's shadow policy/control registry.

This is NOT a policy interpreter and cannot grant runtime/maintainer authority.
No third-party dependencies; canonical normative text stays in existing module owners.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path
from generate_policy_parameters import load_parameter, project, PolicyParameterError

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = "policies/registry.json"
CONTROL_FIELDS = {
    "id", "type", "severity", "owner_module", "applies_to", "depends_on",
    "owner_assertions", "projection_assertions", "tests",
}
POLICY_ID = re.compile(r"[a-z][a-z0-9_-]*(?:\.[a-z][a-z0-9_-]*)+")
PUBLIC_MODULE = re.compile(r"(?:core|release|domain|flow|adapters)\.[a-z0-9-]+")


class PolicyAuditError(ValueError):
    pass


def require(condition: bool, detail: str) -> None:
    if not condition:
        raise PolicyAuditError(detail)


def safe_path(root: Path, rel: str) -> Path:
    require(isinstance(rel, str) and bool(rel) and not rel.startswith("/"), "invalid relative path")
    p = Path(rel)
    require(not any(part in (".", "..") for part in p.parts), f"unsafe path {rel}")
    full = (root / p).resolve()
    require(full.is_relative_to(root.resolve()) and full.is_file(), f"missing/outside public source {rel}")
    return full


def expand_selectors(selectors: list[str], module_ids: set[str]) -> set[str]:
    require(isinstance(selectors, list) and bool(selectors), "empty policy applicability")
    require(len(selectors) == len(set(selectors)), "duplicate policy selectors")
    expanded: set[str] = set()
    for selector in selectors:
        require(isinstance(selector, str), "non-string policy selector")
        if selector == "*":
            matches = module_ids
        elif selector.endswith(".*") and selector[:-2] in {"core", "release", "domain", "flow", "adapters"}:
            prefix = selector[:-1]
            matches = {item for item in module_ids if item.startswith(prefix)}
        else:
            require(bool(PUBLIC_MODULE.fullmatch(selector)), f"invalid module selector {selector}")
            matches = {selector} if selector in module_ids else set()
        require(bool(matches), f"unresolved module selector {selector}")
        expanded.update(matches)
    return expanded


def audit(root: Path = ROOT, registry: dict | None = None) -> dict:
    root = Path(root)
    if registry is None:
        registry = json.loads(safe_path(root, REGISTRY).read_text(encoding="utf-8"))
    require(isinstance(registry, dict), "registry must be an object")
    require(registry.get("schema_version") == "0.1", "unreviewed policy schema version")
    require(registry.get("lifecycle") == "shadow", "policy registry may not self-promote from shadow")
    require(registry.get("authority") == "existing_module_owners", "policy registry may not replace module authority")
    require(isinstance(registry.get("trust_boundary"), list) and len(registry["trust_boundary"]) >= 4, "missing trust boundaries")
    controls = registry.get("controls")
    require(isinstance(controls, list) and bool(controls), "missing policy controls")

    manifest = json.loads(safe_path(root, "engine/MANIFEST.json").read_text(encoding="utf-8"))
    entries = manifest.get("modules") or []
    modules = {item["module_id"]: item for item in entries}
    require(len(modules) == len(entries), "manifest contains duplicate module identities")
    module_ids = set(modules)
    require(bool(module_ids), "empty module manifest")

    owner_map: dict[str, str] = {}
    policy_dep: dict[str, list[str]] = {}
    inverse: dict[str, set[str]] = defaultdict(set)
    global_controls: set[str] = set()
    for policy in controls:
        require(isinstance(policy, dict) and set(policy) == CONTROL_FIELDS, "policy control fields mismatch")
        cid = policy["id"]
        require(isinstance(cid, str) and bool(POLICY_ID.fullmatch(cid)), f"invalid control ID {cid}")
        require(cid not in owner_map, f"duplicate policy ID {cid}")
        require(policy["type"] in {"invariant", "parameterized_invariant"}, f"unknown type {cid}")
        require(policy["severity"] in {"critical", "high"}, f"unknown severity {cid}")
        owner = policy["owner_module"]
        require(owner in modules, f"owner of {cid} not in public manifest")
        require(modules[owner].get("required") is True, f"owner of cross-cutting {cid} not mandatory")
        require(modules[owner].get("load_class") == "mandatory_core", f"owner of {cid} is not mandatory core")
        owner_map[cid] = owner
        selected = expand_selectors(policy["applies_to"], module_ids)
        require(owner in selected, f"owner {owner} omitted from applicability {cid}")
        if "*" in policy["applies_to"]:
            global_controls.add(cid)
        for module_id in selected:
            inverse[module_id].add(cid)
        deps = policy["depends_on"]
        require(isinstance(deps, list) and len(deps) == len(set(deps)), f"invalid/duplicate policy dependencies {cid}")
        policy_dep[cid] = deps

        owner_source = safe_path(root, modules[owner]["path"]).read_text(encoding="utf-8")
        anchors = policy["owner_assertions"]
        require(isinstance(anchors, list) and len(anchors) >= 2 and len(anchors) == len(set(anchors)), f"missing/duplicate owner anchors {cid}")
        for anchor in anchors:
            require(isinstance(anchor, str) and len(anchor) >= 8 and anchor in owner_source, f"missing owner assertion {cid}: {anchor}")
        projections = policy["projection_assertions"]
        require(isinstance(projections, list) and bool(projections), f"no policy projection evidence {cid}")
        seen_projection_paths: set[str] = set()
        for pr in projections:
            require(isinstance(pr, dict) and set(pr) == {"path", "contains"}, f"invalid projection shape {cid}")
            path, literal = pr["path"], pr["contains"]
            require(path not in seen_projection_paths, f"duplicate projection path {cid}: {path}")
            seen_projection_paths.add(path)
            require(isinstance(literal, str) and len(literal) >= 3, f"empty projection assertion {cid}")
            require(literal in safe_path(root, path).read_text(encoding="utf-8"), f"projection drift {cid}: {path}: {literal}")
        tests = policy["tests"]
        require(isinstance(tests, list) and bool(tests) and len(tests) == len(set(tests)), f"missing/duplicate tests {cid}")
        for path in tests:
            require(path.startswith("tests/test_") and path.endswith(".py"), f"invalid test reference {cid}: {path}")
            safe_path(root, path)

    for cid, deps in policy_dep.items():
        for dep in deps:
            require(dep in owner_map and dep != cid, f"unknown/self policy dependency {cid} -> {dep}")
    visited: set[str] = set()
    visiting: set[str] = set()
    def visit(node: str) -> None:
        require(node not in visiting, f"policy dependency cycle at {node}")
        if node in visited:
            return
        visiting.add(node)
        for dep in policy_dep[node]:
            visit(dep)
        visiting.remove(node)
        visited.add(node)
    for cid in policy_dep:
        visit(cid)

    for mid, policies in inverse.items():
        require(bool(policies), f"module has no policy coverage: {mid}")
        require(any(cid not in global_controls for cid in policies), f"module has only blanket controls: {mid}")
    require(set(inverse) == module_ids, f"uncovered modules: {sorted(module_ids - set(inverse))}")
    # Cross-check parameter ownership and generated projections against the
    # already-owned release.freshness contract. The shadow registry cannot
    # independently grant a new value or interpret policy at runtime.
    parameter = load_parameter(root)
    require(owner_map.get("release.freshness") == "release.updater", "freshness owner mismatch")
    require(next(x for x in controls if x["id"] == "release.freshness")["type"] == "parameterized_invariant",
            "freshness must remain a parameterized invariant")
    projection_report = project(root)
    require(projection_report["canonical_minutes"] == parameter, "generated parameter identity mismatch")
    # Shadow-only: no executable options/permission escalation are accepted.
    require(not any("value" in policy or "override" in policy or "enforce" in policy for policy in controls), "policy registry cannot be an override interpreter")

    return {
        "lifecycle": "shadow",
        "modules": len(module_ids),
        "controls": len(controls),
        "parameter_projections": projection_report["projection_count"],
        "consequential_freshness_minutes": parameter,
        "owner_to_policy": {k: sorted(cid for cid, owner in owner_map.items() if owner == k) for k in sorted(set(owner_map.values()))},
        "module_to_policy": {mid: sorted(inverse[mid]) for mid in sorted(module_ids)},
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true", help="show auditable bidirectional coverage")
    args = parser.parse_args()
    try:
        report = audit()
    except (PolicyAuditError, PolicyParameterError, ValueError, OSError) as exc:
        raise SystemExit(f"FAIL: policy registry: {exc}") from exc
    if args.json:
        print(json.dumps(report, sort_keys=True, indent=2))
    else:
        print(f"PASS: policy registry shadow audit: {report['controls']} controls / {report['modules']} modules; owner/consumer/graph/projection/test checks green")


if __name__ == "__main__":
    main()
