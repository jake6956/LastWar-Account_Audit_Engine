"""Read-preflight regression coverage: no chat memory or Hot Cache fallback."""
import unittest
from pathlib import Path
from unittest.mock import patch
import reference_runtime
from reference_runtime import RuntimeModel

ROOT = Path(__file__).resolve().parents[1]
OLD = "2026-08-01T10:00:00-05:00"
NEW = "2026-10-12T10:00:00-05:00"
NOW = "2026-10-13T10:00:00-05:00"


class CanonicalReadPreflightTests(unittest.TestCase):
    def runtime(self):
        rt = RuntimeModel()
        rt.create_account("synthetic-A")
        rt.persistence_mode = "DURABLE"
        return rt

    def seeded_snapshot(self):
        rt = self.runtime()
        rt.ingest_direct_evidence([
            {"key": "squad.primary_power", "value": 42.0, "state_class": "VOLATILE"},
            {"key": "drone.level", "value": 177, "state_class": "MONOTONIC"},
        ], observed_at=NEW, source="screenshot")
        return rt.durable_account_snapshot()

    def test_new_session_reads_newer_canonical_not_old_memory_or_hot_cache(self):
        snapshot = self.seeded_snapshot()
        fresh = self.runtime()
        fresh.accounts["synthetic-A"].hot_cache["squad.primary_power"] = 31.0
        fresh.accounts["synthetic-A"].facts["drone.level"] = 150
        invoked = []
        def provider(account_id):
            invoked.append(account_id)
            return snapshot
        view = fresh.resolve_account_view(fetch_canonical=provider,
            required_keys=["squad.primary_power", "drone.level"], now=NOW, max_volatile_age_hours=48)
        self.assertEqual(invoked, ["synthetic-A"])
        self.assertEqual(view["status"], "VERIFIED")
        self.assertEqual(view["fields"]["squad.primary_power"]["value"], 42.0)
        self.assertEqual(view["fields"]["drone.level"]["value"], 177)
        self.assertEqual(view["fields"]["drone.level"]["observed_at"], NEW)

    def test_dedicated_domain_record_beats_same_day_preset_description(self):
        snapshot = self.seeded_snapshot()
        # Same-day preset text is a non-authoritative projection, not a field source.
        snapshot["preset_notes"] = {"drone.level": 176, "updated_at": NEW}
        rt = self.runtime()
        view = rt.resolve_account_view(
            fetch_canonical=lambda _: snapshot, required_keys=["drone.level"])
        self.assertEqual(view["fields"]["drone.level"]["value"], 177)
        source_contract = (ROOT / "engine/modules/core/state-freshness.txt").read_text(encoding="utf-8")
        self.assertIn("DOMAIN OWNERSHIP PRECEDENCE", source_contract)
        self.assertIn("preset descriptions", source_contract)
        standalone = (ROOT / "engine/BOOTSTRAP_FULL.txt").read_text(encoding="utf-8")
        self.assertIn("Authoritative domain owner records outrank", standalone)

    def test_provider_error_does_not_silently_use_old_cache(self):
        rt = self.runtime()
        rt.accounts["synthetic-A"].facts["drone.level"] = 100
        def fail(_):
            raise OSError("simulated provider outage")
        view = rt.resolve_account_view(fetch_canonical=fail, required_keys=["drone.level"])
        self.assertEqual(view["status"], "NOT_VERIFIED")
        self.assertNotIn("drone.level", view["fields"])

    def test_wrong_account_cannot_satisfy_preflight(self):
        rt = self.runtime()
        view = rt.resolve_account_view(
            fetch_canonical=lambda _: {"account_id": "synthetic-B", "facts": {"drone.level": 300}},
            required_keys=["drone.level"])
        self.assertEqual(view["status"], "NOT_VERIFIED")
        self.assertIn("mismatch", view["reason"])

    def test_newer_direct_field_overrides_only_that_field(self):
        rt = self.runtime()
        view = rt.resolve_account_view(
            fetch_canonical=lambda _: self.seeded_snapshot(),
            required_keys=["squad.primary_power", "drone.level"],
            session_observations=[{"key": "drone.level", "value": 178, "observed_at": NOW, "source": "direct"}],
            now=NOW, max_volatile_age_hours=48)
        self.assertEqual(view["fields"]["drone.level"]["value"], 178)
        self.assertEqual(view["fields"]["squad.primary_power"]["value"], 42.0)

    def test_older_direct_update_does_not_rewind_state(self):
        rt = self.runtime()
        view = rt.resolve_account_view(
            fetch_canonical=lambda _: self.seeded_snapshot(),
            required_keys=["drone.level"],
            session_observations=[{"key": "drone.level", "value": 150, "observed_at": OLD, "source": "direct"}])
        self.assertEqual(view["fields"]["drone.level"]["value"], 177)

    def test_same_time_contradiction_is_quarantined(self):
        rt = self.runtime()
        view = rt.resolve_account_view(
            fetch_canonical=lambda _: self.seeded_snapshot(),
            required_keys=["drone.level"],
            session_observations=[{"key": "drone.level", "value": 200, "observed_at": NEW, "source": "screenshot"}])
        self.assertEqual(view["fields"]["drone.level"]["status"], "CONFLICT")
        self.assertEqual(view["status"], "PARTIAL")

    def test_volatile_field_ages_without_rewriting_monotonic(self):
        rt = self.runtime()
        view = rt.resolve_account_view(
            fetch_canonical=lambda _: self.seeded_snapshot(),
            required_keys=["squad.primary_power", "drone.level"],
            now=NOW, max_volatile_age_hours=12)
        self.assertEqual(view["fields"]["squad.primary_power"]["status"], "STALE")
        self.assertEqual(view["fields"]["drone.level"]["status"], "VERIFIED_OBSERVED")

    def test_legacy_value_without_provenance_is_not_claimed_current(self):
        rt = self.runtime()
        view = rt.resolve_account_view(
            fetch_canonical=lambda _: {"account_id": "synthetic-A", "facts": {"drone.level": 155}},
            required_keys=["drone.level"])
        self.assertEqual(view["fields"]["drone.level"]["status"], "HISTORICAL_UNVERIFIED")

    def test_advisory_and_missing_canonical_provenance_are_not_verified(self):
        for source in ("community", "official_wiki", "model_memory", None):
            with self.subTest(source=source):
                snapshot = self.seeded_snapshot()
                snapshot["fact_metadata"]["drone.level"]["source"] = source
                view = self.runtime().resolve_account_view(
                    fetch_canonical=lambda _: snapshot, required_keys=["drone.level"])
                self.assertEqual(view["status"], "PARTIAL")
                self.assertEqual(view["fields"]["drone.level"]["status"], "HISTORICAL_UNVERIFIED")

    def test_out_of_scope_or_unsupported_session_evidence_cannot_override(self):
        for invalid in ({"account_id": "synthetic-B"}, {"ambiguous": True},
                        {"supported": False}, {"decorative": True}, {"source": "community"},
                        {"confidence": "LOW"}):
            with self.subTest(invalid=invalid):
                rt = self.runtime()
                observation = {"key": "drone.level", "value": 999, "observed_at": NOW,
                               "source": "direct", **invalid}
                view = rt.resolve_account_view(fetch_canonical=lambda _: self.seeded_snapshot(),
                    required_keys=["drone.level"], session_observations=[observation])
                self.assertEqual(view["fields"]["drone.level"]["value"], 177)

    def test_monotonic_reset_admission_matches_ingestion(self):
        for reset in (False, "true", True):
            with self.subTest(reset=reset):
                rt = self.runtime()
                rt.ingest_direct_evidence([{"key": "drone.level", "value": 177}], observed_at=NEW)
                before = rt.durable_account_snapshot()
                obs = {"key": "drone.level", "value": 150, "source": "direct", "observed_at": NOW,
                       "reset_confirmed": reset}
                view = rt.resolve_account_view(fetch_canonical=lambda _: before,
                    required_keys=["drone.level"], session_observations=[obs], now=NOW)
                self.assertEqual(rt.durable_account_snapshot(), before)  # read is not a write receipt
                write = rt.ingest_direct_evidence([obs], observed_at=NOW)
                field = view["fields"]["drone.level"]
                self.assertEqual(write["committed"], reset is True)
                self.assertEqual(field["status"], "VERIFIED_OBSERVED" if reset is True else "CONFLICT")
                self.assertEqual(field["value"], rt.accounts["synthetic-A"].facts["drone.level"])

    def test_malformed_naive_and_future_observation_times_fail_closed(self):
        for timestamp in ("garbage", "2026-10-12", "2026-10-12T10:00:00", 123,
                          "2026-10-14T10:00:00-05:00"):
            with self.subTest(timestamp=timestamp):
                snapshot = self.seeded_snapshot()
                snapshot["fact_metadata"]["squad.primary_power"]["observed_at"] = timestamp
                view = self.runtime().resolve_account_view(fetch_canonical=lambda _: snapshot,
                    required_keys=["squad.primary_power", "drone.level"], now=NOW, max_volatile_age_hours=48)
                self.assertEqual(view["status"], "PARTIAL")
                self.assertEqual(view["fields"]["squad.primary_power"]["status"], "HISTORICAL_UNVERIFIED")
                self.assertEqual(view["fields"]["drone.level"]["status"], "VERIFIED_OBSERVED")

    def test_bad_session_time_cannot_certify_new_value(self):
        for timestamp in ("invalid", "2026-10-12T10:00:00", "2026-10-14T10:00:00-05:00"):
            with self.subTest(timestamp=timestamp):
                view = self.runtime().resolve_account_view(fetch_canonical=lambda _: self.seeded_snapshot(),
                    required_keys=["drone.level"], session_observations=[{"key": "drone.level", "value": 200,
                    "observed_at": timestamp, "source": "direct"}], now=NOW)
                self.assertEqual(view["status"], "PARTIAL")
                self.assertEqual(view["fields"]["drone.level"]["value"], 177)

    def test_volatile_requires_a_valid_decision_clock(self):
        for clock in (None, "bad", "2026-10-13T10:00:00"):
            with self.subTest(clock=clock):
                view = self.runtime().resolve_account_view(fetch_canonical=lambda _: self.seeded_snapshot(),
                    required_keys=["squad.primary_power"], now=clock)
                self.assertNotEqual(view["status"], "VERIFIED")

    def test_legitimate_direct_sources_and_volatile_decrease_remain_usable(self):
        for source in ("user_correction", "in_game", "battle_report", "video", "recording", "document_evidence"):
            with self.subTest(source=source):
                view = self.runtime().resolve_account_view(fetch_canonical=lambda _: self.seeded_snapshot(),
                    required_keys=["squad.primary_power"], session_observations=[{"key": "squad.primary_power",
                    "value": 10, "observed_at": NOW, "source": source}], now=NOW)
                self.assertEqual(view["status"], "VERIFIED")
                self.assertEqual(view["fields"]["squad.primary_power"]["value"], 10)

    def test_field_classification_cannot_bypass_freshness_or_reset(self):
        snapshot = self.seeded_snapshot()
        snapshot["fact_metadata"]["squad.primary_power"].pop("state_class")
        rt = self.runtime()
        view = rt.resolve_account_view(fetch_canonical=lambda _: snapshot,
            required_keys=["squad.primary_power"], now=NOW)
        self.assertEqual(view["fields"]["squad.primary_power"]["status"], "HISTORICAL_UNVERIFIED")
        view = rt.resolve_account_view(fetch_canonical=lambda _: snapshot, required_keys=["drone.level"],
            session_observations=[{"key": "drone.level", "value": 178, "source": "direct",
                "observed_at": NOW, "state_class": "VOLATILE"}])
        self.assertEqual(view["fields"]["drone.level"]["status"], "CONFLICT")

    def test_account_switch_during_read_invalidates_snapshot(self):
        rt = self.runtime()
        rt.create_account("synthetic-B", activate=False)
        def provider(_):
            rt.switch_account("synthetic-B")
            return self.seeded_snapshot()
        view = rt.resolve_account_view(fetch_canonical=provider, required_keys=["drone.level"])
        self.assertEqual(view["status"], "NOT_VERIFIED")
        self.assertEqual(view["fields"], {})

    def test_equal_instant_in_different_offsets_remains_conflict(self):
        view = self.runtime().resolve_account_view(fetch_canonical=lambda _: self.seeded_snapshot(),
            required_keys=["drone.level"], session_observations=[{"key": "drone.level", "value": 180,
                "source": "direct", "observed_at": "2026-10-12T15:00:00+00:00"}])
        self.assertEqual(view["fields"]["drone.level"]["status"], "CONFLICT")

    def test_malformed_prior_chronology_requires_reconciliation_before_override(self):
        rt = self.runtime()
        rt.ingest_direct_evidence([{"key": "drone.level", "value": 177}], observed_at=NEW)
        rt.accounts["synthetic-A"].fact_metadata["drone.level"]["observed_at"] = "invalid"
        before = rt.durable_account_snapshot()
        observation = {"key": "drone.level", "value": 178, "observed_at": NOW, "source": "direct"}
        view = rt.resolve_account_view(fetch_canonical=lambda _: before, required_keys=["drone.level"],
            session_observations=[observation], now=NOW)
        write = rt.ingest_direct_evidence([observation], observed_at=NOW, now=NOW)
        self.assertEqual(view["fields"]["drone.level"]["status"], "CONFLICT")
        self.assertIn("drone.level", write["quarantined_keys"])
        self.assertEqual(rt.durable_account_snapshot(), before)

    def test_batch_conflict_cannot_be_current_in_either_path(self):
        for first, second in ((178, 179), (179, 178)):
            with self.subTest(first=first, second=second):
                rt = RuntimeModel()
                rt.load_durable_account_snapshot(self.seeded_snapshot())
                before = rt.durable_account_snapshot()
                evidence = [
                    {"key": "drone.level", "value": first, "source": "screenshot", "observed_at": NOW},
                    {"key": "drone.level", "value": second, "source": "screenshot", "observed_at": NOW},
                    {"key": "squad.primary_power", "value": 43.0, "source": "screenshot", "observed_at": NOW},
                ]
                view = rt.resolve_account_view(fetch_canonical=lambda _: before,
                    required_keys=["drone.level", "squad.primary_power"], session_observations=evidence, now=NOW)
                self.assertEqual(view["fields"]["drone.level"]["status"], "CONFLICT")
                self.assertEqual(view["fields"]["squad.primary_power"]["status"], "VERIFIED_OBSERVED")
                self.assertEqual(rt.durable_account_snapshot(), before)
                write = rt.ingest_direct_evidence(evidence, observed_at=NOW, source="screenshot", now=NOW)
                self.assertIn("drone.level", write["quarantined_keys"])
                self.assertEqual(write["persisted_keys"], ["squad.primary_power"])
                self.assertEqual(rt.accounts["synthetic-A"].facts["drone.level"], 177)
                self.assertEqual(rt.accounts["synthetic-A"].facts["squad.primary_power"], 43.0)

    def test_scoped_batch_admission_is_linear_and_one_provider_read(self):
        n = 240
        keys = [f"synthetic.field.{i}" for i in range(n)]
        snapshot = {"account_id": "synthetic-A", "facts": dict.fromkeys(keys, 1),
                    "fact_metadata": {k: {"state_class": "MONOTONIC", "source": "direct",
                        "confidence": "HIGH", "observed_at": NEW} for k in keys}}
        observations = [{"key": k, "value": 2, "source": "direct", "observed_at": NOW}
                        for k in keys]
        # A repeated field request must not multiply reconciliation work.
        calls = []
        def provider(account):
            calls.append(account)
            return snapshot
        with patch.object(reference_runtime, "clear_account_observation",
                          wraps=reference_runtime.clear_account_observation) as admit:
            view = self.runtime().resolve_account_view(fetch_canonical=provider,
                required_keys=keys + keys, session_observations=observations, now=NOW)
        self.assertEqual(calls, ["synthetic-A"])
        self.assertEqual(admit.call_count, n)
        self.assertEqual(view["status"], "VERIFIED")
        self.assertEqual(list(view["fields"]), keys)
        self.assertTrue(all(f["value"] == 2 for f in view["fields"].values()))

    def test_indexed_batch_preserves_conflicts_and_unaffected_fields(self):
        snapshot = self.seeded_snapshot()
        observations = [
            {"key": "drone.level", "value": 178, "source": "direct", "observed_at": NOW},
            {"key": "squad.primary_power", "value": 41.0, "source": "direct", "observed_at": NOW},
            {"key": "drone.level", "value": 179, "source": "direct", "observed_at": NOW},
            {"key": "squad.primary_power", "value": 999, "source": "direct", "observed_at": NOW,
             "account_id": "synthetic-B"},
            {"key": "unknown.field", "value": 1, "source": "direct", "observed_at": NOW},
        ]
        for evidence in (observations, list(reversed(observations))):
            view = self.runtime().resolve_account_view(fetch_canonical=lambda _: snapshot,
                required_keys=["drone.level", "squad.primary_power", "unknown.field"],
                session_observations=evidence, now=NOW)
            self.assertEqual(view["status"], "PARTIAL")
            self.assertEqual(view["fields"]["drone.level"]["status"], "CONFLICT")
            self.assertEqual(view["fields"]["squad.primary_power"]["value"], 41.0)
            self.assertEqual(view["fields"]["squad.primary_power"]["status"], "VERIFIED_OBSERVED")
            self.assertEqual(view["fields"]["unknown.field"]["status"], "NOT_VERIFIED")

    def test_same_turn_verified_field_set_is_exact_bounded_projection(self):
        owner = (ROOT / "engine/modules/core/state-freshness.txt").read_text(encoding="utf-8")
        full = (ROOT / "engine/BOOTSTRAP_FULL.txt").read_text(encoding="utf-8")
        section = owner.split("\nCANONICAL READ PREFLIGHT — ALL ACCOUNT-SPECIFIC OUTPUT\n", 1)[1].split("\nDOMAIN OWNERSHIP PRECEDENCE\n", 1)[0].strip()
        self.assertEqual(full.count(section), 1)
        for clause in ("Same turn", "batch scoped reads where supported", "fetch missing scopes",
                       "Re-read affected scopes after writes, recovery, revision drift or uncertain continuity",
                       "turn/account/provider/engine/schema change or interruption", "Reconcile new evidence",
                       "reassess freshness and transaction evidence at decision time", "Never infer atomicity/revisions or trust cross-turn cache"):
            self.assertIn(clause, section)

    def test_shared_admission_section_is_exact_standalone_projection(self):
        owner = (ROOT / "engine/modules/core/state-freshness.txt").read_text(encoding="utf-8")
        standalone = (ROOT / "engine/BOOTSTRAP_FULL.txt").read_text(encoding="utf-8")
        section = owner.split("\nOBSERVATION ADMISSION\n", 1)[1].split("\nCANONICAL READ PREFLIGHT", 1)[0].rstrip()
        self.assertEqual(standalone.count("OBSERVATION ADMISSION\n" + section), 1)

    def test_standalone_and_modular_contain_same_guardrail(self):
        module = (ROOT / "engine/modules/core/state-freshness.txt").read_text(encoding="utf-8")
        bootstrap = (ROOT / "engine/modules/release/bootstrap.txt").read_text(encoding="utf-8")
        standalone = (ROOT / "engine/BOOTSTRAP_FULL.txt").read_text(encoding="utf-8")
        for token in ("CANONICAL READ PREFLIGHT", "active_account_id", "NOT VERIFIED"):
            self.assertIn(token, module)
            self.assertIn(token, standalone)
        self.assertIn("CANONICAL READ PREFLIGHT", bootstrap)
        self.assertIn("Before any account-specific summary", standalone)


if __name__ == "__main__":
    unittest.main()
