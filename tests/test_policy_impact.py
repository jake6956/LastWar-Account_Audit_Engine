"""Mutation and exact-source regressions for the engineering impact report."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from policy_impact import compare, materialize, report, reverse_closure, snapshot


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], stderr=subprocess.STDOUT).decode().strip()


class ImpactReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.tmp.name)
        cls.head = git(ROOT, "rev-parse", "HEAD")
        cls.base = snapshot(cls.path, materialize(ROOT, cls.head, cls.path))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def changed(self):
        return copy.deepcopy(self.base)

    def test_no_diff_is_deterministic_and_never_host_proof(self):
        first = compare(self.base, self.base)
        self.assertEqual(first, compare(self.base, copy.deepcopy(self.base)))
        self.assertEqual(first["changed_paths"], {})
        self.assertEqual(first["affected_modules"], [])
        self.assertEqual(first["host_compliance"], "NOT_ESTABLISHED")
        self.assertEqual(first["semantic_review"], "NO_TRACKED_DIFF")

    def test_projection_change_maps_owner_policy_and_consumers(self):
        new = self.changed()
        path = "policies/parameters.json"
        new["tree"][path] = ("100644", "b" * 40)
        result = compare(self.base, new)
        self.assertIn("release.freshness", result["direct_controls"])
        self.assertIn("release.updater", result["affected_modules"])
        self.assertIn("core.persistence", result["affected_modules"])
        self.assertIn("engine/standalone/01-release-bootstrap.txt", result["review_capsules"])
        self.assertIn("tests/test_auto_update_controller.py", result["review_evidence_paths"])
        self.assertEqual(result["semantic_review"], "REQUIRED_FOR_CHANGED_PATHS")

    def test_owner_change_propagates_to_dependent_controls(self):
        new = self.changed()
        path = new["owners"]["release.resolver"]
        new["tree"][path] = ("100644", "c" * 40)
        result = compare(self.base, new)
        self.assertIn("release.resolver", result["direct_modules"])
        self.assertIn("release.live_ref", result["direct_controls"])
        self.assertIn("release.freshness", set(result["direct_controls"]) | set(result["dependent_controls"]))
        self.assertIn("release.updater", result["affected_modules"])

    def test_deleted_old_witness_still_maps_even_after_retarget(self):
        new = self.changed()
        path = "tests/test_bootstrap_resolution_contract.py"
        new["tree"].pop(path)
        new["bindings"].pop(path)
        result = compare(self.base, new)
        self.assertEqual(result["changed_paths"][path]["change"], "deleted")
        self.assertIn("release.live_ref", result["changed_paths"][path]["controls"])

    def test_unbound_change_is_visible_not_silently_approved(self):
        new = self.changed()
        new["tree"]["docs/new-unclassified.md"] = ("100644", "d" * 40)
        result = compare(self.base, new)
        self.assertEqual(result["unbound_changed_paths"], ["docs/new-unclassified.md"])
        self.assertEqual(result["semantic_review"], "REQUIRED_FOR_CHANGED_PATHS")

    def test_registry_boundary_change_conservatively_maps_all_controls(self):
        new = self.changed()
        new["registry"]["trust_boundary"] = ["changed boundary"]
        new["tree"]["policies/registry.json"] = ("100644", "e" * 40)
        result = compare(self.base, new)
        self.assertTrue(result["registry_metadata_changed"])
        self.assertEqual(set(result["direct_controls"]), set(new["controls"]))

    def test_module_reverse_coverage_and_capsule_ownership_change(self):
        new = self.changed()
        path = "engine/standalone/01-release-bootstrap.txt"
        new["capsules"][path].remove("core.guidance")
        new["tree"]["engine/standalone/plan.json"] = ("100644", "f" * 40)
        result = compare(self.base, new)
        self.assertIn("core.guidance", result["direct_modules"])
        self.assertIn(path, result["review_capsules"])
        self.assertEqual(set(result["affected_module_controls"]["core.guidance"]), self.base["inverse"]["core.guidance"])

    def test_reverse_dependency_union_is_terminating_and_transitive(self):
        self.assertEqual(reverse_closure({"a"}, [{"b": ["a"], "c": ["b"]}, {"a": ["c"], "d": ["c"]}]), {"a", "b", "c", "d"})

    def test_mutable_revision_names_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "exact existing"):
                materialize(ROOT, "HEAD", Path(tmp))

    def test_exact_source_excludes_untracked_and_dirty_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"; repo.mkdir()
            git(repo, "init", "-q")
            (repo / "tracked.txt").write_text("original")
            git(repo, "add", "tracked.txt")
            git(repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "fixture")
            sha = git(repo, "rev-parse", "HEAD")
            (repo / "tracked.txt").write_text("dirty")
            (repo / "private.txt").write_text("not tracked")
            dst = Path(tmp) / "snapshot"; dst.mkdir()
            tree = materialize(repo, sha, dst)
            self.assertEqual(set(tree), {"tracked.txt"})
            self.assertEqual((dst / "tracked.txt").read_text(), "original")

    def test_symlink_rejected_before_materialization(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"; repo.mkdir()
            git(repo, "init", "-q")
            (repo / "link").symlink_to("/etc/passwd")
            git(repo, "add", "link")
            git(repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "fixture")
            dst = Path(tmp) / "snapshot"; dst.mkdir()
            with self.assertRaisesRegex(ValueError, "unsupported or unsafe"):
                materialize(repo, git(repo, "rev-parse", "HEAD"), dst)
            self.assertFalse((dst / "link").exists())

    def test_exact_commit_report_round_trip(self):
        result = report(ROOT, self.head, self.head)
        self.assertEqual(result["base_commit"], self.head)
        self.assertEqual(result["candidate_commit"], self.head)
        self.assertEqual(result["changed_paths"], {})
        self.assertEqual(result["host_compliance"], "NOT_ESTABLISHED")


if __name__ == "__main__":
    unittest.main()
