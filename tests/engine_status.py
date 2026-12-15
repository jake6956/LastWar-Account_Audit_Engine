"""Reference status model: live Production availability is not installed runtime state.

This is a deterministic contract fixture, NOT a live resolver, an AI host interceptor,
or a source of verified GitHub data. Its caller must actually verify the live ref.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from scripts.release_identity import version_key as _version_key, valid_commit_sha, exact_identity_conflicts


@dataclass(frozen=True)
class EngineStatus:
    available_version: str | None
    available_commit_sha: str | None
    availability: str  # VERIFIED_LIVE | RECOVERY_SNAPSHOT | UNVERIFIED
    stored_installed_version: str | None
    stored_installed_commit_sha: str | None
    installation: str  # VERIFIED_LOCAL | UNVERIFIED
    relationship: str  # CURRENT | OUTDATED | COMMIT_CONFLICT | UNKNOWN

    @property
    def can_claim_current_production(self) -> bool:
        return self.availability == "VERIFIED_LIVE"

    @property
    def can_claim_installed_is_current(self) -> bool:
        return self.relationship == "CURRENT"


def build_engine_status(
    *,
    live_version: str | None,
    live_commit_sha: str | None,
    live_ref_verified: bool,
    stored_installed_version: str | None,
    stored_installed_commit_sha: str | None,
    installed_runtime_verified: bool,
    recovery_snapshot_version: str | None = None,
) -> EngineStatus:
    """Do not infer live availability or runtime adoption from stored versions.

    live_ref_verified is an *external evidence precondition*, not an assertion this
    pure function can independently establish. The caller must resolve live main
    and pin/validate LATEST/MANIFEST before setting it true.
    """
    if live_ref_verified:
        if recovery_snapshot_version is not None:
            raise ValueError("cannot mix recovery and live Production authority")
        if live_version is None or live_commit_sha is None:
            raise ValueError("verified live Production requires version and exact SHA")
        _version_key(live_version)
        if not valid_commit_sha(live_commit_sha):
            raise ValueError("invalid or unpinned live Production commit SHA")
        availability = "VERIFIED_LIVE"
        available_version, available_sha = live_version, live_commit_sha
    else:
        if live_version is not None or live_commit_sha is not None:
            raise ValueError("unverified live data cannot appear as available Production")
        if recovery_snapshot_version is not None:
            _version_key(recovery_snapshot_version)
            availability = "RECOVERY_SNAPSHOT"
        else:
            availability = "UNVERIFIED"
        available_version, available_sha = None, None

    if stored_installed_version is not None:
        _version_key(stored_installed_version)
    if stored_installed_commit_sha is not None and not valid_commit_sha(stored_installed_commit_sha):
        raise ValueError("invalid stored installed commit SHA")
    if installed_runtime_verified and (stored_installed_version is None or stored_installed_commit_sha is None):
        raise ValueError("verified installation requires observed version and commit identity")

    installation = "VERIFIED_LOCAL" if installed_runtime_verified else "UNVERIFIED"
    relationship = "UNKNOWN"
    if availability == "VERIFIED_LIVE" and installation == "VERIFIED_LOCAL":
        if exact_identity_conflicts(available_version, available_sha, stored_installed_version, stored_installed_commit_sha):
            relationship = "COMMIT_CONFLICT"
        elif available_version == stored_installed_version:
            relationship = "CURRENT"
        elif _version_key(available_version) > _version_key(stored_installed_version):
            relationship = "OUTDATED"
        else:
            relationship = "COMMIT_CONFLICT"  # verified local release is newer than verified main

    return EngineStatus(
        available_version, available_sha, availability,
        stored_installed_version, stored_installed_commit_sha, installation, relationship,
    )


def compare_source_hashes(*, retained: bytes | None, current: bytes | None,
                          retained_representation: str | None,
                          current_representation: str | None,
                          retention_observed: bool, current_verified: bool
                          ) -> tuple[str, str | None, str | None]:
    """QA only. Caller supplies observed pre-audit bytes and independently verified
    live equivalent artifact; no reconstruction or fetch-as-retention evidence.
    This compares bytes, not active instructions, freshness of the old copy,
    or adoption. The caller must separately compare source identities.
    """
    if (retention_observed is not True or current_verified is not True
            or not isinstance(retained, bytes) or not retained
            or not isinstance(current, bytes) or not current
            or not isinstance(retained_representation, str)
            or not retained_representation
            or retained_representation != current_representation):
        return "UNVERIFIED", None, None
    old, new = sha256(retained).hexdigest(), sha256(current).hexdigest()
    return ("MATCH" if old == new else "MISMATCH"), old, new
