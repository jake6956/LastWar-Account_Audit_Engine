"""Fault/recovery sequences for exact identity; these are deterministic reference tests, not host receipts."""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import unittest

from engine_status import build_engine_status
from update_controller import Candidate, EngineMetadata, candidate_is_acceptable, run_update_transaction

OLD, NEW, OLDER = "2026-12-10.65", "2026-12-10.66", "2026-12-10.64"
A, B = "a" * 40, "b" * 40
ROOT = Path(__file__).resolve().parents[1]


class UpdateIdentityResilienceTests(unittest.TestCase):
    def check(self, metadata, candidate, now=20):
        return run_update_transaction(metadata=metadata, candidate=candidate,
                                      original_action="resume original objective", now=now, check_required=True)

    def assert_rejected(self, metadata, candidate):
        before = deepcopy(metadata)
        result = self.check(metadata, candidate)
        self.assertTrue(result.degraded)
        self.assertFalse(result.updated)
        self.assertEqual(result.active_version, before.installed_engine_version)
        self.assertEqual(result.resumed_action, "resume original objective")
        self.assertEqual(metadata.update_health, "DEGRADED")
        self.assertTrue(metadata.last_update_error_summary)
        self.assertEqual(replace(metadata, update_health=before.update_health,
                                 last_update_error_summary=before.last_update_error_summary), before)

    def test_exact_identity_conflicts_both_directions(self):
        for version, sha in [(NEW, A), (OLDER, A), (OLD, B)]:
            with self.subTest(version=version, sha=sha):
                meta = EngineMetadata(OLD, OLD, 10, 9, installed_production_commit_sha=A)
                self.assert_rejected(meta, Candidate(version, production_commit_sha=sha))
                status = build_engine_status(live_version=version, live_commit_sha=sha, live_ref_verified=True,
                    stored_installed_version=OLD, stored_installed_commit_sha=A, installed_runtime_verified=True)
                self.assertEqual(status.relationship, "COMMIT_CONFLICT")
                self.assertTrue(status.can_claim_current_production)
                self.assertFalse(status.can_claim_installed_is_current)

    def test_malformed_sha_types_fail_closed(self):
        for sha in (123, True, [], {}, b"a" * 40, "A" * 40, "a" * 39, "a" * 40 + "\n"):
            for version in (OLD, NEW):
                with self.subTest(sha=sha, version=version):
                    candidate = Candidate(version, production_commit_sha=sha)
                    self.assertFalse(candidate_is_acceptable(OLD, candidate))
                    self.assert_rejected(EngineMetadata(OLD, OLD, 10, 9, installed_production_commit_sha=A), candidate)
                    self.assert_rejected(EngineMetadata(OLD, OLD, 10, 9, installed_production_commit_sha=sha),
                                         Candidate(version, production_commit_sha=B))
                    for live_sha, installed_sha in ((sha, A), (B, sha)):
                        with self.assertRaises(ValueError):
                            build_engine_status(live_version=version, live_commit_sha=live_sha, live_ref_verified=True,
                                stored_installed_version=OLD, stored_installed_commit_sha=installed_sha, installed_runtime_verified=True)

    def test_rejected_candidates_then_valid_adoption_and_noop_preserve_timestamps(self):
        for version, sha in ((OLD, A), (NEW, B)):
            valid = Candidate(version, production_commit_sha=sha)
            for field in ("sanitized", "account_state_included", "engine_api_compatible", "workspace_compatible",
                          "migration_chain_valid", "integrity_valid", "health_check_valid"):
                for bad in (None, "true", 1, not getattr(valid, field)):
                    with self.subTest(version=version, field=field, bad=bad):
                        meta = EngineMetadata(OLD, OLD, 10, 9, installed_production_commit_sha=A)
                        self.assert_rejected(meta, replace(valid, **{field: bad}))
                        self.assert_rejected(meta, None)
                        self.assert_rejected(meta, Candidate(NEW, production_commit_sha=A))
                        self.assertTrue(self.check(meta, Candidate(NEW, production_commit_sha=B), now=21).updated)
                        self.assertFalse(self.check(meta, Candidate(NEW, production_commit_sha=B), now=22).updated)
                        self.assertEqual((meta.installed_engine_version, meta.last_known_good_engine_version,
                            meta.installed_production_commit_sha, meta.last_successful_update_check,
                            meta.last_successful_engine_update, meta.update_health, meta.last_update_error_summary),
                            (NEW, NEW, B, 22, 21, "HEALTHY", None))

    def test_immutable_identity_conflict_is_explicit_in_both_delivery_modes(self):
        for path in ("engine/modules/release/updater.txt", "engine/BOOTSTRAP_FULL.txt", "contracts/automatic-updates.md"):
            text = (ROOT / path).read_text()
            self.assertRegex(text, r"same immutable SHA with different versions|different versions at the same immutable SHA")
