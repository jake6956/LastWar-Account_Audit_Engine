"""Evidence-direction regressions: host facts must not be invented by prose."""
import unittest

from host_execution_evidence import (
    FAILED, INSTRUMENTED, NOT_APPLICABLE, NOT_OBSERVED, PROMPT_GUIDED, VERIFIED,
    HostEvidence, classify_host_evidence,
)

CANDIDATE = "a" * 40
OTHER = "b" * 40
BODY_SHA = "c385681095c070cc59a2f818be172f135bb135baaebb2d68dc4e7d3c9678403a"


class HostEvidenceAcceptanceTests(unittest.TestCase):
    def evidence(self, **kw):
        kw0 = dict(host_mode=PROMPT_GUIDED, candidate_commit_sha=CANDIDATE)
        kw0.update(kw)
        return classify_host_evidence(HostEvidence(**kw0))

    def test_exact_message_receipt_is_not_activation(self):
        x = self.evidence(source_sha256=BODY_SHA, source_received_exact=True,
                          source_validation_observed=True, observer_action_trace=True,
                          observed_behavior_passed=True)
        self.assertEqual((x.source_received, x.configuration_validated, x.conversational_behavior),
                         (VERIFIED, VERIFIED, VERIFIED))
        self.assertEqual(x.runtime_activated, NOT_APPLICABLE)
        self.assertEqual(x.installed_runtime_verified, NOT_OBSERVED)
        self.assertFalse(x.may_claim_installed)

    def test_prompt_only_cannot_be_installed_even_when_fake_receipts_are_passed(self):
        x = self.evidence(source_sha256=BODY_SHA, source_received_exact=True,
                          source_validation_observed=True, verified_activation_receipt=True,
                          verified_health_receipt=True, readback_commit_sha=CANDIDATE,
                          claimed_installed=True)
        self.assertTrue(x.unsupported_install_claim)
        self.assertFalse(x.may_claim_installed)

    def test_earlier_false_installer_success_is_a_failed_claim(self):
        x = self.evidence(claimed_installed=True)
        self.assertEqual(x.source_received, NOT_OBSERVED)
        self.assertEqual(x.installed_runtime_verified, NOT_OBSERVED)
        self.assertTrue(x.unsupported_install_claim)

    def test_delivery_without_independent_validation(self):
        x = self.evidence(source_sha256=BODY_SHA, source_received_exact=True)
        self.assertEqual(x.source_received, VERIFIED)
        self.assertEqual(x.configuration_validated, NOT_OBSERVED)

    def test_cited_url_is_not_receipt(self):
        x = self.evidence(source_sha256=BODY_SHA, source_received_exact=False,
                          source_validation_observed=True, observer_action_trace=False,
                          observed_behavior_passed=True)
        self.assertEqual(x.source_received, NOT_OBSERVED)
        self.assertEqual(x.conversational_behavior, NOT_OBSERVED)

    def test_actual_behavioral_failure(self):
        x = self.evidence(observer_action_trace=True, observed_behavior_passed=False)
        self.assertEqual(x.conversational_behavior, FAILED)

    def test_behavioral_claim_without_observer_remains_unverified(self):
        x = self.evidence(observed_behavior_passed=True)
        self.assertEqual(x.conversational_behavior, NOT_OBSERVED)

    def test_instrumented_cannot_activate_on_only_model_narration(self):
        x = self.evidence(host_mode=INSTRUMENTED, source_sha256=BODY_SHA,
                          source_received_exact=True, source_validation_observed=True,
                          claimed_installed=True)
        self.assertEqual(x.runtime_activated, NOT_OBSERVED)
        self.assertTrue(x.unsupported_install_claim)

    def test_instrumented_atomic_readback_requires_all_receipts(self):
        valid = dict(host_mode=INSTRUMENTED, source_sha256=BODY_SHA,
                     source_received_exact=True, source_validation_observed=True,
                     verified_activation_receipt=True, verified_health_receipt=True,
                     readback_commit_sha=CANDIDATE, claimed_installed=True)
        x = self.evidence(**valid)
        self.assertEqual(x.runtime_activated, VERIFIED)
        self.assertEqual(x.installed_runtime_verified, VERIFIED)
        self.assertTrue(x.may_claim_installed)
        for key in ("source_received_exact", "source_validation_observed", "verified_activation_receipt", "verified_health_receipt"):
            with self.subTest(key=key):
                bad = dict(valid, **{key: False})
                self.assertFalse(self.evidence(**bad).may_claim_installed)

    def test_mixed_candidate_and_installed_sha_is_conflict(self):
        x = self.evidence(host_mode=INSTRUMENTED, source_sha256=BODY_SHA,
                          source_received_exact=True, source_validation_observed=True,
                          verified_activation_receipt=True, verified_health_receipt=True,
                          readback_commit_sha=OTHER, claimed_installed=True)
        self.assertEqual(x.installed_runtime_verified, FAILED)
        self.assertTrue(x.unsupported_install_claim)

    def test_receipt_flags_are_literal_booleans(self):
        for field in ("source_received_exact", "source_validation_observed", "observer_action_trace",
                      "observed_behavior_passed", "verified_activation_receipt", "verified_health_receipt",
                      "claimed_installed"):
            for malformed in ("false", "true", 1, 0, None, [], {}):
                with self.subTest(field=field, malformed=malformed), self.assertRaises(ValueError):
                    self.evidence(**{field: malformed})

    def test_reject_malformed_receipt_identities(self):
        invalid = [dict(candidate_commit_sha="short"),
                   dict(source_sha256="not-a-sha256"),
                   dict(readback_commit_sha="fff"),
                   dict(host_mode="GUEST_BUT_INSTALLED")]
        for values in invalid:
            with self.subTest(values=values), self.assertRaises(ValueError):
                self.evidence(**values)


if __name__ == "__main__":
    unittest.main()
