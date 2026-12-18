"""Synthetic observation-admission witness, not a live host or game test."""
import unittest

from reference_runtime import RuntimeModel

OLD = "2026-01-01T10:00:00+00:00"
OBSERVED = "2026-01-01T11:00:00+00:00"
SAME_INSTANT = "2026-01-01T05:00:00-06:00"
NOW = "2026-01-01T11:05:00+00:00"
KEY = "synthetic.upgrade_ore"
OTHER = "synthetic.skill_medals"
COST = 100  # invented for affordability demonstration only


def runtime():
    model = RuntimeModel()
    model.create_account("synthetic-test-A")
    model.persistence_mode = "DURABLE"
    return model


def observation(confidence, value=120, **extra):
    return {
        "key": KEY, "value": value, "state_class": "VOLATILE",
        "confidence": confidence, "source": "screenshot",
        "observed_at": OBSERVED, **extra,
    }


def view(snapshot, session_observations=None):
    return runtime().resolve_account_view(
        fetch_canonical=lambda _: snapshot, required_keys=[KEY],
        session_observations=session_observations, now=NOW,
        max_volatile_age_hours=1,
    )


def affordability(result):
    field = result["fields"][KEY]
    if field["status"] != "VERIFIED_OBSERVED":
        return "BALANCE_EVIDENCE_REQUIRED"
    return "AFFORDABLE" if field["value"] >= COST else "INSUFFICIENT"


class EqualObservationConfidenceTests(unittest.TestCase):
    def test_order_cannot_erase_verified_balance_from_same_capture(self):
        for order in (("LOW", "HIGH"), ("HIGH", "LOW")):
            with self.subTest(order=order):
                model = runtime()
                model.ingest_direct_evidence(
                    [observation("HIGH", 90, observed_at=OLD)], observed_at=OLD,
                    source="screenshot", now=NOW)
                evidence = [observation(c) for c in order]
                before = model.durable_account_snapshot()
                self.assertEqual(affordability(view(before, evidence)), "AFFORDABLE")
                receipt = model.ingest_direct_evidence(
                    evidence, observed_at=OBSERVED, source="screenshot", now=NOW)
                self.assertTrue(receipt["committed"])
                self.assertEqual(receipt["persisted_keys"], [KEY])
                current = model.durable_account_snapshot()
                self.assertEqual(current["fact_metadata"][KEY]["confidence"], "HIGH")
                self.assertEqual(affordability(view(current)), "AFFORDABLE")

    def test_weaker_replay_does_not_downgrade_same_observation(self):
        for timestamp in (OBSERVED, SAME_INSTANT):
            with self.subTest(timestamp=timestamp):
                model = runtime()
                model.ingest_direct_evidence([observation("HIGH")],
                    observed_at=OBSERVED, source="screenshot", now=NOW)
                before = model.durable_account_snapshot()
                receipt = model.ingest_direct_evidence([
                    observation("LOW", observed_at=timestamp)],
                    observed_at=timestamp, source="screenshot", now=NOW)
                self.assertTrue(receipt["committed"])
                self.assertEqual(receipt["persisted_keys"], [])
                self.assertEqual(model.durable_account_snapshot(), before)
                self.assertEqual(affordability(view(before)), "AFFORDABLE")

    def test_already_recorded_weak_value_can_be_upgraded_in_duplicate_batch(self):
        model = runtime()
        model.ingest_direct_evidence([observation("LOW")],
            observed_at=OBSERVED, source="screenshot", now=NOW)
        receipt = model.ingest_direct_evidence([observation("LOW"), observation("HIGH")],
            observed_at=OBSERVED, source="screenshot", now=NOW)
        self.assertTrue(receipt["committed"])
        self.assertEqual(receipt["persisted_keys"], [KEY])
        self.assertEqual(affordability(view(model.durable_account_snapshot())), "AFFORDABLE")

    def test_conflicting_values_still_quarantine_and_other_fact_commits(self):
        model = runtime()
        model.ingest_direct_evidence([observation("HIGH", 90, observed_at=OLD)],
            observed_at=OLD, source="screenshot", now=NOW)
        receipt = model.ingest_direct_evidence([
            observation("LOW"), observation("HIGH"), observation("HIGH", 121),
            {"key": OTHER, "value": 7, "state_class": "VOLATILE"},
        ], observed_at=OBSERVED, source="screenshot", now=NOW)
        self.assertIn(KEY, receipt["quarantined_keys"])
        self.assertEqual(receipt["persisted_keys"], [OTHER])
        self.assertEqual(model.accounts["synthetic-test-A"].facts[KEY], 90)
        self.assertEqual(model.accounts["synthetic-test-A"].facts[OTHER], 7)

    def test_equivalent_value_but_conflicting_class_still_quarantines(self):
        model = runtime()
        model.ingest_direct_evidence([observation("HIGH")],
            observed_at=OBSERVED, source="screenshot", now=NOW)
        before = model.durable_account_snapshot()
        receipt = model.ingest_direct_evidence([
            observation("LOW", state_class="MONOTONIC")],
            observed_at=OBSERVED, source="screenshot", now=NOW)
        self.assertIn(KEY, receipt["quarantined_keys"])
        self.assertEqual(model.durable_account_snapshot(), before)


    def test_unsupported_high_duplicate_does_not_manufacture_confidence(self):
        model = runtime()
        receipt = model.ingest_direct_evidence([
            observation("LOW"), observation("HIGH", supported=False)],
            observed_at=OBSERVED, source="screenshot", now=NOW)
        self.assertTrue(receipt["committed"])
        self.assertEqual(model.durable_account_snapshot()["fact_metadata"][KEY]["confidence"], "LOW")
        self.assertEqual(affordability(view(model.durable_account_snapshot())), "BALANCE_EVIDENCE_REQUIRED")

    def test_newer_high_balance_still_replaces_older_high(self):
        model = runtime()
        model.ingest_direct_evidence([observation("HIGH", 120, observed_at=OLD)],
            observed_at=OLD, source="screenshot", now=NOW)
        receipt = model.ingest_direct_evidence([observation("HIGH", 90)],
            observed_at=OBSERVED, source="screenshot", now=NOW)
        self.assertTrue(receipt["committed"])
        self.assertEqual(affordability(view(model.durable_account_snapshot())), "INSUFFICIENT")


if __name__ == "__main__":
    unittest.main()
