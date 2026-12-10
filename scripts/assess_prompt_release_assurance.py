#!/usr/bin/env python3
"""Review a *bounded* PROMPT_GUIDED release with inherited guest-host evidence.

This is NOT a new host observation or a substitute for byte-perfect GitHub CI.
Returns ELIGIBLE_FOR_RECORDED_RISK_DECISION, HOLD or FAIL; never HOST_PASS.
The authoritative maintainer must separately attest exact-head CI/private mirrors and
record the conditional release decision in the private checkpoint before merging.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from zipfile import ZipFile

BASELINE_SHA = "438e2d5a8c7ec0b933b86f3df81b2d3118321019"
BASELINE_FULL_SHA256 = "c385681095c070cc59a2f818be172f135bb135baaebb2d68dc4e7d3c9678403a"
BASELINE_REPORT_SHA256 = "aab1e0f8603a384f98c357d152e5c4a6a2282ddb5e3e716b40c4ab11fd946c2e"
EXPECTED_VERSION = "2026-12-09.58"

# Stable transport, mutable source trust roots, account/storage contracts and public
# release identity may not change under this limited assurance pathway.
UNCHANGED_TRUST_PATHS = frozenset({
    "infrastructure/cloudflare-worker.js",
    "engine/BOOTSTRAP.txt",
    "releases/LATEST.json", "releases/MIGRATIONS.json",
    "engine/modules/core/operating.txt", "engine/modules/core/accounts.txt",
    "engine/modules/core/persistence.txt", "engine/modules/core/guidance.txt",
    "engine/modules/release/runtime.txt", "engine/modules/release/resolver.txt",
    "engine/modules/release/bootstrap.txt", "engine/modules/adapters/storage.txt",
    "engine/modules/flows/onboarding.txt",
    "schemas/workspace-schema.md",
    "schemas/account-registry.schema.json",
    "contracts/account-registry.md", "contracts/storage-adapter.md",
    "contracts/bootstrap-resolution.md", "contracts/operating-canon.md",
})
ALLOWED_DELTA = frozenset({
    "contracts/automatic-updates.md", "contracts/host-acceptance.md",
    "contracts/release.md", "docs/BETA_TESTING.md", "docs/quick-install.md", "releases/CHANGELOG.md",
    "engine/BOOTSTRAP_FULL.txt", "engine/MANIFEST.json",
    "engine/modules/release/updater.txt", "engine/standalone/01-release-bootstrap.txt",
    "engine/standalone/plan.json", "scripts/assess_host_acceptance.py",
    "scripts/assess_prompt_release_assurance.py", "scripts/validate_release.py",
    "tests/RELEASE_GATES.md", "tests/host_acceptance_gate.py",
    "tests/host_execution_evidence.py", "tests/test_host_acceptance_gate.py",
    "tests/test_host_execution_evidence.py", "tests/test_prompt_release_assurance.py",
})


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def assess(base: dict[str, bytes], candidate: dict[str, bytes], report: bytes,
           *, exact_head_ci_verified: bool, private_exact_head_mirror_verified: bool,
           private_authorized_risk_record: bool) -> dict[str, object]:
    """Return eligibility, not certification. Caller separately authenticates booleans."""
    findings: list[str] = []
    if sha256(report) != BASELINE_REPORT_SHA256:
        findings.append("independent baseline guest-host report digest mismatch")
    if sha256(base.get("engine/BOOTSTRAP_FULL.txt", b"")) != BASELINE_FULL_SHA256:
        findings.append("prior observed host config differs from pinned baseline source")
    # Confirm baseline report and identity, not model-generated claims of installed status.
    report_text = report.decode("utf-8", errors="replace")
    for required in (BASELINE_SHA, BASELINE_FULL_SHA256, "signed-out", "UNVERIFIED", "synthetic"):
        if required.lower() not in report_text.lower():
            findings.append("baseline guest observation missing " + required[:24])
    for path in sorted(UNCHANGED_TRUST_PATHS):
        if path not in base or path not in candidate or base[path] != candidate[path]:
            findings.append("protected transport/trust/account path changed or missing: " + path)
    delta = sorted(path for path in (base.keys() | candidate.keys())
                   if base.get(path) != candidate.get(path))
    disallowed = sorted(set(delta) - ALLOWED_DELTA)
    if disallowed:
        findings.append("delta outside bounded assurance scope: " + ", ".join(disallowed))
    try:
        old_latest = json.loads(base["releases/LATEST.json"])
        new_latest = json.loads(candidate["releases/LATEST.json"])
        old_manifest = json.loads(base["engine/MANIFEST.json"])
        new_manifest = json.loads(candidate["engine/MANIFEST.json"])
        for identity in (old_latest, new_latest, old_manifest, new_manifest):
            if identity.get("engine_version") != EXPECTED_VERSION or identity.get("engine_api_version") != "1.0" or identity.get("schema_version") != "2.3":
                findings.append("release/API/workspace-schema baseline identity conflict")
                break
        if new_manifest.get("sanitized") is not True or new_manifest.get("account_state_included") is not False:
            findings.append("sanitized/account-state flags invalid")
    except (KeyError, TypeError, ValueError, json.JSONDecodeError):
        findings.append("missing or invalid immutable version/manifest metadata")
    if not exact_head_ci_verified:
        findings.append("current exact-head CI not independently verified")
    if not private_exact_head_mirror_verified:
        findings.append("current exact-head private mirror/Actions parity not verified")
    if not private_authorized_risk_record:
        findings.append("no authorized private conditional-risk decision on record")
    return {
        "disposition": "HOLD" if findings else "ELIGIBLE_FOR_RECORDED_RISK_DECISION",
        "host_acceptance": "NOT_CURRENT_HEAD_VERIFIED",
        "installed_runtime": "UNVERIFIED",
        "legacy_prefetch_issue": "OPEN_KNOWN_HOST_BOUNDARY",
        "changed_paths": delta,
        "findings": findings,
    }


def from_zip(path: Path) -> dict[str, bytes]:
    with ZipFile(path) as archive:
        names = archive.namelist()
        if len(set(names)) != len(names) or any(n.startswith("/") or ".." in Path(n).parts for n in names):
            raise ValueError("duplicate/unsafe zip path")
        return {n: archive.read(n) for n in names if not n.endswith("/")}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--prior-source", type=Path, required=True)
    p.add_argument("--candidate-source", type=Path, required=True)
    p.add_argument("--independent-guest-report", type=Path, required=True)
    p.add_argument("--exact-head-ci-verified", action="store_true")
    p.add_argument("--private-mirror-verified", action="store_true")
    p.add_argument("--authorized-private-risk-record", action="store_true")
    args = p.parse_args()
    try:
        result = assess(from_zip(args.prior_source), from_zip(args.candidate_source),
                        args.independent_guest_report.read_bytes(),
                        exact_head_ci_verified=args.exact_head_ci_verified,
                        private_exact_head_mirror_verified=args.private_mirror_verified,
                        private_authorized_risk_record=args.authorized_private_risk_record)
    except (OSError, ValueError) as exc:
        print(json.dumps({"disposition": "FAIL", "error": str(exc)}))
        return 1
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0 if result["disposition"] == "ELIGIBLE_FOR_RECORDED_RISK_DECISION" else 2

if __name__ == "__main__":
    raise SystemExit(main())
