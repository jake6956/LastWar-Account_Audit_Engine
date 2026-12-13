import json
import unittest
from pathlib import Path

from update_controller import Candidate, EngineMetadata, run_update_transaction, should_auto_check

ROOT = Path(__file__).resolve().parents[1]
LIVE_REF = "https://api.github.com/repos/jake6956/LastWar-Account_Audit_Engine/branches/main"


class AutomaticUpdateControllerTests(unittest.TestCase):
    def test_startup_reload_and_schema_sensitive_always_check_with_web(self):
        self.assertTrue(should_auto_check(web_available=True, startup=True, hours_since_last_success=0.1))
        self.assertTrue(should_auto_check(web_available=True, reload=True, hours_since_last_success=0.1))
        self.assertTrue(should_auto_check(web_available=True, schema_sensitive=True, hours_since_last_success=0.1))
        self.assertFalse(should_auto_check(web_available=False, startup=True, hours_since_last_success=None))

    def test_consequential_work_rechecks_at_six_hours_not_before(self):
        self.assertFalse(should_auto_check(web_available=True, consequential=True, hours_since_last_success=5.99))
        self.assertTrue(should_auto_check(web_available=True, consequential=True, hours_since_last_success=6.0))
        self.assertTrue(should_auto_check(web_available=True, consequential=True, hours_since_last_success=None))
        self.assertFalse(should_auto_check(web_available=True, consequential=False, hours_since_last_success=100))

    def test_force_refresh_bypasses_ttl(self):
        self.assertTrue(should_auto_check(web_available=True, force=True, hours_since_last_success=0.01))

    def test_newer_verified_production_updates_and_resumes_original_action(self):
        metadata = EngineMetadata("2026-08-29.17", "2026-08-29.17")
        result = run_update_transaction(
            metadata=metadata,
            candidate=Candidate("2026-08-29.18"),
            original_action="recommend next ore upgrade",
            now=100.0,
            check_required=True,
        )
        self.assertTrue(result.updated)
        self.assertEqual(result.active_version, "2026-08-29.18")
        self.assertEqual(result.resumed_action, "recommend next ore upgrade")
        self.assertEqual(metadata.installed_engine_version, "2026-08-29.18")
        self.assertEqual(metadata.last_known_good_engine_version, "2026-08-29.18")
        self.assertEqual(metadata.last_successful_engine_update, 100.0)

    def test_current_version_check_is_silent_noop(self):
        metadata = EngineMetadata("2026-08-29.18", "2026-08-29.18")
        result = run_update_transaction(
            metadata=metadata,
            candidate=Candidate("2026-08-29.18"),
            original_action="answer user",
            now=101.0,
            check_required=True,
        )
        self.assertTrue(result.checked)
        self.assertFalse(result.updated)
        self.assertFalse(result.degraded)
        self.assertEqual(result.resumed_action, "answer user")
        self.assertEqual(metadata.last_successful_update_check, 101.0)

    def test_equal_version_nonproduction_or_unsafe_metadata_never_claims_healthy_check(self):
        for candidate in (Candidate("2026-08-29.18", channel="RC"),
                          Candidate("2026-08-29.18", sanitized=False),
                          Candidate("2026-08-29.18", account_state_included=True),
                          Candidate("invalid-latest")):
            with self.subTest(candidate=candidate):
                metadata = EngineMetadata("2026-08-29.18", "2026-08-29.18")
                result = run_update_transaction(metadata=metadata, candidate=candidate,
                                                original_action="continue account work", now=120,
                                                check_required=True)
                self.assertTrue(result.degraded)
                self.assertFalse(result.updated)
                self.assertEqual(metadata.installed_engine_version, "2026-08-29.18")
                self.assertIsNone(metadata.last_successful_update_check)
                self.assertEqual(result.resumed_action, "continue account work")

    def test_same_version_with_different_exact_commit_is_conflict(self):
        metadata = EngineMetadata("2026-08-29.18", "2026-08-29.18",
                                  installed_production_commit_sha="a" * 40)
        result = run_update_transaction(
            metadata=metadata,
            candidate=Candidate("2026-08-29.18", production_commit_sha="b" * 40),
            original_action="continue", now=200, check_required=True,
        )
        self.assertTrue(result.degraded)
        self.assertFalse(result.updated)
        self.assertEqual(metadata.installed_production_commit_sha, "a" * 40)
        self.assertIsNone(metadata.last_successful_update_check)

    def test_equal_version_missing_exact_commit_on_one_side_is_not_healthy(self):
        for candidate_sha, installed_sha in [("a" * 40, None), (None, "a" * 40), ("invalid", "a" * 40)]:
            with self.subTest(candidate_sha=candidate_sha, installed_sha=installed_sha):
                metadata = EngineMetadata("2026-08-29.18", "2026-08-29.18",
                                          installed_production_commit_sha=installed_sha)
                result = run_update_transaction(
                    metadata=metadata,
                    candidate=Candidate("2026-08-29.18", production_commit_sha=candidate_sha),
                    original_action="answer", now=202, check_required=True,
                )
                self.assertTrue(result.degraded)
                self.assertIsNone(metadata.last_successful_update_check)

    def test_equal_version_matching_exact_commit_is_healthy(self):
        metadata = EngineMetadata("2026-08-29.18", "2026-08-29.18",
                                  installed_production_commit_sha="a" * 40)
        result = run_update_transaction(
            metadata=metadata,
            candidate=Candidate("2026-08-29.18", production_commit_sha="a" * 40),
            original_action="continue", now=203, check_required=True,
        )
        self.assertFalse(result.degraded)
        self.assertEqual(metadata.last_successful_update_check, 203)

    def test_newer_invalid_candidate_sha_does_not_partially_activate(self):
        metadata = EngineMetadata("2026-08-29.18", "2026-08-29.18",
                                  installed_production_commit_sha="a" * 40)
        result = run_update_transaction(
            metadata=metadata, candidate=Candidate("2026-08-29.19", production_commit_sha="bad"),
            original_action="continue", now=204, check_required=True,
        )
        self.assertTrue(result.degraded)
        self.assertFalse(result.updated)
        self.assertEqual(metadata.installed_engine_version, "2026-08-29.18")
        self.assertEqual(metadata.installed_production_commit_sha, "a" * 40)
        self.assertIsNone(metadata.last_successful_update_check)

    def test_newer_missing_sha_cannot_keep_previous_installed_sha(self):
        metadata = EngineMetadata("2026-08-29.18", "2026-08-29.18",
                                  installed_production_commit_sha="a" * 40)
        result = run_update_transaction(
            metadata=metadata, candidate=Candidate("2026-08-29.19"),
            original_action="continue", now=205, check_required=True,
        )
        self.assertTrue(result.degraded)
        self.assertFalse(result.updated)
        self.assertEqual(metadata.installed_engine_version, "2026-08-29.18")
        self.assertEqual(metadata.installed_production_commit_sha, "a" * 40)

    def test_newer_valid_sha_atomically_replaces_version_and_sha(self):
        metadata = EngineMetadata("2026-08-29.18", "2026-08-29.18",
                                  installed_production_commit_sha="a" * 40)
        result = run_update_transaction(
            metadata=metadata, candidate=Candidate("2026-08-29.19", production_commit_sha="b" * 40),
            original_action="continue", now=206, check_required=True,
        )
        self.assertTrue(result.updated)
        self.assertEqual(metadata.installed_engine_version, "2026-08-29.19")
        self.assertEqual(metadata.installed_production_commit_sha, "b" * 40)
        self.assertEqual(metadata.last_successful_engine_update, 206)

    def test_invalid_historical_installed_sha_never_adopts_new_candidate(self):
        metadata = EngineMetadata("2026-08-29.18", "2026-08-29.18",
                                  installed_production_commit_sha="not-valid")
        result = run_update_transaction(
            metadata=metadata, candidate=Candidate("2026-08-29.19", production_commit_sha="b" * 40),
            original_action="continue", now=207, check_required=True,
        )
        self.assertTrue(result.degraded)
        self.assertFalse(result.updated)
        self.assertEqual(metadata.installed_engine_version, "2026-08-29.18")
        self.assertEqual(metadata.installed_production_commit_sha, "not-valid")

    def test_older_candidate_is_not_a_successful_noop(self):
        metadata = EngineMetadata("2026-08-29.18", "2026-08-29.18")
        result = run_update_transaction(metadata=metadata, candidate=Candidate("2026-08-29.17"),
                                        original_action="continue", now=121, check_required=True)
        self.assertFalse(result.updated)
        self.assertTrue(result.degraded)
        self.assertEqual(metadata.installed_engine_version, "2026-08-29.18")
        self.assertIsNone(metadata.last_successful_update_check)

    def test_rc_or_invalid_candidate_never_replaces_last_known_good(self):
        cases = [
            Candidate("2026-08-29.19", channel="RC"),
            Candidate("2026-08-29.19", sanitized=False),
            Candidate("2026-08-29.19", account_state_included=True),
            Candidate("2026-08-29.19", migration_chain_valid=False),
            Candidate("2026-08-29.19", integrity_valid=False),
            Candidate("2026-08-29.19", health_check_valid=False),
        ]
        for candidate in cases:
            with self.subTest(candidate=candidate):
                metadata = EngineMetadata("2026-08-29.18", "2026-08-29.18")
                result = run_update_transaction(
                    metadata=metadata,
                    candidate=candidate,
                    original_action="continue work",
                    now=102.0,
                    check_required=True,
                )
                self.assertFalse(result.updated)
                self.assertTrue(result.degraded)
                self.assertEqual(result.active_version, "2026-08-29.18")
                self.assertEqual(metadata.installed_engine_version, "2026-08-29.18")
                self.assertEqual(result.resumed_action, "continue work")

    def test_unavailable_update_source_preserves_engine(self):
        metadata = EngineMetadata("2026-08-29.18", "2026-08-29.18")
        result = run_update_transaction(
            metadata=metadata,
            candidate=None,
            original_action="continue safe task",
            now=103.0,
            check_required=True,
        )
        self.assertTrue(result.degraded)
        self.assertEqual(result.active_version, "2026-08-29.18")
        self.assertEqual(metadata.installed_engine_version, "2026-08-29.18")

    def test_resolver_and_updater_are_mandatory_and_wired(self):
        manifest = json.loads((ROOT / "engine/MANIFEST.json").read_text(encoding="utf-8"))
        by_id = {m["module_id"]: m for m in manifest["modules"]}
        for module_id in ("release.resolver", "release.updater"):
            self.assertIn(module_id, by_id)
            self.assertTrue(by_id[module_id]["required"])
            self.assertEqual(by_id[module_id]["load_class"], "mandatory_core")
        self.assertIn("release.resolver", by_id["release.updater"]["dependencies"])
        self.assertIn("release.resolver", by_id["release.bootstrap"]["dependencies"])
        self.assertIn("release.updater", by_id["release.bootstrap"]["dependencies"])

    def test_public_runtime_exposes_automatic_update_and_manual_break_glass(self):
        loader = (ROOT / "engine/BOOTSTRAP.txt").read_text(encoding="utf-8")
        full = (ROOT / "engine/BOOTSTRAP_FULL.txt").read_text(encoding="utf-8")
        updater = (ROOT / "engine/modules/release/updater.txt").read_text(encoding="utf-8")
        resolver = (ROOT / "engine/modules/release/resolver.txt").read_text(encoding="utf-8")
        for body in (loader, full, updater):
            self.assertIn("AUTOMATIC", body.upper())
            self.assertIn("refresh engine", body)
        self.assertIn("production_commit_sha", resolver)
        self.assertIn("resume the user's original", updater)
        self.assertIn("last_known_good_engine_version", updater)

    def test_persistence_preflight_delegates_complete_update_transaction(self):
        persistence = (ROOT / "engine/modules/core/persistence.txt").read_text(encoding="utf-8")
        preflight = persistence.split("\nENGINE FRESHNESS PREFLIGHT\n", 1)[1].split("\nUSER-FACING BOOT STATUS\n", 1)[0]
        for clause in ("At startup, reload and consequential boundaries", "release.updater` through `release.resolver", "under UPDATE POLICY and AUTOMATIC UPDATE TRANSACTION", "Validate the complete pinned candidate before any same-version no-op or adoption", "HOST EXECUTION PROFILE / PROOF BOUNDARY", "Preserve LOCAL STATE, last-known-good and the original pending action"):
            self.assertIn(clause, preflight)
        self.assertNotIn("releases/LATEST.json", preflight)
        self.assertNotRegex(preflight, r"(?i)\b(?:6 hours|6-hour|6h)\b")
        updater = (ROOT / "engine/modules/release/updater.txt").read_text(encoding="utf-8")
        tx = updater.split("AUTOMATIC UPDATE TRANSACTION\n", 1)[1].split("RECOVERY-SNAPSHOT HANDOFF", 1)[0]
        self.assertLess(tx.index("2. Call `release.resolver`"), tx.index("3. Validate the candidate BEFORE"))
        self.assertLess(tx.index("3. Validate the candidate BEFORE"), tx.index("4. Compare only the validated candidate"))
        resolver = (ROOT / "engine/modules/release/resolver.txt").read_text(encoding="utf-8")
        validation = resolver.split("\nENGINE API / COMPATIBILITY\n", 1)[1].split("\n\nRECOVERY PACKAGE MODE", 1)[0]
        for clause in ("pin LATEST/MANIFEST/MIGRATIONS/loader", "declared migration chain", "integrity/health evidence"):
            self.assertIn(clause, validation)
        self.assertIn("under `release.resolver` ENGINE API / COMPATIBILITY", tx)
        self.assertIn("never a successful update check", tx)
        self.assertNotIn("pin LATEST/MANIFEST/MIGRATIONS/loader", tx)

    def test_install_and_update_share_live_ref_resolver(self):
        loader = (ROOT / "engine/BOOTSTRAP.txt").read_text(encoding="utf-8")
        full = (ROOT / "engine/BOOTSTRAP_FULL.txt").read_text(encoding="utf-8")
        resolver = (ROOT / "engine/modules/release/resolver.txt").read_text(encoding="utf-8")
        updater = (ROOT / "engine/modules/release/updater.txt").read_text(encoding="utf-8")
        for body in (loader, full, resolver):
            self.assertIn(LIVE_REF, body)
        self.assertIn("release.resolver", updater)
        self.assertNotIn("https://tinyurl.com/", loader)
        self.assertNotIn("https://tinyurl.com/", full)


if __name__ == "__main__":
    unittest.main()
