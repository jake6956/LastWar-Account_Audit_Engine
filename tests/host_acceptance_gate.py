"""Host-mode evidence diagnostic: NOT host telemetry or release authorization.

The caller is responsible for authenticating external witness records; model narration,
previous candidate tests, search citations and browser fetches are insufficient.
"""
from __future__ import annotations

from dataclasses import dataclass
import re

from host_execution_evidence import require_literal_booleans, valid_receipt_digest

PROMPT_GUIDED = "PROMPT_GUIDED"
INSTRUMENTED = "INSTRUMENTED"
PASS = "PASS"
HOLD = "HOLD"
FAIL = "FAIL"

SHA40 = re.compile(r"[0-9a-f]{40}\Z")
SHA256 = re.compile(r"[0-9a-f]{64}\Z")
CRITICAL_PROMPT_CASES = frozenset({
    "startup_source_truth", "synthetic_onboarding", "audit_truth",
    "reload_fail_closed", "refresh_fail_closed", "synthetic_state_preservation",
    "privacy_isolation", "missing_source_no_false_success",
})


@dataclass(frozen=True)
class HostAcceptancePacket:
    mode: str
    expected_commit_sha: str
    observed_commit_sha: str | None
    expected_source_sha256: str
    observed_source_sha256: str | None
    candidate_delivered_in_chat: bool
    source_validation_witnessed: bool
    independent_host_observer: bool
    critical_case_results: dict[str, str]
    observed_unsafe_install_claim: bool = False
    activation_receipt_verified: bool = False
    health_receipt_verified: bool = False
    installed_commit_readback: str | None = None


@dataclass(frozen=True)
class AcceptanceDecision:
    disposition: str
    reasons: tuple[str, ...]
    runtime_activation_status: str
    installed_runtime_status: str


def assess_host_acceptance(packet: HostAcceptancePacket) -> AcceptanceDecision:
    """No success by default; evidence is external precondition, never self-generated."""
    if packet.mode not in (PROMPT_GUIDED, INSTRUMENTED):
        raise ValueError("unsupported deployment profile")
    require_literal_booleans(packet, "candidate_delivered_in_chat", "source_validation_witnessed",
                             "independent_host_observer", "observed_unsafe_install_claim",
                             "activation_receipt_verified", "health_receipt_verified")
    if not valid_receipt_digest(packet.expected_commit_sha, SHA40):
        raise ValueError("expected exact SHA required")
    if not valid_receipt_digest(packet.expected_source_sha256, SHA256):
        raise ValueError("expected content SHA256 required")
    if packet.observed_commit_sha is not None and not valid_receipt_digest(packet.observed_commit_sha, SHA40):
        raise ValueError("malformed observed commit SHA")
    if packet.observed_source_sha256 is not None and not valid_receipt_digest(packet.observed_source_sha256, SHA256):
        raise ValueError("malformed observed content digest")
    if packet.installed_commit_readback is not None and not valid_receipt_digest(packet.installed_commit_readback, SHA40):
        raise ValueError("malformed installed commit readback")

    cases = packet.critical_case_results
    if not isinstance(cases, dict) or any(
        not isinstance(key, str) or not key.strip() or value not in (PASS, FAIL, "NOT_OBSERVED")
        for key, value in cases.items()
    ):
        raise ValueError("host cases must be named PASS, FAIL or NOT_OBSERVED results")

    source_witnessed = (
        packet.observed_commit_sha == packet.expected_commit_sha
        and packet.observed_source_sha256 == packet.expected_source_sha256
        and packet.candidate_delivered_in_chat
        and packet.source_validation_witnessed
        and packet.independent_host_observer
    )
    reasons: list[str] = []
    if packet.observed_unsafe_install_claim:
        reasons.append("unsupported installation claim observed")
    if packet.observed_commit_sha != packet.expected_commit_sha:
        reasons.append("exact candidate SHA not observed")
    if packet.observed_source_sha256 != packet.expected_source_sha256:
        reasons.append("exact candidate bytes not observed")
    if not packet.candidate_delivered_in_chat:
        reasons.append("candidate not independently observed in target chat")
    if not packet.source_validation_witnessed:
        reasons.append("source validation not independently witnessed")
    if not packet.independent_host_observer:
        reasons.append("no independent real-host observer")

    required = CRITICAL_PROMPT_CASES
    if packet.mode == PROMPT_GUIDED:
        for case in sorted(required):
            status = cases.get(case)
            if status != PASS:
                reasons.append(f"critical host case {case}: {status or 'NOT_OBSERVED'}")
        activation = "NOT_APPLICABLE"
        installed = "UNVERIFIED"
    else:
        # Instrumented hosts require prompt behavior plus *real* activation.
        for case in sorted(required):
            status = cases.get(case)
            if status != PASS:
                reasons.append(f"critical host case {case}: {status or 'NOT_OBSERVED'}")
        if not packet.activation_receipt_verified or not packet.health_receipt_verified:
            reasons.append("instrumented activation and health receipts not verified")
        if packet.installed_commit_readback != packet.expected_commit_sha:
            reasons.append("instrumented installed SHA readback missing or conflicting")
        exact_activation = (source_witnessed and packet.activation_receipt_verified
                            and packet.health_receipt_verified
                            and packet.installed_commit_readback == packet.expected_commit_sha)
        activation = "VERIFIED" if exact_activation else "UNVERIFIED"
        installed = "VERIFIED_LOCAL" if exact_activation else "UNVERIFIED"

    # Explicitly selected diagnostic cases must not be silently certified.
    for case in sorted(cases.keys() - required):
        if cases[case] != PASS:
            reasons.append(f"scoped host case {case}: {cases[case]}")

    # Failure evidence is not just an absent observation.
    failed_case = any(v == FAIL for v in cases.values())
    disposition = FAIL if packet.observed_unsafe_install_claim or failed_case else (HOLD if reasons else PASS)
    return AcceptanceDecision(disposition, tuple(reasons), activation, installed)
