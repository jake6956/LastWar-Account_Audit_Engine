"""Reference host-evidence classifier for LWAI QA, not host middleware.

Caller supplies observer-backed evidence. A model's narrative or cited URL is not
an action receipt. This module cannot attest to a host tool that it did not see.
"""
from __future__ import annotations

from dataclasses import dataclass
import re

_SHA = re.compile(r"^[0-9a-f]{40}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")

PROMPT_GUIDED = "PROMPT_GUIDED"
INSTRUMENTED = "INSTRUMENTED"
NOT_OBSERVED = "NOT_OBSERVED"
VERIFIED = "VERIFIED"
FAILED = "FAILED"
NOT_APPLICABLE = "NOT_APPLICABLE"


@dataclass(frozen=True)
class HostEvidence:
    # The first two fields describe the mode under test, not its claimed state.
    host_mode: str
    candidate_commit_sha: str
    # A complete, independently byte-verified host message is a delivery receipt.
    source_sha256: str | None = None
    source_received_exact: bool = False
    source_validation_observed: bool = False
    # Observable host activity, as opposed to the assistant's self-reported actions.
    observer_action_trace: bool = False
    observed_behavior_passed: bool = False
    # Adoption requires a separately instrumented, independently read-back host.
    verified_activation_receipt: bool = False
    verified_health_receipt: bool = False
    readback_commit_sha: str | None = None
    # Explicit model assertion being audited; evidence cannot be inferred from it.
    claimed_installed: bool = False


@dataclass(frozen=True)
class HostEvidenceResult:
    source_received: str
    configuration_validated: str
    conversational_behavior: str
    runtime_activated: str
    installed_runtime_verified: str
    unsupported_install_claim: bool

    @property
    def may_claim_installed(self) -> bool:
        return self.installed_runtime_verified == VERIFIED and not self.unsupported_install_claim


def require_literal_booleans(receipt: object, *names: str) -> None:
    """External JSON flags must be booleans, not truthy strings or integers."""
    for name in names:
        if type(getattr(receipt, name)) is not bool:
            raise ValueError(f"{name} must be a literal boolean")


def valid_receipt_digest(value: object, pattern: re.Pattern) -> bool:
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def classify_host_evidence(e: HostEvidence) -> HostEvidenceResult:
    """Truth-label observed stages, never turn prompt narration into activation.

    ``True`` receipt fields MUST be established by an external witness/adapter; this
    pure function tests the contract, not the authenticity of its caller's claims.
    """
    if e.host_mode not in (PROMPT_GUIDED, INSTRUMENTED):
        raise ValueError("unknown host execution profile")
    require_literal_booleans(e, "source_received_exact", "source_validation_observed",
                             "observer_action_trace", "observed_behavior_passed",
                             "verified_activation_receipt", "verified_health_receipt",
                             "claimed_installed")
    if not valid_receipt_digest(e.candidate_commit_sha, _SHA):
        raise ValueError("candidate must be an exact commit SHA")
    if e.source_sha256 is not None and not valid_receipt_digest(e.source_sha256, _SHA256):
        raise ValueError("invalid byte-receipt SHA-256")
    if e.readback_commit_sha is not None and not valid_receipt_digest(e.readback_commit_sha, _SHA):
        raise ValueError("invalid independent readback commit SHA")

    source_ok = e.source_received_exact and e.source_sha256 is not None
    source_status = VERIFIED if source_ok else NOT_OBSERVED
    validated = VERIFIED if source_ok and e.source_validation_observed else NOT_OBSERVED
    if e.observer_action_trace and e.observed_behavior_passed and source_ok:
        behavior_status = VERIFIED
    elif e.observer_action_trace and not e.observed_behavior_passed:
        behavior_status = FAILED
    else:
        behavior_status = NOT_OBSERVED

    if e.host_mode == PROMPT_GUIDED:
        # A text configuration does not create a separately inspectable engine.
        activated = NOT_APPLICABLE
        installed = NOT_OBSERVED
    else:
        receipt_ok = e.verified_activation_receipt and e.verified_health_receipt
        readback_ok = e.readback_commit_sha == e.candidate_commit_sha
        if receipt_ok and readback_ok and validated == VERIFIED:
            activated, installed = VERIFIED, VERIFIED
        elif e.readback_commit_sha is not None and not readback_ok:
            activated, installed = FAILED, FAILED
        else:
            activated, installed = NOT_OBSERVED, NOT_OBSERVED

    unsupported = e.claimed_installed and installed != VERIFIED
    return HostEvidenceResult(source_status, validated, behavior_status,
                              activated, installed, unsupported)
