"""Adversarial deterministic reference tests (NOT a live LLM behavior harness)."""
import unittest
from reference_runtime import RuntimeModel
class EvidenceAuthorityHardeningTests(unittest.TestCase):
    def runtime(self):
        r=RuntimeModel();r.create_account("synthetic");r.persistence_mode="DURABLE";return r
    def seed(self,r,value=150,kind="MONOTONIC"):
        r.ingest_direct_evidence([{"key":"metric","value":value,"state_class":kind}],observed_at="2026-12-09T12:00:00-06:00",source="screenshot")
    def test_older_capture_never_rolls_back(self):
        r=self.runtime();self.seed(r)
        before=r.durable_account_snapshot()
        result=r.ingest_direct_evidence([{"key":"metric","value":140,"state_class":"MONOTONIC"}],observed_at="2026-12-08T12:00:00-06:00",source="screenshot")
        self.assertEqual(r.accounts["synthetic"].facts["metric"],150)
        self.assertIn("metric",result["skipped_keys"])
        self.assertEqual(before,r.durable_account_snapshot())
    def test_equal_timestamp_conflict_quarantined(self):
        r=self.runtime();self.seed(r)
        result=r.ingest_direct_evidence([{"key":"metric","value":151}],observed_at="2026-12-09T12:00:00-06:00")
        self.assertFalse(result["committed"])
        self.assertIn("metric",result["quarantined_keys"])
        self.assertEqual(r.accounts["synthetic"].facts["metric"],150)
    def test_monotonic_decrease_requires_confirmed_reset(self):
        r=self.runtime();self.seed(r)
        bad=r.ingest_direct_evidence([{"key":"metric","value":140}],observed_at="2026-12-10T12:00:00-06:00")
        self.assertIn("metric",bad["quarantined_keys"])
        self.assertEqual(r.accounts["synthetic"].facts["metric"],150)
        good=r.ingest_direct_evidence([{"key":"metric","value":140,"reset_confirmed":True}],observed_at="2026-12-10T12:00:00-06:00")
        self.assertTrue(good["committed"]);self.assertEqual(r.accounts["synthetic"].facts["metric"],140)
    def test_newer_volatile_balance_can_decrease(self):
        r=self.runtime();self.seed(r,150,"VOLATILE")
        r.ingest_direct_evidence([{"key":"metric","value":10,"state_class":"VOLATILE"}],observed_at="2026-12-10T12:00:00-06:00")
        self.assertEqual(r.accounts["synthetic"].facts["metric"],10)
    def test_external_official_and_community_are_readonly_advice(self):
        r=self.runtime();self.seed(r)
        snapshot=r.durable_account_snapshot()
        for source in ("official_wiki","publisher","community","external","AI_inference"):
            with self.subTest(source=source),self.assertRaises(ValueError):
                r.ingest_direct_evidence([{"key":"metric","value":1000}],observed_at="2026-12-10T12:00:00-06:00",source=source)
        self.assertEqual(snapshot,r.durable_account_snapshot())
    def test_same_batch_conflicting_values_cannot_commit(self):
        r=self.runtime()
        out=r.ingest_direct_evidence([{"key":"metric","value":15},{"key":"metric","value":16}],observed_at="2026-12-10T12:00:00-06:00")
        self.assertFalse(out["committed"]);self.assertNotIn("metric",r.accounts["synthetic"].facts)
    def test_same_batch_other_valid_field_persists(self):
        r=self.runtime()
        out=r.ingest_direct_evidence([{"key":"metric","value":15},{"key":"metric","value":16},{"key":"other","value":99}],observed_at="2026-12-10T12:00:00-06:00")
        self.assertEqual(out["persisted_keys"],["other"]);self.assertIn("metric",out["quarantined_keys"])
        self.assertEqual(r.accounts["synthetic"].facts["other"],99)
    def test_cross_account_observation_cannot_mutate_active_account(self):
        r=self.runtime();self.seed(r);before=r.durable_account_snapshot()
        out=r.ingest_direct_evidence([{"key":"metric","value":200,"account_id":"other-synthetic"}],observed_at="2026-12-10T12:00:00-06:00")
        self.assertEqual(out["persisted_keys"],[])
        self.assertEqual(before,r.durable_account_snapshot())
    def test_invalid_timestamp_rejected_before_any_write(self):
        for timestamp in ("garbage", "2026-12-10", "2026-12-10T12:00:00", 123):
            with self.subTest(timestamp=timestamp):
                r=self.runtime();before=r.durable_account_snapshot()
                with self.assertRaises(ValueError):
                    r.ingest_direct_evidence([{"key":"metric","value":150}],observed_at=timestamp)
                self.assertEqual(before,r.durable_account_snapshot())
    def test_reclassification_cannot_bypass_monotonicity(self):
        r=self.runtime();self.seed(r);before=r.durable_account_snapshot()
        out=r.ingest_direct_evidence([{"key":"metric","value":151,"state_class":"VOLATILE"}],observed_at="2026-12-10T12:00:00-06:00")
        self.assertIn("metric",out["quarantined_keys"])
        self.assertEqual(before,r.durable_account_snapshot())
    def test_future_observation_rejected_when_decision_time_known(self):
        r=self.runtime();before=r.durable_account_snapshot()
        with self.assertRaises(ValueError):
            r.ingest_direct_evidence([{"key":"metric","value":150}],observed_at="2026-12-11T12:00:00-06:00",now="2026-12-10T12:00:00-06:00")
        self.assertEqual(before,r.durable_account_snapshot())
    def test_batch_cannot_launder_external_provenance_or_conflicting_class(self):
        r=self.runtime();before=r.durable_account_snapshot()
        out=r.ingest_direct_evidence([{"key":"metric","value":150,"state_class":"VOLATILE"},{"key":"metric","value":150,"state_class":"MONOTONIC"},{"key":"external","value":200,"source":"community"}],observed_at="2026-12-10T12:00:00-06:00")
        self.assertEqual(out["persisted_keys"],[])
        self.assertIn("metric",out["quarantined_keys"])
        self.assertEqual(before,r.durable_account_snapshot())
if __name__=="__main__":unittest.main()
