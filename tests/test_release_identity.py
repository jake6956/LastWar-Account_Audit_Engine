"""Cross-model release identity regressions: no malformed version is accepted as current."""
import unittest
from copy import deepcopy

from scripts.release_identity import version_key
from update_controller import Candidate, EngineMetadata, candidate_is_acceptable, run_update_transaction
from engine_status import build_engine_status
from reference_runtime import canonicalize_installer_identity, resolve_engine_version

OLD = "2026-12-10.60"
SHA = "a" * 40
BAD = ("2026-99-99.61", "2026-02-29.61", "2026-12-32.61", "2026-12-10.-1",
       "2026-12-10.+61", "2026-12-10.060", "2026-12-10.61 ", "2026-1-10.61", "2026-12-10.６１", "bogus", None, 61)


class ReleaseIdentityTests(unittest.TestCase):
    def test_invalid_identity_rejected_consistently(self):
        for malformed in BAD:
            with self.subTest(version=malformed):
                with self.assertRaises(ValueError):
                    version_key(malformed)
                with self.assertRaises(ValueError):
                    canonicalize_installer_identity(alias_version=None, canonical_version=malformed, canonical_verified=True)
                with self.assertRaises(ValueError):
                    build_engine_status(live_version=malformed, live_commit_sha=SHA, live_ref_verified=True,
                        stored_installed_version=OLD, stored_installed_commit_sha=SHA, installed_runtime_verified=False)
                self.assertFalse(candidate_is_acceptable(OLD, Candidate(malformed)))
                self.assertEqual(resolve_engine_version(current_version=OLD, canonical_version=malformed, canonical_verified=True), OLD)

    def test_malformed_updates_preserve_all_committed_fields(self):
        for malformed in BAD:
            with self.subTest(version=malformed):
                meta = EngineMetadata(OLD, OLD, 10.0, 9.0, installed_production_commit_sha=SHA)
                before = deepcopy(meta)
                result = run_update_transaction(metadata=meta, candidate=Candidate(malformed, production_commit_sha="b"*40),
                    original_action="resume", now=20.0, check_required=True)
                self.assertTrue(result.degraded)
                self.assertFalse(result.updated)
                self.assertEqual(result.resumed_action, "resume")
                self.assertEqual(result.active_version, OLD)
                self.assertEqual((meta.installed_engine_version, meta.last_known_good_engine_version,
                    meta.installed_production_commit_sha, meta.last_successful_update_check, meta.last_successful_engine_update),
                    (before.installed_engine_version, before.last_known_good_engine_version,
                    before.installed_production_commit_sha, before.last_successful_update_check, before.last_successful_engine_update))

    def test_real_calendar_and_numeric_order(self):
        self.assertEqual(version_key("2028-02-29.100"), (2028, 2, 29, 100))
        self.assertGreater(version_key("2026-12-10.100"), version_key("2026-12-10.99"))
        self.assertGreater(version_key("2027-01-01.1"), version_key("2026-12-31.99"))

    def test_bad_candidate_followed_by_valid_update_then_noop(self):
        meta = EngineMetadata(OLD, OLD, 10.0, 9.0, installed_production_commit_sha=SHA)
        def step(candidate, now):
            return run_update_transaction(metadata=meta, candidate=candidate, original_action="resume", now=now, check_required=True)
        self.assertTrue(step(Candidate("2026-99-99.61"), 20.0).degraded)
        new = Candidate("2026-12-10.61", production_commit_sha="b"*40)
        self.assertTrue(step(new, 21.0).updated)
        self.assertFalse(step(new, 22.0).updated)
        self.assertEqual(meta.last_successful_engine_update, 21.0)
        self.assertEqual(meta.last_successful_update_check, 22.0)
        self.assertEqual(meta.update_health, "HEALTHY")
