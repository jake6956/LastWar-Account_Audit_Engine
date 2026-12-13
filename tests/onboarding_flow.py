"""Executable high-level onboarding continuity model for LWAI release gates.

This wraps low-level provider recheck primitives with the user-facing handoff contract.
"""
from __future__ import annotations

from reference_runtime import ProviderCapabilities, verified_workspace_handoff


INFRASTRUCTURE_ONLY_TERMINALS = {
    "recheck_storage_capabilities",
    "locate_or_create_private_workspace",
    "verify_private_workspace",
    "cloud_storage_connected_and_verified",
    "account_loaded",
    "account_created",
    "migration_complete",
    "update_complete",
    "ready",
}


def storage_authorization_return_steps(
    capabilities: ProviderCapabilities,
    *,
    workspace_verified: bool = False,
    discovery: str | None = None,
    later_persistence_upgrade: bool = False,
) -> list[str]:
    """A returned `connected` message always resolves to a user-visible next state."""
    steps = ["recheck_storage_capabilities"]
    if not capabilities.can_durable_persist:
        return steps + ["storage_verification_failed_offer_retry_other_provider_or_session_only"]

    steps.extend(["locate_or_create_private_workspace", "verify_private_workspace"])
    return steps + verified_workspace_handoff(workspace_verified=workspace_verified,
                                              discovery=discovery,
                                              later_persistence_upgrade=later_persistence_upgrade)


ONBOARDING_STAGE_ACTIONS = {
    "PERSISTENCE_DECISION": "ask_cloud_yes_or_no",
    "PROVIDER_SELECTION": "ask_provider_choice",
    "AUTHORIZATION_WAIT": "finish_connection_then_reply_connected",
    "IDENTITY_PENDING": "ask_identity_block",
    "BASELINE_PENDING": "ask_strategic_baseline",
    "FIRST_EVIDENCE_PENDING": "request_first_account_evidence",
    "RUNNING": "resume_pending_objective_or_ask_what_to_work_on",
}


def resume_user_action(stage: str, *, pending_user_input: str | None = None) -> str:
    """Translate durable onboarding/recovery state into the next visible user action."""
    if stage == "WAITING_USER":
        if not isinstance(pending_user_input, str) or not pending_user_input.strip():
            raise ValueError("WAITING_USER requires explicit pending_user_input")
        return pending_user_input
    try:
        return ONBOARDING_STAGE_ACTIONS[stage]
    except KeyError as exc:
        raise ValueError(f"unsupported onboarding stage: {stage}") from exc


# Only known synthetic user-facing handoffs satisfy the continuity witness.
USER_VISIBLE_TERMINALS = frozenset(ONBOARDING_STAGE_ACTIONS.values()) | {
    "storage_verification_failed_offer_retry_other_provider_or_session_only",
    "discovery_recovery_required_offer_safe_choice",
    "resolve_existing_account_before_session_binding",
    "user_facing_account_selection_or_resume",
    "resume_original_user_action",
    "new_account_guidance",
}


def terminal_is_user_visible_action(steps: list[str]) -> bool:
    return bool(steps and isinstance(steps[-1], str) and steps[-1] in USER_VISIBLE_TERMINALS)
