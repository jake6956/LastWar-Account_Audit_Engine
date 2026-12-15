"""Policy-to-model and model-to-policy checks for version truthfulness."""
import unittest
from pathlib import Path

from engine_status import build_engine_status, compare_source_hashes

ROOT = Path(__file__).resolve().parents[1]
OLD = "b59451b23d4782e87e7d66c08b418e1906b6f465"
LIVE = "041fc3772bee105535cc09555251e9c80e86c99d"


class EngineStatusTruthTests(unittest.TestCase):
    def status(self, **kwargs):
        args = dict(live_version="2026-12-09.57", live_commit_sha=LIVE, live_ref_verified=True,
                    stored_installed_version="2026-09-28.50", stored_installed_commit_sha=OLD,
                    installed_runtime_verified=False)
        args.update(kwargs)
        return build_engine_status(**args)

    def test_available_production_never_implies_runtime_adoption(self):
        x = self.status()
        self.assertEqual(x.availability, "VERIFIED_LIVE")
        self.assertEqual(x.available_version, "2026-12-09.57")
        self.assertEqual(x.installation, "UNVERIFIED")
        self.assertEqual(x.relationship, "UNKNOWN")
        self.assertTrue(x.can_claim_current_production)
        self.assertFalse(x.can_claim_installed_is_current)

    def test_matching_live_and_observed_installed_sha_is_current(self):
        x = self.status(stored_installed_version="2026-12-09.57",
                        stored_installed_commit_sha=LIVE, installed_runtime_verified=True)
        self.assertEqual(x.relationship, "CURRENT")
        self.assertTrue(x.can_claim_installed_is_current)

    def test_verified_older_local_release_is_outdated(self):
        self.assertEqual(self.status(installed_runtime_verified=True).relationship, "OUTDATED")

    def test_equal_version_with_changed_commit_is_conflict_not_current(self):
        x = self.status(stored_installed_version="2026-12-09.57", installed_runtime_verified=True)
        self.assertEqual(x.relationship, "COMMIT_CONFLICT")

    def test_no_canonical_live_proof_is_unknown_even_with_cached_production(self):
        x = self.status(live_version=None, live_commit_sha=None, live_ref_verified=False)
        self.assertEqual(x.availability, "UNVERIFIED")
        self.assertFalse(x.can_claim_current_production)
        self.assertEqual(x.relationship, "UNKNOWN")

    def test_offline_recovery_snapshot_is_not_latest_production_proof(self):
        x = self.status(live_version=None, live_commit_sha=None, live_ref_verified=False,
                        recovery_snapshot_version="2026-12-09.56")
        self.assertEqual(x.availability, "RECOVERY_SNAPSHOT")
        self.assertIsNone(x.available_version)
        self.assertFalse(x.can_claim_current_production)

    def test_invalid_trust_attachments_fail_closed(self):
        invalid = [
            dict(live_commit_sha="041fc377"),
            dict(live_version=None),
            dict(live_version="bogus"),
            dict(live_version="2026-02-29.58"),
            dict(live_version="2026-13-09.58"),
            dict(live_version=None, live_commit_sha=LIVE, live_ref_verified=False),
            dict(live_ref_verified=True, recovery_snapshot_version="2026-12-09.56"),
            dict(installed_runtime_verified=True, stored_installed_commit_sha=None),
            dict(installed_runtime_verified=True, stored_installed_version=None),
            dict(stored_installed_commit_sha="not-a-sha"),
        ]
        for args in invalid:
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.status(**args)

    def test_unknown_runtime_adoption_blocks_current_even_for_matching_sha(self):
        x = self.status(stored_installed_version="2026-12-09.57",
                        stored_installed_commit_sha=LIVE, installed_runtime_verified=False)
        self.assertEqual(x.relationship, "UNKNOWN")
        self.assertFalse(x.can_claim_installed_is_current)

    def test_self_audit_requires_actual_comparable_bytes(self):
        from hashlib import sha256
        source = (ROOT / "engine/BOOTSTRAP_FULL.txt").read_bytes()
        args = dict(retained=source, current=source,
                    retained_representation="canonical-raw",
                    current_representation="canonical-raw",
                    retention_observed=True, current_verified=True)
        digest = sha256(source).hexdigest()
        self.assertEqual(compare_source_hashes(**args), ("MATCH", digest, digest))
        for altered in (source[:-1], source.replace(b"Production", b"production", 1),
                        b"previous release" + source, source.replace(b"\n", b"\r\n")):
            with self.subTest(altered=sha256(altered).hexdigest()):
                self.assertEqual(compare_source_hashes(**(args | {"retained": altered})),
                                 ("MISMATCH", sha256(altered).hexdigest(), digest))
        for unavailable in (dict(retained=None), dict(retained=b""), dict(current=None),
                            dict(retained=source.decode()), dict(retention_observed=False),
                            dict(retention_observed="true"), dict(current_verified=False),
                            dict(current_verified=1), dict(retained_representation=None),
                            dict(current_representation="first-party-root")):
            with self.subTest(unavailable=unavailable.keys()):
                self.assertEqual(compare_source_hashes(**(args | unavailable)),
                                 ("UNVERIFIED", None, None))
        # Actual matching source bytes never change an unobserved installation.
        self.assertEqual(self.status(stored_installed_version="2026-12-09.57",
                         stored_installed_commit_sha=LIVE).installation, "UNVERIFIED")
        updater = (ROOT / "engine/modules/release/updater.txt").read_text()
        full = (ROOT / "engine/BOOTSTRAP_FULL.txt").read_text()
        rule = next(line for line in updater.splitlines() if line.startswith("`audit yourself`:"))
        self.assertEqual(full.count(rule), 1)
        for guard in ("read-only fresh resolver", "retained-byte SHA-256",
                      "verified live equivalent source", "MATCH/MISMATCH/UNVERIFIED",
                      "No guessed hashes, reconstruction or refetch as retention proof"):
            self.assertIn(guard, rule)
        for path in ("engine/modules/release/bootstrap.txt", "engine/standalone/07-routing-startup.txt"):
            self.assertIn("audit yourself -> ENGINE STATUS TRUTH", (ROOT / path).read_text())

    def test_runtime_updater_validates_before_same_version_noop(self):
        updater = (ROOT / "engine/modules/release/updater.txt").read_text(encoding="utf-8")
        steps = updater.split("AUTOMATIC UPDATE TRANSACTION\n", 1)[1].split("RECOVERY-SNAPSHOT HANDOFF", 1)[0]
        self.assertIn("3. Validate the candidate BEFORE comparing versions", steps)
        self.assertIn("4. Compare only the validated candidate", steps)
        self.assertLess(steps.index("3. Validate"), steps.index("4. Compare"))
        self.assertNotIn("If its Production engine_version is not newer than installed, record a successful check", steps)
        self.assertIn("a different SHA is CONFLICT", steps)

    def test_standalone_fallback_validates_before_noop(self):
        fallback = (ROOT / "engine/standalone/01-release-bootstrap.txt").read_text(encoding="utf-8")
        steps = fallback.split("AUTOMATIC UPDATE CONTROLLER\n", 1)[1].split("CONSUMER / MAINTAINER", 1)[0]
        full = (ROOT / "engine/BOOTSTRAP_FULL.txt").read_text(encoding="utf-8")
        resolver = (ROOT / "engine/modules/release/resolver.txt").read_text(encoding="utf-8")
        compatibility = resolver.split("\nENGINE API / COMPATIBILITY\n", 1)[1].split("\n\nRECOVERY PACKAGE MODE", 1)[0]
        self.assertIn("ENGINE API / COMPATIBILITY\n" + compatibility, full)
        self.assertIn("@source-section release.resolver | ENGINE API / COMPATIBILITY | RECOVERY PACKAGE MODE", fallback)
        for guard in ("pin LATEST/MANIFEST/MIGRATIONS/loader", "required/relevant modules", "standalone recovery artifact", "Production/version/API/schema", "sanitized=true", "account_state_included=false", "acyclic DAG", "compatible module ranges", "declared migration chain", "integrity/health evidence", "Verify Git blob identity", "exact canonical commit + module_id/version", "disclose weaker proof", "Never mix commits, adopt RC/Prod-Dev or downgrade"):
            self.assertIn(guard, compatibility)
        updater = (ROOT / "engine/modules/release/updater.txt").read_text(encoding="utf-8")
        timing = "UPDATE POLICY\n" + updater.split("\nUPDATE POLICY\n", 1)[1].split("\nWORKSPACE ENGINE METADATA\n", 1)[0].rstrip()
        self.assertIn("@source-section release.updater | UPDATE POLICY | WORKSPACE ENGINE METADATA", steps)
        self.assertEqual(full.count(timing), 1)
        self.assertEqual(full.count("when >=6h since the last successful live check"), 1)
        for clause in ("source evidence alone permits no adoption, migration or successful-check write", "under ENGINE STATUS TRUTH", "missing installed evidence is UNKNOWN", "silent live check, not adoption", "verify activation/identity/metadata readback", "Failure preserves ENGINE and LOCAL STATE"):
            self.assertIn(clause, steps)
        self.assertIn("FIRST apply the resolver compatibility gate above", steps)
        self.assertNotIn("pinned same-C LATEST/MANIFEST", steps)
        self.assertIn("THEN compare candidate version and exact SHA", steps)
        self.assertLess(steps.index("FIRST apply"), steps.index("THEN compare"))
        self.assertNotIn("read LATEST at C, and continue silently if current", steps)

    def test_status_and_proof_boundaries_have_exact_shared_owner(self):
        updater = (ROOT / "engine/modules/release/updater.txt").read_text(encoding="utf-8")
        full = (ROOT / "engine/BOOTSTRAP_FULL.txt").read_text(encoding="utf-8")
        capsule = (ROOT / "engine/standalone/01-release-bootstrap.txt").read_text(encoding="utf-8")
        for start, end, guards in (
            ("ENGINE STATUS TRUTH", "STATUS METADATA", (
                "AVAILABLE Production only", "recorded installed identity and observed adoption",
                "label it UNVERIFIED", "source-identity CONFLICT", "Validate before version comparison")),
            ("HOST EXECUTION PROOF BOUNDARY", "HOST OBSERVABILITY LIMIT", (
                "PROMPT_GUIDED", "NOT_APPLICABLE", "independently observed complete bytes",
                "independently witnessed BEHAVIOR_OBSERVED", "activation/health/exact-SHA readback",
                "fail closed on atomic adoption", "safe compatible session-only guidance/read-only recovery")),
        ):
            with self.subTest(section=start):
                lines = updater.splitlines()
                self.assertEqual(lines.count(start), 1)
                self.assertEqual(lines.count(end), 1)
                exact = "\n".join(lines[lines.index(start):lines.index(end)]).rstrip()
                self.assertEqual(full.count(exact), 1)
                self.assertEqual(full.splitlines().count(start), 1)
                self.assertIn(f"@source-section release.updater | {start} | {end}", capsule)
                for guard in guards:
                    self.assertIn(guard, exact)

    def test_contract_has_live_ref_then_pinned_snapshot_and_status_truth(self):
        contract = (ROOT / "contracts/automatic-updates.md").read_text(encoding="utf-8")
        updater = (ROOT / "engine/modules/release/updater.txt").read_text(encoding="utf-8")
        for s in (contract, updater):
            self.assertIn("LATEST VERIFIED PRODUCTION VS INSTALLED RUNTIME", s)
            self.assertIn("installed", s.lower())
            self.assertIn("unverified", s.lower())
        self.assertIn("live GitHub `main` commit SHA C", contract)
        self.assertIn("release.resolver", updater)


if __name__ == "__main__":
    unittest.main()
