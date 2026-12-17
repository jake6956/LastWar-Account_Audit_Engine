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
from build_bootstrap_full import compile_bootstrap, render_capsule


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

    def test_default_consumer_configuration_is_not_degraded_mode(self):
        full = (ROOT / "engine/BOOTSTRAP_FULL.txt").read_text(encoding="utf-8")
        owner = (ROOT / "engine/modules/release/runtime.txt").read_text(encoding="utf-8")
        self.assertTrue(full.startswith("LAST WAR ACCOUNT INTELLIGENCE — COMPLETE PRODUCTION FALLBACK\n"))
        self.assertIn("Default prompt-guided consumer configuration", full)
        self.assertIn("default compiled single-response consumer configuration", owner)
        self.assertIn("Legacy header is a transport marker, not degraded-mode status", full)
        self.assertIn("legacy header is a transport compatibility marker, not a degraded-mode status", owner)
        self.assertNotIn("for installation/recovery when modular loading is unavailable", full)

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

    def test_overlapping_projections_rejected_across_capsules(self):
        owner = "core.operating"
        manifest = json.loads((ROOT / "engine/MANIFEST.json").read_text())
        first = {"path": "first.txt", "owners": [owner]}
        second = {"path": "second.txt", "owners": [owner]}
        def section(a, b):
            return f"@source-section {owner} | {a} | {b}"
        wide = section("GLOBAL EPISTEMIC INTEGRITY CONTRACT", "STATE TRANSACTION")
        nested = section("EVIDENCE HIERARCHY", "SOURCE QUALITY / COMMUNITY VALIDATION")
        adjacent = section("STATE TRANSACTION", "SELF-HEALING")
        partial = section("VALIDATION DUTY", "SELF-HEALING")
        for ordered in ((wide, nested), (nested, wide), (wide, partial), (partial, wide)):
            seen = set()
            render_capsule(ordered[0], first, manifest, seen)
            with self.assertRaises(SystemExit):
                render_capsule(ordered[1], second, manifest, seen)
        seen = set()
        a = render_capsule(wide, first, manifest, seen)
        b = render_capsule(adjacent, second, manifest, seen)
        self.assertTrue(a.startswith("GLOBAL EPISTEMIC INTEGRITY CONTRACT"))
        self.assertTrue(b.startswith("STATE TRANSACTION"))

    def test_compiler_footprint_accounts_for_exact_owner_bytes_without_changing_output(self):
        plan = json.loads((ROOT / "engine/standalone/plan.json").read_text())
        manifest = json.loads((ROOT / "engine/MANIFEST.json").read_text())
        footprint = {}
        actual = compile_bootstrap(plan, manifest, footprint=footprint)
        self.assertEqual(actual, compile_bootstrap(plan, manifest))
        self.assertEqual(actual.encode("utf-8"), (ROOT / "engine/BOOTSTRAP_FULL.txt").read_bytes())
        expected = {}
        module = {m["module_id"]: m for m in manifest["modules"]}
        for capsule in plan["capsules"]:
            for line in (ROOT / capsule["path"]).read_text().splitlines():
                if not line.startswith("@source-section "):
                    continue
                owner, start, end = line.removeprefix("@source-section ").split(" | ")
                text = (ROOT / module[owner]["path"]).read_text()
                body = start + "\n" + text.split("\n" + start + "\n", 1)[1].split("\n" + end + "\n", 1)[0].rstrip("\n")
                expected[owner] = expected.get(owner, 0) + len(body.encode("utf-8"))
        self.assertEqual(footprint, expected)
        self.assertGreater(len(actual.encode("utf-8")) - sum(footprint.values()), 0)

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

    def test_compacted_onboarding_has_one_handoff_and_preserves_boundaries(self):
        full = (ROOT / "engine/BOOTSTRAP_FULL.txt").read_text(encoding="utf-8")
        lines = full.splitlines()
        for heading in ("FIRST-RUN PERSISTENCE GATE", "CLOUD WORKSPACE SECURITY — ABSOLUTE BOUNDARY",
                        "NO-DEAD-AIR INVARIANT", "STORAGE AUTHORIZATION RETURN", "DURABLE ONBOARDING STAGES / RECOVERY",
                        "WAITING_USER / DONE BOUNDARY", "RECOVERY-FIRST STARTUP"):
            self.assertEqual(lines.count(heading), 1, heading)
        handoff = full.split("\nNO-DEAD-AIR INVARIANT\n", 1)[1].split("\n\nGUIDED INTERACTION / AUDIT SESSIONS\n", 1)[0]
        continuity = (ROOT / "engine/modules/core/flow-continuity.txt").read_text(encoding="utf-8")
        onboarding = (ROOT / "engine/modules/flows/onboarding.txt").read_text(encoding="utf-8")
        for owner, start, end in ((continuity, "NO-DEAD-AIR INVARIANT", "ONBOARDING CONTINUITY ROUTING"), (onboarding, "STORAGE AUTHORIZATION RETURN", "EXISTING USER LANDING")):
            exact = start + "\n" + owner.split("\n" + start + "\n", 1)[1].split("\n" + end + "\n", 1)[0].rstrip()
            self.assertEqual(full.count(exact), 1)
        self.assertIn("durable RUNNING is a stage, not a user-facing action", handoff)
        self.assertIn("or RUNNING_ACTION", handoff)
        self.assertNotIn("RUNNING/RUNNING_ACTION", handoff)
        for clause in ("infrastructure status alone is never terminal", "same user-facing response",
                       "new -> identity", "existing -> account resume", "bind nondestructively and resume original work",
                       "WAITING_USER", "context loss", "Never require `next`"):
            self.assertIn(clause.lower(), handoff.lower(), clause)
        self.assertIn("New -> FIRST-RUN PERSISTENCE GATE then DURABLE ONBOARDING STAGES / RECOVERY", full)
        self.assertIn("Context loss never closes", full)

    def test_compacted_domains_delegate_shared_governance_without_losing_local_constraints(self):
        full = (ROOT / "engine/BOOTSTRAP_FULL.txt").read_text(encoding="utf-8")
        def block(start, end):
            return full.split("\n" + start + "\n", 1)[1].split("\n" + end + "\n", 1)[0]
        for owner in ("OBSERVATION ADMISSION", "CANONICAL READ PREFLIGHT — ALL ACCOUNT-SPECIFIC OUTPUT",
                      "DOMAIN OWNERSHIP PRECEDENCE", "OUTPUT STALENESS BARRIER", "RECOMMENDATION PREFLIGHT / CONFLICT QUARANTINE",
                      "IRREVERSIBLE TRANSACTION-EVIDENCE GATE", "PROACTIVE CERTAINTY",
                      "NO FALSE WINNER", "SOURCE ADVICE FUSION — ACCOUNT EVIDENCE FIREWALL",
                      "CLOUD WORKSPACE SECURITY — ABSOLUTE BOUNDARY", "DISCOVERY / ADAPTIVE COMPARISON"):
            self.assertEqual(full.splitlines().count(owner), 1, owner)
        self.assertNotIn("\nEVIDENCE WRITE ACCEPTANCE / CONFLICT QUARANTINE\n", full)
        self.assertNotIn("\nCONSEQUENTIAL RECOMMENDATION PREFLIGHT\n", full)
        for start, end, clauses in (
            ("CANONICAL READ PREFLIGHT — ALL ACCOUNT-SPECIFIC OUTPUT", "RECOMMENDATION PREFLIGHT / CONFLICT QUARANTINE",
             ("OBSERVATION ADMISSION", "observation time, source quality, confidence", "newest valid value PER FIELD",
              "Authoritative domain owner records outrank", "Hot Cache/index behind canonical revision", "NOT VERIFIED",
              "no irreversible spend directive without verified current transaction evidence")),
            ("PUBLIC / PRIVATE DATA PLACEMENT", "ACCOUNT REGISTRY / ISOLATION",
             ("CLOUD WORKSPACE SECURITY — ABSOLUTE BOUNDARY", "never public GitHub, maintainer storage, shared LWAI services or another user's workspace")),
            ("OBSERVATION ADMISSION", "CANONICAL READ PREFLIGHT — ALL ACCOUNT-SPECIFIC OUTPUT",
             ("SOURCE ADVICE FUSION — ACCOUNT EVIDENCE FIREWALL", "latest persisted observation",
              "same-time contradictions", "conflicting batch duplicate keys", "newer volatile decreases")),
            ("GEAR TRANSACTION-STEP EVIDENCE GATE", "GEAR SCREENSHOT RARITY",
             ("IRREVERSIBLE TRANSACTION-EVIDENCE GATE", "current Promote/Upgrade screen", "current promotion sub-stage/segment",
              "exact Upgrade Ore cost", "regular blueprint requirement", "Mythic blueprint requirement", "current spendable balances")),
            ("MINIMUM-EVIDENCE GATE", "BOSS OUTPUT CONTRACT",
             ("PROACTIVE CERTAINTY", "NO FALSE WINNER", "Extra Bonus panel", "squad-slot tech", "decision-reversing evidence gaps")),
        ):
            body = block(start, end)
            for clause in clauses:
                self.assertIn(clause, body, (start, clause))

    def test_compacted_boot_status_cannot_bypass_proof_boundary(self):
        full = (ROOT / "engine/BOOTSTRAP_FULL.txt").read_text(encoding="utf-8")
        proof = full.split("\nHOST EXECUTION PROOF BOUNDARY\n", 1)[1].split("\n\nAUTOMATIC UPDATE CONTROLLER\n", 1)[0]
        ux = full.split("\nFRIENDLY BOOT UX\n", 1)[1].split("\n\nEXPERT TECHNICIAN EXPERIENCE\n", 1)[0]
        for token in ("PROMPT_GUIDED", "UNVERIFIED", "NOT_APPLICABLE", "activation/health/exact-SHA readback", "VERIFIED_LOCAL"):
            self.assertIn(token, proof)
        self.assertIn("Apply HOST EXECUTION PROOF BOUNDARY", ux)
        self.assertIn("only after STORAGE ADAPTER API verification", ux)
        self.assertIn("NO-DEAD-AIR INVARIANT", ux)
        owner = (ROOT / "engine/modules/core/guidance.txt").read_text(encoding="utf-8")
        section = owner.split("\nUSER-FACING LANGUAGE\n", 1)[1].split("\n\nOMEGA RECOMMENDATION SUMMARY\n", 1)[0]
        self.assertEqual(ux.strip(), "USER-FACING LANGUAGE\n" + section)
        for clause in ("actual source receipt and applicable gates", "`Ready to help`", "not installation/activation",
                       "omit routine installation-unverified warnings", "retain full status in `audit yourself` or debug",
                       "Disclose material retrieval, freshness, compatibility and storage limits", "ask the next question once"):
            self.assertIn(clause, ux)
        for claim in ("`Ready.`", "`LWAI updated successfully.`", "`Cloud storage connected and verified.`"):
            self.assertNotIn(claim, ux)



if __name__ == "__main__":
    unittest.main()
