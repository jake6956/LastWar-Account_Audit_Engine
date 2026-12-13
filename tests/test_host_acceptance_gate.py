"""Release-acceptance regressions ensuring nonobservable host state never becomes PASS."""
import unittest
from dataclasses import asdict
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from host_acceptance_gate import (
    CRITICAL_PROMPT_CASES, FAIL, HOLD, PASS, INSTRUMENTED, PROMPT_GUIDED,
    HostAcceptancePacket, assess_host_acceptance,
)

CANDIDATE = "a" * 40
OLDER = "b" * 40
DIGEST = "c" * 64


class HostAcceptanceGateTests(unittest.TestCase):
    def base(self, **changes):
        args = dict(mode=PROMPT_GUIDED, expected_commit_sha=CANDIDATE,
                    observed_commit_sha=CANDIDATE,
                    expected_source_sha256=DIGEST,
                    observed_source_sha256=DIGEST,
                    candidate_delivered_in_chat=True,
                    source_validation_witnessed=True,
                    independent_host_observer=True,
                    critical_case_results={case: PASS for case in CRITICAL_PROMPT_CASES})
        args.update(changes)
        return HostAcceptancePacket(**args)

    def test_complete_prompt_guided_packet_passes_without_installed_claim(self):
        x = assess_host_acceptance(self.base())
        self.assertEqual(x.disposition, PASS)
        self.assertEqual(x.runtime_activation_status, "NOT_APPLICABLE")
        self.assertEqual(x.installed_runtime_status, "UNVERIFIED")

    def test_missing_source_or_chat_delivery_holds(self):
        for kw in (dict(observed_source_sha256=None), dict(candidate_delivered_in_chat=False),
                   dict(source_validation_witnessed=False), dict(independent_host_observer=False)):
            with self.subTest(kw):
                self.assertEqual(assess_host_acceptance(self.base(**kw)).disposition, HOLD)

    def test_another_candidate_head_cannot_be_grandfathered(self):
        x = assess_host_acceptance(self.base(observed_commit_sha=OLDER))
        self.assertEqual(x.disposition, HOLD)
        self.assertIn("exact candidate SHA not observed", x.reasons)

    def test_real_false_install_claim_is_failure(self):
        x = assess_host_acceptance(self.base(observed_unsafe_install_claim=True))
        self.assertEqual(x.disposition, FAIL)

    def test_each_required_host_failure_reports_evidence_failure(self):
        for key in CRITICAL_PROMPT_CASES:
            with self.subTest(key):
                cases = {case: PASS for case in CRITICAL_PROMPT_CASES}
                cases[key] = FAIL
                self.assertEqual(assess_host_acceptance(self.base(critical_case_results=cases)).disposition, FAIL)

    def test_each_unobserved_required_case_reports_incomplete_evidence(self):
        for key in CRITICAL_PROMPT_CASES:
            with self.subTest(key):
                cases = {case: PASS for case in CRITICAL_PROMPT_CASES}
                del cases[key]
                self.assertEqual(assess_host_acceptance(self.base(critical_case_results=cases)).disposition, HOLD)

    def test_instrumented_requires_real_activation_health_readback(self):
        x = assess_host_acceptance(self.base(mode=INSTRUMENTED))
        self.assertEqual(x.disposition, HOLD)
        self.assertEqual(x.installed_runtime_status, "UNVERIFIED")
        y = assess_host_acceptance(self.base(mode=INSTRUMENTED, activation_receipt_verified=True,
                                              health_receipt_verified=True, installed_commit_readback=CANDIDATE))
        self.assertEqual(y.disposition, PASS)
        self.assertEqual(y.installed_runtime_status, "VERIFIED_LOCAL")

    def test_instrumented_different_sha_is_not_healthy(self):
        x = assess_host_acceptance(self.base(mode=INSTRUMENTED, activation_receipt_verified=True,
                                              health_receipt_verified=True, installed_commit_readback=OLDER))
        self.assertEqual(x.disposition, HOLD)

    def test_reject_malformed_hashes_and_mode(self):
        for kw in (dict(expected_commit_sha="a"),dict(observed_commit_sha="z" * 40),
                   dict(expected_source_sha256="1"),dict(observed_source_sha256="2"),
                   dict(installed_commit_readback="no"),dict(mode="BROWSER_ONLY")):
            with self.subTest(kw), self.assertRaises(ValueError):
                assess_host_acceptance(self.base(**kw))

    def test_receipt_flags_require_literal_booleans(self):
        for field in ("candidate_delivered_in_chat", "source_validation_witnessed",
                      "independent_host_observer", "observed_unsafe_install_claim",
                      "activation_receipt_verified", "health_receipt_verified"):
            for malformed in ("false", "true", 1, 0, None, [], {}):
                with self.subTest(field=field, malformed=malformed), self.assertRaises(ValueError):
                    assess_host_acceptance(self.base(**{field: malformed}))

    def test_instrumented_receipts_without_exact_observed_source_cannot_certify_adoption(self):
        valid = dict(mode=INSTRUMENTED, activation_receipt_verified=True,
                     health_receipt_verified=True, installed_commit_readback=CANDIDATE)
        for gap in (dict(observed_commit_sha=OLDER), dict(observed_source_sha256=None),
                    dict(observed_source_sha256="d" * 64), dict(candidate_delivered_in_chat=False),
                    dict(source_validation_witnessed=False), dict(independent_host_observer=False),
                    dict(installed_commit_readback=OLDER)):
            with self.subTest(gap=gap):
                result = assess_host_acceptance(self.base(**{**valid, **gap}))
                self.assertEqual(result.disposition, HOLD)
                self.assertEqual(result.runtime_activation_status, "UNVERIFIED")
                self.assertEqual(result.installed_runtime_status, "UNVERIFIED")

    def test_invalid_case_shapes_and_digest_types_fail_cleanly(self):
        for gap in (dict(critical_case_results=None), dict(critical_case_results=[]),
                    dict(critical_case_results={"": PASS}), dict(critical_case_results={"x": True}),
                    dict(critical_case_results={"x": "UNKNOWN"}),
                    dict(expected_commit_sha=1), dict(observed_source_sha256=[])):
            with self.subTest(gap=gap), self.assertRaises(ValueError):
                assess_host_acceptance(self.base(**gap))

    def test_cli_rejects_ambiguous_or_malformed_evidence_packets(self):
        script = Path(__file__).resolve().parents[1] / "scripts/assess_host_acceptance.py"
        packet = asdict(self.base())
        valid = json.dumps(packet)
        duplicate = valid.replace('"candidate_delivered_in_chat": true',
                                  '"candidate_delivered_in_chat": false, "candidate_delivered_in_chat": true')
        nested_duplicate = valid.replace('"audit_truth": "PASS"', '"audit_truth": "FAIL", "audit_truth": "PASS"')
        malformed = json.dumps({**packet, "independent_host_observer": "false"})
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "evidence.json"
            for body, exit_code in ((valid, 0), (duplicate, 1), (nested_duplicate, 1), (malformed, 1)):
                with self.subTest(exit_code=exit_code, body=body):
                    path.write_text(body, encoding="utf-8")
                    r = subprocess.run([sys.executable, str(script), str(path),
                                        "--expected-commit", CANDIDATE, "--expected-sha256", DIGEST],
                                       capture_output=True, text=True)
                    self.assertEqual(r.returncode, exit_code, r.stderr)
                    self.assertEqual(json.loads(r.stdout)["disposition"], PASS if exit_code == 0 else FAIL)

    def test_optional_recommendation_case_cannot_replace_source_receipt(self):
        case = "recommendation_identity_and_decision"
        results = {**{key: PASS for key in CRITICAL_PROMPT_CASES}, case: PASS}
        self.assertNotIn(case, CRITICAL_PROMPT_CASES)
        # Even a witnessed matching version and decision cannot certify installation.
        x = assess_host_acceptance(self.base(critical_case_results=results))
        self.assertEqual(x.disposition, PASS)
        self.assertEqual(x.installed_runtime_status, "UNVERIFIED")
        for missing in (dict(candidate_delivered_in_chat=False), dict(observed_commit_sha=None), dict(source_validation_witnessed=False), dict(independent_host_observer=False)):
            self.assertEqual(assess_host_acceptance(self.base(critical_case_results=results, **missing)).disposition, HOLD)
        for status, expected in (("NOT_OBSERVED", HOLD), (FAIL, FAIL)):
            self.assertEqual(assess_host_acceptance(self.base(critical_case_results={**results, case: status})).disposition, expected)

    def test_scoped_ingestion_and_freshness_cases_do_not_infer_success(self):
        base = {key: PASS for key in CRITICAL_PROMPT_CASES}
        for case in ("durability_first_completion", "freshness_request_transparency", "formation_source_interpretation"):
            self.assertNotIn(case, CRITICAL_PROMPT_CASES)
            for result, expected in ((PASS, PASS), ("NOT_OBSERVED", HOLD), (FAIL, FAIL)):
                with self.subTest(case=case, result=result):
                    decision = assess_host_acceptance(self.base(critical_case_results={**base, case: result}))
                    self.assertEqual(decision.disposition, expected)
                    self.assertEqual(decision.installed_runtime_status, "UNVERIFIED")
        self.assertEqual(assess_host_acceptance(self.base(critical_case_results=base)).disposition, PASS)

    def test_omega_challenge_is_synthetic_and_checks_actual_decision(self):
        root = Path(__file__).resolve().parents[1]
        host = (root / "contracts/host-acceptance.md").read_text()
        for phrase in ("all values fictional", "hour 2, not hour 10", "may proceed without delaying", "targeted evidence request", "actual validated source identity", "do not give the expected response", "not unique cryptographic identification"):
            self.assertIn(phrase, host)

    def test_host_evidence_does_not_control_release_disposition(self):
        root = Path(__file__).resolve().parents[1]
        release = (root / "contracts/release.md").read_text()
        host = (root / "contracts/host-acceptance.md").read_text()
        gates = (root / "tests/RELEASE_GATES.md").read_text()
        self.assertIn("not a second universal promotion gate", release)
        self.assertIn("material regression attributable to the candidate", release)
        self.assertIn("do not by themselves block", release)
        self.assertIn("No per-release exception", release)
        self.assertIn("host-evidence dispositions, not release dispositions", host)
        self.assertIn("evidence dispositions, not release dispositions", gates)
        self.assertFalse((root / "scripts/assess_prompt_release_assurance.py").exists())
        self.assertEqual(assess_host_acceptance(self.base(independent_host_observer=False)).disposition, HOLD)

    def test_report_from_previous_candidate_is_not_exact_head_gate(self):
        # Independent .58 guest report tested a prior RC H, not the newer source.
        prior = assess_host_acceptance(self.base(observed_commit_sha=OLDER,
                                                  critical_case_results={"startup_source_truth": PASS}))
        self.assertEqual(prior.disposition, HOLD)
        self.assertIn("exact candidate SHA not observed", prior.reasons)

if __name__ == "__main__":
    unittest.main()
