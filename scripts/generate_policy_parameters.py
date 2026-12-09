#!/usr/bin/env python3
"""Deterministic build-time policy-parameter projections; never a runtime authority.

A single reviewed numeric value is rendered into existing owner, capsule,
contract, documentation and independent Python reference models. The generator
fails closed if a source anchor is missing, ambiguous or has an unknown token.

This intentionally does NOT grant policy overrides or change trust/host authority.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from decimal import Decimal
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SPEC_PATH = "policies/parameters.json"
_WORDS = {0: "zero", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five",
          6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten",
          11: "eleven", 12: "twelve", 13: "thirteen", 14: "fourteen",
          15: "fifteen", 16: "sixteen", 17: "seventeen", 18: "eighteen",
          19: "nineteen", 20: "twenty", 21: "twenty-one", 22: "twenty-two",
          23: "twenty-three", 24: "twenty-four"}


class PolicyParameterError(ValueError):
    pass


@dataclass(frozen=True)
class Projection:
    path: str
    left: str
    right: str
    style: str
    token_pattern: str


# Anchors deliberately span surrounding semantics, not just a number. No
# historical changelog or design RFC entry is generated: those are records.
PROJECTIONS = (
    Projection("engine/modules/release/updater.txt",
               "4. consequential work in a long-lived runtime when >=",
               " since the last successful live check.", "compact", r"\d+(?:\.\d+)?h"),
    Projection("engine/standalone/01-release-bootstrap.txt",
               "before consequential work after >=",
               " since the last successful live check; not every trivial message.", "compact", r"\d+(?:\.\d+)?h"),
    Projection("engine/modules/core/persistence.txt",
               "a consequential preflight repeats the check when at least ",
               " have elapsed since the last successful canonical check.", "digit_words", r"\d+ (?:hours?|minutes?)"),
    Projection("engine/modules/core/persistence.txt",
               "Apply the engine freshness preflight above when its ",
               " TTL has expired.", "hyphenated", r"\d+(?:\.\d+)?-(?:hour|minute)"),
    Projection("contracts/automatic-updates.md",
               "if at least ",
               " have elapsed since the last successful canonical check.", "words", r"[a-z0-9-]+ (?:hours?|minutes?)"),
    Projection("docs/deployment.md",
               "- before consequential work after ",
               " since the last successful canonical check in a long-running runtime.", "words", r"[a-z0-9-]+ (?:hours?|minutes?)"),
    Projection("tests/update_controller.py",
               "ENGINE_FRESHNESS_TTL_HOURS = ", "\n", "numeric_hours", r"\d+(?:\.\d+)?"),
    Projection("tests/reference_runtime.py",
               "ENGINE_FRESHNESS_TTL_HOURS = ", "\n", "numeric_hours", r"\d+(?:\.\d+)?"),
    Projection("tests/reference_runtime.py",
               '"""Check canonical GitHub on every runtime startup and every ',
               ' in long-lived runtimes."""', "words", r"[a-z0-9-]+ (?:hours?|minutes?)"),
)


def load_parameter(root: Path = ROOT, override: dict | None = None) -> int:
    if override is None:
        override = json.loads((root / SPEC_PATH).read_text(encoding="utf-8"))
    if not isinstance(override, dict) or set(override) != {"schema_version", "lifecycle", "authority", "parameters"}:
        raise PolicyParameterError("invalid parameter manifest shape")
    if override["schema_version"] != "1.0" or override["lifecycle"] != "build_time_only":
        raise PolicyParameterError("unapproved parameter schema/lifecycle")
    if override["authority"] != "mandatory_module_owner_with_compile_time_projections":
        raise PolicyParameterError("policy manifest cannot grant runtime authority")
    entries = override["parameters"]
    if not isinstance(entries, list) or len(entries) != 1:
        raise PolicyParameterError("unreviewed parameter registry inventory")
    entry = entries[0]
    keys = {"id", "owner_control", "owner_module", "value_minutes", "min_minutes", "max_minutes",
            "step_minutes", "scope", "startup_check", "force_refresh", "background_execution", "notes"}
    if not isinstance(entry, dict) or set(entry) != keys:
        raise PolicyParameterError("unknown or missing parameter field")
    expected = {"id": "release.consequential_freshness_minutes", "owner_control": "release.freshness",
                "owner_module": "release.updater", "min_minutes": 15, "max_minutes": 1440,
                "step_minutes": 15, "scope": "long_lived_consequential_work_only",
                "startup_check": "always_with_live_capability", "force_refresh": "always_with_live_capability",
                "background_execution": False}
    if any(type(entry[k]) is not type(v) or entry[k] != v for k, v in expected.items()):
        raise PolicyParameterError("parameter scope, ownership or safety envelope changed")
    minutes = entry["value_minutes"]
    if type(minutes) is not int or minutes < 15 or minutes > 1440 or minutes % 15:
        raise PolicyParameterError("invalid consequential check freshness in minutes")
    if not isinstance(entry["notes"], str) or len(entry["notes"]) < 15:
        raise PolicyParameterError("missing change-control note")
    return minutes


