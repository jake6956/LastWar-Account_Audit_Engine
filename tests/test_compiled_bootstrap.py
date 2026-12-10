import copy
import hashlib
import json
import tempfile
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_bootstrap_full import render_capsule


class CompiledBootstrapTests(unittest.TestCase):
    def test_checked_in_fallback_is_exact_compiler_output(self):
        proc = subprocess.run(
            [sys.executable, "scripts/build_bootstrap_full.py", "--check"],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("PASS: compiled single-response artifact is exact", proc.stdout)

    def test_compiler_inputs_are_modular_and_output_is_not_an_input(self):
        plan = (ROOT / "engine/standalone/plan.json").read_text(encoding="utf-8")
        self.assertNotIn('"path": "engine/BOOTSTRAP_FULL.txt"', plan)
        for name in (
            "01-release-bootstrap.txt",
            "02-governance-preferences.txt",
            "03-state-storage-onboarding.txt",
            "04-season-events.txt",
            "05-progression-economy.txt",
            "06-combat.txt",
            "07-routing-startup.txt",
        ):
            self.assertIn(name, plan)


    def test_source_section_rejects_invalid_owner_boundary_and_digest(self):
        manifest = json.loads((ROOT / "engine/MANIFEST.json").read_text())
        plan = json.loads((ROOT / "engine/standalone/plan.json").read_text())
        capsule = next(c for c in plan["capsules"] if c["path"].endswith("04-season-events.txt"))
        marker = "@source-section domain.events-vs-arms-race | RESOURCE TIMING DEFAULTS | URGENCY OVERRIDE"
        for invalid in (marker.replace("domain.events-vs-arms-race", "core.operating"),
                        marker.replace("RESOURCE TIMING DEFAULTS", "UNKNOWN HEADING"),
                        marker.replace("RESOURCE TIMING DEFAULTS | URGENCY OVERRIDE", "URGENCY OVERRIDE | RESOURCE TIMING DEFAULTS"),
                        marker + "\n" + marker, "prefix " + marker):
            with self.subTest(invalid=invalid), self.assertRaises(SystemExit):
                render_capsule(invalid, capsule, manifest, set())
        bad = copy.deepcopy(manifest)
        next(m for m in bad["modules"] if m["module_id"] == "domain.events-vs-arms-race")["integrity"]["digest"] = "0" * 40
        with self.assertRaises(SystemExit):
            render_capsule(marker, capsule, bad, set())

    def test_source_section_projects_owner_change_without_capsule_edit(self):
        owner = "domain.events-vs-arms-race"
        capsule = {"path": "capsule.txt", "owners": [owner]}
        marker = f"@source-section {owner} | START | END"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            module = {"module_id": owner, "path": "module.txt", "integrity": {}}
            manifest = {"modules": [module]}
            def write(body):
                data = body.encode("utf-8")
                (root / "module.txt").write_bytes(data)
                module["integrity"]["digest"] = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
            for line in ("original", "revised"):
                write(f"START\n{line}\n\nEND\n")
                self.assertEqual(render_capsule(marker, capsule, manifest, set(), root), f"START\n{line}")
            for body in ("START\nfirst\nSTART\nsecond\nEND\n", "START\nEND\n", "START\n@source-section nested\nEND\n"):
                write(body)
                with self.assertRaises(SystemExit):
                    render_capsule(marker, capsule, manifest, set(), root)


if __name__ == "__main__":
    unittest.main()
