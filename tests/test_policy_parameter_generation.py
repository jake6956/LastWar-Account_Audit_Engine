"""Build-time parameter projections must be total, reversible, and fail closed."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from generate_policy_parameters import (  # noqa: E402
    PROJECTIONS, SPEC_PATH, PolicyParameterError, load_parameter,
    project, render_value,
)


class PolicyParameterGenerationTests(unittest.TestCase):
    def setUp(self):
        self.source_spec = json.loads((ROOT / SPEC_PATH).read_text(encoding="utf-8"))

    def test_exact_baseline_and_checked_projection_coverage(self):
        self.assertEqual(load_parameter(ROOT), 360)  # A deliberate change-control tripwire.
        report = project(ROOT)
        self.assertEqual(report["projection_count"], 7)
        self.assertEqual(report["projected_files"], 6)
        self.assertEqual(report["changed"], [])
        self.assertEqual(len({(p.path, p.left) for p in PROJECTIONS}), 7)

    def test_duration_styles_are_deterministic_and_handle_partial_hours(self):
        self.assertEqual(render_value(360, "numeric_hours"), "6")
        self.assertEqual(render_value(30, "numeric_hours"), "0.5")
        self.assertEqual(render_value(30, "compact"), "0.5h")
        self.assertEqual(render_value(30, "words"), "30 minutes")
        self.assertEqual(render_value(360, "words"), "six hours")
        self.assertEqual(render_value(90, "numeric_hours"), "1.5")

    def test_unapproved_inputs_and_privilege_escalation_fail_closed(self):
        for v in (14, 0, 1441, 17, True, 360.0, "360"):
            with self.subTest(value=v):
                bad = copy.deepcopy(self.source_spec)
                bad["parameters"][0]["value_minutes"] = v
                with self.assertRaises(PolicyParameterError):
                    load_parameter(ROOT, bad)
        for fld, val in (("background_execution", True), ("owner_module", "core.operating"),
                         ("startup_check", "if_expired"), ("scope", "all_messages")):
            with self.subTest(field=fld):
                bad = copy.deepcopy(self.source_spec)
                bad["parameters"][0][fld] = val
                with self.assertRaises(PolicyParameterError):
                    load_parameter(ROOT, bad)

    def fixture(self, destination: Path) -> None:
        for rel in {p.path for p in PROJECTIONS} | {SPEC_PATH}:
            (destination / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / rel, destination / rel)

    def test_changed_policy_requires_regeneration_and_stays_idempotent(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            self.fixture(root)
            spec = copy.deepcopy(self.source_spec)
            spec["parameters"][0]["value_minutes"] = 30
            (root / SPEC_PATH).write_text(json.dumps(spec), encoding="utf-8")
            with self.assertRaisesRegex(PolicyParameterError, "out of sync"):
                project(root)
            result = project(root, write=True)
            self.assertEqual(len(result["changed"]), 6)
            self.assertEqual(project(root)["changed"], [])
            self.assertEqual(project(root, write=True)["changed"], [])
            self.assertIn("0.5h", (root / "engine/modules/release/updater.txt").read_text())
            self.assertIn("30 minutes", (root / "contracts/automatic-updates.md").read_text())
            self.assertIn("ENGINE_FRESHNESS_TTL_HOURS = 0.5", (root / "tests/update_controller.py").read_text())

    def test_late_invalid_anchor_does_not_partially_write_other_files(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            self.fixture(root)
            spec = copy.deepcopy(self.source_spec)
            spec["parameters"][0]["value_minutes"] = 30
            (root / SPEC_PATH).write_text(json.dumps(spec), encoding="utf-8")
            target = root / "tests/reference_runtime.py"
            target.write_text(target.read_text().replace("ENGINE_FRESHNESS_TTL_HOURS = 6", "MISSING_CONSTANT"))
            first = root / "engine/modules/release/updater.txt"
            baseline = first.read_bytes()
            with self.assertRaisesRegex(PolicyParameterError, "anchor"):
                project(root, write=True)
            self.assertEqual(first.read_bytes(), baseline)

    def test_invalid_existing_token_cannot_be_silently_corrected(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            self.fixture(root)
            target = root / "tests/update_controller.py"
            target.write_text(target.read_text().replace("ENGINE_FRESHNESS_TTL_HOURS = 6", "ENGINE_FRESHNESS_TTL_HOURS = six"))
            with self.assertRaisesRegex(PolicyParameterError, "unexpected existing value token"):
                project(root, write=True)


if __name__ == "__main__":
    unittest.main()