def render_value(minutes: int, style: str) -> str:
    if type(minutes) is not int or minutes <= 0:
        raise PolicyParameterError("invalid duration")
    hour_count = Decimal(minutes) / Decimal(60)
    hours = format(hour_count.normalize(), "f")
    if style == "numeric_hours":
        return hours
    if style == "compact":
        return hours + "h"
    if minutes % 60 == 0:
        h = minutes // 60
        digit = str(h)
        words = _WORDS.get(h, digit)
        unit = "hour" if h == 1 else "hours"
        singular = "hour"
    else:
        digit = str(minutes)
        words = _WORDS.get(minutes, digit)
        unit = "minute" if minutes == 1 else "minutes"
        singular = "minute"
    if style == "digit_words":
        return f"{digit} {unit}"
    if style == "words":
        return f"{words} {unit}"
    if style == "hyphenated":
        return f"{digit}-{singular}"
    raise PolicyParameterError("unsupported parameter projection style")


def replace_projection(source: str, projection: Projection, minutes: int) -> tuple[str, bool]:
    if source.count(projection.left) != 1:
        raise PolicyParameterError(f"missing/ambiguous left anchor: {projection.path}: {projection.left}")
    start = source.index(projection.left) + len(projection.left)
    finish = source.find(projection.right, start)
    if finish < 0:
        raise PolicyParameterError(f"missing/ambiguous right anchor: {projection.path}: {projection.right}")
    previous = source[start:finish]
    if not re.fullmatch(projection.token_pattern, previous):
        raise PolicyParameterError(f"unexpected existing value token in {projection.path}: {previous!r}")
    expected = render_value(minutes, projection.style)
    return source[:start] + expected + source[finish:], previous != expected


def project(root: Path = ROOT, *, write: bool = False, minutes: int | None = None) -> dict:
    root = Path(root)
    minutes = load_parameter(root) if minutes is None else minutes
    by_path: dict[str, list[Projection]] = {}
    for item in PROJECTIONS:
        by_path.setdefault(item.path, []).append(item)
    # Phase one: validate every anchor and calculate every output before any
    # file is modified. A late drift/collision must never partially project.
    staged: dict[str, str] = {}
    changed: list[str] = []
    for rel, items in by_path.items():
        path = (root / rel).resolve()
        if not path.is_relative_to(root.resolve()) or not path.is_file():
            raise PolicyParameterError(f"missing/outside policy projection: {rel}")
        old = path.read_text(encoding="utf-8")
        out = old
        for item in items:
            out, _ = replace_projection(out, item, minutes)
        if out != old:
            changed.append(rel)
            staged[rel] = out
    if changed and not write:
        raise PolicyParameterError("generated policy projections out of sync: " + ", ".join(changed))
    # The Git commit is the atomic deployment boundary. Never generate or
    # mutate files at runtime, and require --check before committing changes.
    if write:
        for rel, out in staged.items():
            (root / rel).write_text(out, encoding="utf-8")
    return {"canonical_minutes": minutes, "projected_files": len(by_path),
            "projection_count": len(PROJECTIONS), "changed": changed}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_mutually_exclusive_group(required=True)
    commands.add_argument("--check", action="store_true")
    commands.add_argument("--write", action="store_true")
    args = parser.parse_args()
    try:
        report = project(write=args.write)
    except (PolicyParameterError, ValueError, OSError) as e:
        raise SystemExit(f"FAIL: policy parameter projections: {e}") from e
    print(f"PASS: policy parameter projections {report['projection_count']} across "
          f"{report['projected_files']} files (value={report['canonical_minutes']} minutes; changed={report['changed']})")


if __name__ == "__main__":
    main()
