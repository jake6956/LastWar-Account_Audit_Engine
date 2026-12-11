import unittest
from pathlib import Path

from reference_runtime import RuntimeModel

ROOT = Path(__file__).resolve().parents[1]


class DurableEvidenceIngestionTests(unittest.TestCase):
    def durable_runtime(self, account_id="A"):
        rt = RuntimeModel()
        rt.create_account(account_id)
        rt.persistence_mode = "DURABLE"
        return rt

    def test_multifact_screenshot_persists_all_supported_facts_not_only_task_fact(self):
        rt = self.durable_runtime()
        result = rt.ingest_direct_evidence(
            [
                {"key": "drone.level", "value": 156, "state_class": "MONOTONIC"},
                {"key": "overlord.attack_level", "value": 70, "state_class": "MONOTONIC"},
                {"key": "upgrade_ore", "value": 112700, "state_class": "VOLATILE"},
            ],
            observed_at="2026-09-28T01:00:00-05:00",
            task_keys={"drone.level"},
        )
        self.assertTrue(result["committed"])
        self.assertEqual(set(result["persisted_keys"]), {"drone.level", "overlord.attack_level", "upgrade_ore"})
        self.assertEqual(rt.accounts["A"].facts["overlord.attack_level"], 70)
        self.assertEqual(rt.accounts["A"].hot_cache["upgrade_ore"], 112700)

    def test_newer_direct_monotonic_fact_supersedes_stale_durable_value(self):
        rt = self.durable_runtime()
        rt.write_fact("drone.level", 153)
        rt.ingest_direct_evidence(
            [{"key": "drone.level", "value": 156, "state_class": "MONOTONIC"}],
            observed_at="2026-09-28T01:01:00-05:00",
        )
        self.assertEqual(rt.accounts["A"].facts["drone.level"], 156)
        self.assertIn(("drone.level", 153, 156), rt.accounts["A"].history)

    def test_volatile_observation_persists_freshness_metadata(self):
        rt = self.durable_runtime()
        rt.ingest_direct_evidence(
            [{"key": "upgrade_ore", "value": 112700, "state_class": "VOLATILE", "confidence": "HIGH"}],
            observed_at="2026-09-28T01:02:00-05:00",
            source="screenshot",
        )
        meta = rt.accounts["A"].fact_metadata["upgrade_ore"]
        self.assertEqual(meta["state_class"], "VOLATILE")
        self.assertEqual(meta["observed_at"], "2026-09-28T01:02:00-05:00")
        self.assertEqual(meta["source"], "screenshot")
        self.assertEqual(rt.accounts["A"].state_health["upgrade_ore"]["health_status"], "CURRENT")

    def test_ambiguous_or_unsupported_observation_is_not_invented(self):
        rt = self.durable_runtime()
        result = rt.ingest_direct_evidence(
            [
                {"key": "known.level", "value": 7},
                {"key": "mystery_icon", "value": 9, "ambiguous": True},
                {"key": None, "value": 12, "ambiguous": True},
                {"key": "decorative_badge", "value": "gold", "decorative": True},
            ],
            observed_at="2026-09-28T01:03:00-05:00",
        )
        self.assertEqual(result["persisted_keys"], ["known.level"])
        self.assertNotIn("mystery_icon", rt.accounts["A"].facts)
        self.assertNotIn("decorative_badge", rt.accounts["A"].facts)

    def test_partial_write_failure_is_recovery_required_not_committed(self):
        rt = self.durable_runtime()
        with self.assertRaises(RuntimeError):
            rt.ingest_direct_evidence(
                [{"key": "drone.level", "value": 156, "state_class": "MONOTONIC"}],
                observed_at="2026-09-28T01:04:00-05:00",
                fail_after="canonical",
            )
        cp = rt.checkpoints["INGEST-1"]
        self.assertEqual(cp.status, "RECOVERY_REQUIRED")
        self.assertEqual(rt.accounts["A"].facts["drone.level"], 156)
        self.assertNotIn("drone.level", rt.accounts["A"].hot_cache)
        self.assertFalse(any(event.event_type == "COMMIT" for event in rt.journal if event.checkpoint_id == "INGEST-1"))
        self.assertIn("history", cp.pending_actions)

    def test_every_interrupted_surface_remains_recoverable(self):
        surfaces = ("canonical", "history", "hot_cache", "state_health", "metadata", "verify")
        for surface in surfaces:
            with self.subTest(surface=surface):
                rt = self.durable_runtime()
                with self.assertRaises(RuntimeError):
                    rt.ingest_direct_evidence(
                        [{"key": "synthetic.metric", "value": 7}],
                        observed_at="2026-12-11T10:00:00-06:00", fail_after=surface)
                cp = rt.checkpoints["INGEST-1"]
                self.assertEqual(cp.status, "RECOVERY_REQUIRED")
                self.assertTrue(cp.pending_actions)
                self.assertFalse(any(e.event_type == "COMMIT" for e in rt.journal))

    def test_completion_boundary_is_exact_owner_projection(self):
        owner = (ROOT / "engine/modules/core/persistence.txt").read_text()
        full = (ROOT / "engine/BOOTSTRAP_FULL.txt").read_text()
        section = "DURABILITY-FIRST DIRECT EVIDENCE\n" + owner.split("\nDURABILITY-FIRST DIRECT EVIDENCE\n", 1)[1].split("\nONBOARDING PERSISTENCE ROUTING\n", 1)[0].strip()
        self.assertEqual(full.count(section), 1)
        for text in ("same turn before final advice", "never wait for a separate save instruction", "WAITING_USER/done", "actual blocker", "next safe recovery action", "verification-read", "RECOVERY_REQUIRED/incomplete"):
            self.assertIn(text, section)

    def test_session_only_never_claims_durable_commit_or_persisted_keys(self):
        rt = self.durable_runtime()
        rt.persistence_mode = "SESSION_ONLY"
        observed = [{"key": "synthetic.metric", "value": 7}]
        for _ in range(2):  # initial and unchanged observation
            result = rt.ingest_direct_evidence(observed, observed_at="2026-12-11T10:00:00-06:00")
            self.assertFalse(result["committed"])
            self.assertEqual(result["persisted_keys"], [])
            self.assertIsNone(result["checkpoint_id"])
        self.assertEqual(rt.accounts["A"].facts["synthetic.metric"], 7)
        self.assertFalse(rt.checkpoints)
        self.assertFalse(any(e.event_type == "COMMIT" for e in rt.journal))

    def test_storage_outcome_is_owned_and_projected(self):
        owner = (ROOT / "engine/modules/core/persistence.txt").read_text()
        full = (ROOT / "engine/BOOTSTRAP_FULL.txt").read_text()
        section = owner.split("\nDURABILITY-FIRST DIRECT EVIDENCE\n", 1)[1].split("\nONBOARDING PERSISTENCE ROUTING\n", 1)[0]
        for token in ("every completed evidence submission", "actual updated metric groups", "verified reason", "session-only/not saved", "excluded/quarantined facts", "open batch is waiting", "never suppresses this outcome"):
            self.assertIn(token, section)
        self.assertIn(section, full)

    def test_successful_transaction_is_verified_before_commit(self):
        rt = self.durable_runtime()
        result = rt.ingest_direct_evidence(
            [{"key": "drone.level", "value": 156}],
            observed_at="2026-09-28T01:05:00-05:00",
        )
        cp = rt.checkpoints[result["checkpoint_id"]]
        self.assertEqual(cp.status, "COMMITTED")
        events = [event.event_type for event in rt.journal if event.checkpoint_id == cp.checkpoint_id]
        self.assertEqual(events[-2:], ["VERIFY", "COMMIT"])
        self.assertEqual(cp.last_safe_point, "verified evidence commit")

    def test_successful_transaction_survives_fresh_runtime(self):
        rt = self.durable_runtime()
        rt.ingest_direct_evidence(
            [
                {"key": "drone.level", "value": 156, "state_class": "MONOTONIC"},
                {"key": "upgrade_ore", "value": 112700, "state_class": "VOLATILE"},
            ],
            observed_at="2026-09-28T01:06:00-05:00",
        )
        snapshot = rt.durable_account_snapshot()

        fresh = RuntimeModel()
        fresh.load_durable_account_snapshot(snapshot)
        self.assertEqual(fresh.accounts["A"].facts["drone.level"], 156)
        self.assertEqual(fresh.accounts["A"].hot_cache["upgrade_ore"], 112700)
        self.assertEqual(fresh.accounts["A"].fact_metadata["upgrade_ore"]["state_class"], "VOLATILE")
        self.assertEqual(fresh.accounts["A"].last_updated, "2026-09-28T01:06:00-05:00")

    def test_ingestion_preserves_active_account_isolation(self):
        rt = self.durable_runtime("A")
        rt.ingest_direct_evidence(
            [{"key": "drone.level", "value": 156}],
            observed_at="2026-09-28T01:07:00-05:00",
        )
        rt.create_account("B")
        rt.persistence_mode = "DURABLE"
        rt.ingest_direct_evidence(
            [{"key": "drone.level", "value": 140}],
            observed_at="2026-09-28T01:08:00-05:00",
        )
        self.assertEqual(rt.accounts["A"].facts["drone.level"], 156)
        self.assertEqual(rt.accounts["B"].facts["drone.level"], 140)

    def test_public_contract_is_durability_first_and_sanitized(self):
        body = (ROOT / "contracts/evidence-ingestion.md").read_text(encoding="utf-8")
        for token in (
            "Task relevance must never determine persistence relevance",
            "observe",
            "persist",
            "reconcile",
            "verification-read",
            "RECOVERY_REQUIRED",
            "active_account_id",
            "shared GitHub Production",
        ):
            self.assertIn(token, body)
        # Actual private identity denylist values belong to private release validation.
        self.assertIn("No account values, screenshot content, account identifiers, provider-local references", body)
        self.assertNotRegex(body, r"(?i)\bserver\s*[:#]?\s*\d{3,}\b")
        self.assertNotRegex(body, r"(?i)\b(?:game_uid|uid)\s*[:=]\s*\d{6,}\b")


if __name__ == "__main__":
    unittest.main()
