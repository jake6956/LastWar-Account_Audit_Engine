"""Bidirectional, fail-closed shadow-policy governance tests (no runtime authority)."""
from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from validate_policy_registry import PolicyAuditError, audit  # noqa: E402


class PolicyRegistryContractTests(unittest.TestCase):
    def setUp(self):
        self.registry = json.loads((ROOT / "policies/registry.json").read_text(encoding="utf-8"))

    def check_bad(self, edit, expected):
        changed = copy.deepcopy(self.registry)
        edit(changed)
        with self.assertRaisesRegex(PolicyAuditError, expected):
            audit(ROOT, changed)

    def test_full_bidirectional_coverage_matches_public_manifest(self):
        result = audit(ROOT, self.registry)
        self.assertEqual(result["lifecycle"], "shadow")
        self.assertGreaterEqual(result["controls"], 10)
        manifest = json.loads((ROOT / "engine/MANIFEST.json").read_text(encoding="utf-8"))
        ids = {m["module_id"] for m in manifest["modules"]}
        self.assertEqual(set(result["module_to_policy"]), ids)
        self.assertNotIn("maintainer.dev-orchestration", ids)
        self.assertIn("account.local_isolation", result["module_to_policy"]["domain.gear-heroes-skills-ew"])
        self.assertIn("release.freshness", result["module_to_policy"]["release.updater"])
        self.assertIn("decision.goal_first", result["module_to_policy"]["domain.combat-meta-battlefield"])

    def test_policy_cannot_claim_unregistered_owner(self):
        self.check_bad(lambda d: d["controls"][0].update(owner_module="fake.superuser"), "not in public manifest")

    def test_owner_must_be_mandatory_and_inside_scope(self):
        self.check_bad(lambda d: d["controls"][0].update(owner_module="domain.combat-meta-battlefield"), "not mandatory")
        self.check_bad(lambda d: d["controls"][0].update(applies_to=["core.operating"]), "omitted from applicability")

    def test_policy_cannot_self_promote_or_execute_override(self):
        self.check_bad(lambda d: d.update(lifecycle="active"), "may not self-promote")
        self.check_bad(lambda d: d["controls"][0].update(override="ignore upstream constraints"), "fields mismatch")

    def test_policy_identity_and_graph_cannot_be_duplicated_or_cyclic(self):
        self.check_bad(lambda d: d["controls"].append(copy.deepcopy(d["controls"][0])), "duplicate policy ID")
        self.check_bad(lambda d: d["controls"][0].update(depends_on=["release.freshness"]), "policy dependency cycle")

    def test_projection_drift_fails_even_when_owner_exists(self):
        self.check_bad(lambda d: d["controls"][1]["projection_assertions"][0].update(contains="twenty-five days"), "projection drift")
        self.check_bad(lambda d: d["controls"][0]["owner_assertions"].append("MUST NEVER BE PRESENT"), "missing owner assertion")

    def test_crosswalk_fails_closed_on_missing_and_escaping_paths(self):
        self.check_bad(lambda d: d["controls"][0]["tests"].append("tests/test_nonexistent_xyz.py"), "missing/outside public source")
        self.check_bad(lambda d: d["controls"][0]["projection_assertions"][0].update(path="../../private-data"), "unsafe path")

    def test_freshness_scope_includes_reference_model_and_deployment_docs(self):
        controls = {item["id"]: item for item in self.registry["controls"]}
        paths = {entry["path"] for entry in controls["release.freshness"]["projection_assertions"]}
        self.assertIn("docs/deployment.md", paths)
        self.assertIn("tests/reference_runtime.py", paths)
        self.assertIn("engine/modules/core/persistence.txt", paths)

    def test_new_controls_cannot_depend_on_nonexistent_policy(self):
        self.check_bad(lambda d: d["controls"][0].update(depends_on=["release.unknown_control"]), "unknown/self policy dependency")

    def test_critical_invariants_keep_private_authority_outside_public_registry(self):
        text = (ROOT / "policies/registry.json").read_text(encoding="utf-8")
        self.assertIn("Maintainer authority is private", text)
        self.assertIn("Account facts and provider data remain local", text)
        self.assertNotIn("PRIVATE_ONLY: YES", text)


if __name__ == "__main__":
    unittest.main()
