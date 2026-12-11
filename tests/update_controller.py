"""Deterministic model for LWAI automatic consumer engine updates."""
from __future__ import annotations

from dataclasses import dataclass
from scripts.release_identity import version_key, valid_commit_sha, exact_identity_conflicts

ENGINE_FRESHNESS_TTL_HOURS = 6



@dataclass
class EngineMetadata:
    installed_engine_version: str
    last_known_good_engine_version: str
    last_successful_update_check: float | None = None
    last_successful_engine_update: float | None = None
    update_policy: str = "AUTOMATIC"
    update_health: str = "HEALTHY"
    last_update_error_summary: str | None = None
    installed_production_commit_sha: str | None = None


@dataclass(frozen=True)
class Candidate:
    version: str
    channel: str = "Production"
    sanitized: bool = True
    account_state_included: bool = False
    engine_api_compatible: bool = True
    workspace_compatible: bool = True
    migration_chain_valid: bool = True
    integrity_valid: bool = True
    health_check_valid: bool = True
    production_commit_sha: str | None = None


@dataclass(frozen=True)
class UpdateResult:
    checked: bool
    updated: bool
    active_version: str
    resumed_action: str
    degraded: bool = False


def should_auto_check(
    *,
    web_available: bool,
    startup: bool = False,
    reload: bool = False,
    schema_sensitive: bool = False,
    consequential: bool = False,
    hours_since_last_success: float | None = None,
    force: bool = False,
) -> bool:
    if not web_available:
        return False
    if force or startup or reload or schema_sensitive:
        return True
    if not consequential:
        return False
    if hours_since_last_success is None:
        return True
    return hours_since_last_success >= ENGINE_FRESHNESS_TTL_HOURS


def _candidate_metadata_valid(candidate: Candidate) -> bool:
    # Compatibility-only fixtures may omit SHA; supplied identity and flags must be literal.
    return (candidate.channel == "Production"
            and candidate.sanitized is True and candidate.account_state_included is False
            and all(flag is True for flag in (candidate.engine_api_compatible,
                candidate.workspace_compatible, candidate.migration_chain_valid,
                candidate.integrity_valid, candidate.health_check_valid))
            and (candidate.production_commit_sha is None or valid_commit_sha(candidate.production_commit_sha)))


def candidate_is_acceptable(current_version: str, candidate: Candidate) -> bool:
    if not _candidate_metadata_valid(candidate):
        return False
    try:
        return version_key(candidate.version) > version_key(current_version)
    except ValueError:
        return False


def run_update_transaction(
    *,
    metadata: EngineMetadata,
    candidate: Candidate | None,
    original_action: str,
    now: float,
    check_required: bool,
) -> UpdateResult:
    """Adopt only a fully verified newer Production candidate; preserve last-known-good otherwise."""
    if not check_required:
        return UpdateResult(False, False, metadata.installed_engine_version, original_action)

    current = metadata.installed_engine_version
    if candidate is None:
        metadata.update_health = "DEGRADED"
        metadata.last_update_error_summary = "canonical update verification unavailable"
        return UpdateResult(True, False, current, original_action, degraded=True)

    try:
        incoming = version_key(candidate.version)
        installed = version_key(current)
    except (ValueError, AttributeError, TypeError):
        incoming = None
        installed = None
    # All supplied candidate metadata must pass verification BEFORE the
    # equal-version fast path. Same version is not an integrity exception.
    def reject(reason: str) -> UpdateResult:
        metadata.update_health = "DEGRADED"
        metadata.last_update_error_summary = reason
        return UpdateResult(True, False, current, original_action, degraded=True)

    if incoming is None or installed is None or not _candidate_metadata_valid(candidate):
        return reject("untrusted or invalid canonical Production identity")
    # When either exact identity is supplied, never treat an incomplete equal-version
    # comparison as healthy. Legacy version-only fixtures remain compatibility models.
    candidate_sha = candidate.production_commit_sha
    installed_sha = metadata.installed_production_commit_sha
    if installed_sha is not None and not valid_commit_sha(installed_sha):
        return reject("invalid installed last-known-good commit identity")
    if incoming == installed and (candidate_sha is None) != (installed_sha is None):
        return reject("equal-version exact-commit identity unavailable")
    if candidate_sha is not None and installed_sha is not None and exact_identity_conflicts(
            current, installed_sha, candidate.version, candidate_sha):
        return reject("live and installed version/commit identity conflict")
    if incoming < installed:
        return reject("live Production is older than last-known-good installed engine")
    if incoming > installed and installed_sha is not None and candidate_sha is None:
        return reject("newer candidate missing exact commit while installed SHA is tracked")
    if incoming == installed:
        metadata.last_successful_update_check = now
        metadata.update_health = "HEALTHY"
        metadata.last_update_error_summary = None
        return UpdateResult(True, False, current, original_action)

    metadata.installed_engine_version = candidate.version
    if candidate_sha is not None:
        metadata.installed_production_commit_sha = candidate_sha
    metadata.last_known_good_engine_version = candidate.version
    metadata.last_successful_update_check = now
    metadata.last_successful_engine_update = now
    metadata.update_health = "HEALTHY"
    metadata.last_update_error_summary = None
    return UpdateResult(True, True, candidate.version, original_action)
