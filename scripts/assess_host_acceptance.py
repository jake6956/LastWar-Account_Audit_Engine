#!/usr/bin/env python3
"""Assess independently gathered LWAI host proof; this is a diagnostic, not a promotion gate.

Exit 0=PASS, 2=HOLD, 1=FAIL/invalid. Never treats the source report itself as an
independent witness. No network, no private provider calls, no GitHub mutations.
"""
from __future__ import annotations

import argparse
from dataclasses import fields
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from host_acceptance_gate import HostAcceptancePacket, assess_host_acceptance  # noqa: E402


def unique_evidence_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate evidence key {key}")
        result[key] = value
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path, help="privately stored externally observed evidence JSON")
    parser.add_argument("--expected-commit", required=True, help="release candidate GitHub SHA")
    parser.add_argument("--expected-sha256", required=True, help="verified full source bytes SHA-256")
    args = parser.parse_args()
    try:
        payload = json.loads(args.packet.read_text(encoding="utf-8"), object_pairs_hook=unique_evidence_keys)
        if not isinstance(payload, dict):
            raise ValueError("packet root must be object")
        keys = {f.name for f in fields(HostAcceptancePacket)}
        unexpected = sorted(set(payload) - keys)
        if unexpected:
            raise ValueError("unexpected fields: " + ", ".join(unexpected))
        if payload.get("expected_commit_sha") != args.expected_commit:
            raise ValueError("packet expected SHA disagrees with diagnostic target")
        if payload.get("expected_source_sha256") != args.expected_sha256:
            raise ValueError("packet expected source digest disagrees with diagnostic target")
        decision = assess_host_acceptance(HostAcceptancePacket(**payload))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(json.dumps({"disposition": "FAIL", "reason": f"invalid or missing evidence: {exc}"}, sort_keys=True))
        return 1
    print(json.dumps({
        "disposition": decision.disposition,
        "reasons": decision.reasons,
        "runtime_activation": decision.runtime_activation_status,
        "installed_runtime": decision.installed_runtime_status,
    }, sort_keys=True))
    return {"PASS": 0, "HOLD": 2, "FAIL": 1}[decision.disposition]


if __name__ == "__main__":
    sys.exit(main())
