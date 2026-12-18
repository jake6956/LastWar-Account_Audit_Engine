"""Deterministic reference model for LWAI runtime invariants.

This is not the conversational engine. It is an executable state-machine model used by
CI to prove core persistence/account/recovery/migration contracts independently of prompt wording.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from datetime import datetime
from math import isfinite
from typing import Any, Callable
from scripts.release_identity import version_key as _engine_version_key


SUPPORTED_SCHEMA_EDGES = {
    "2.1": ("2.2", {"guidance_metadata", "audit_sessions"}),
    "2.2": ("2.3", {"runtime_checkpoints", "runtime_journal"}),
}
ENGINE_FRESHNESS_TTL_HOURS = 6
PERSISTENCE_REMINDER_COOLDOWN_DAYS = 7


# The reference read and write paths share observation admission; neither is a
# provider authentication mechanism. Callers supply genuinely scoped evidence.
DIRECT_EVIDENCE_SOURCES = frozenset({"direct", "screenshot", "user_correction", "in_game",
                                     "battle_report", "video", "recording", "document_evidence"})
STATE_CLASSES = ("INVARIANT", "CORRECTION", "INVARIANT / CORRECTION", "MONOTONIC", "VOLATILE")


def direct_source(source: Any) -> bool:
    return isinstance(source, str) and source in DIRECT_EVIDENCE_SOURCES


def observation_time(value: Any) -> datetime | None:
    """Only a parseable offset-aware timestamp can establish observation order."""
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value)
        return parsed if parsed.utcoffset() is not None else None
    except (ValueError, OverflowError):
        return None


def clear_account_observation(raw: dict[str, Any], account_id: str) -> bool:
    return (isinstance(raw, dict) and isinstance(raw.get("key"), str) and bool(raw["key"]) and "value" in raw
            and raw.get("account_id", account_id) == account_id
            and raw.get("supported", True) is True
            and not raw.get("ambiguous", False) and not raw.get("decorative", False))


def unconfirmed_monotonic_decrease(state_class: str, prior: Any, value: Any,
                                   reset_confirmed: Any) -> bool:
    return (state_class == "MONOTONIC" and isinstance(prior, (int, float))
            and not isinstance(prior, bool) and isinstance(value, (int, float))
            and not isinstance(value, bool) and value < prior and reset_confirmed is not True)



def canonicalize_installer_identity(*, alias_version: str | None, canonical_version: str | None, canonical_verified: bool) -> str | None:
    """Canonical GitHub Production wins over alias/cache content."""
    if canonical_verified:
        if canonical_version is None:
            raise ValueError("verified canonical identity requires a version")
        _engine_version_key(canonical_version)
        return canonical_version
    return None


def installer_version_announcement(*, alias_version: str | None, canonical_version: str | None, canonical_verified: bool) -> str | None:
    """Only the verified canonical version is announced as active; alias versions stay diagnostic."""
    canonical = canonicalize_installer_identity(
        alias_version=alias_version,
        canonical_version=canonical_version,
        canonical_verified=canonical_verified,
    )
    return None if canonical is None else f"Verified Production {canonical}"


def should_check_engine_freshness(
    *, web_available: bool, startup: bool, hours_since_last_success: float | None,
    reload: bool = False, schema_sensitive: bool = False, consequential: bool = False,
    force: bool = False,
) -> bool:
    """Check canonical GitHub on every runtime startup and every six hours in long-lived runtimes."""
    if not web_available:
        return False
    if startup or reload or schema_sensitive or force:
        return True
    if not consequential:
        return False
    if hours_since_last_success is None:
        return True
    return hours_since_last_success >= ENGINE_FRESHNESS_TTL_HOURS


def resolve_engine_version(
    *,
    current_version: str,
    canonical_version: str | None,
    canonical_verified: bool,
    canonical_channel: str = "Production",
) -> str:
    """Adopt only a newer verified Production version; otherwise preserve last-known-good."""
    if not canonical_verified or canonical_channel != "Production" or canonical_version is None:
        return current_version
    try:
        if _engine_version_key(canonical_version) > _engine_version_key(current_version):
            return canonical_version
    except ValueError:
        return current_version
    return current_version


def should_offer_persistence_reminder(
    *,
    session_only: bool,
    material_benefit: bool,
    reminded_this_runtime: bool,
    do_not_ask_again: bool,
    days_since_last_reminder: int | None = None,
) -> bool:
    """Contextual cloud reminder gate; never a generic timer-driven nag."""
    if not session_only or not material_benefit or reminded_this_runtime or do_not_ask_again:
        return False
    if days_since_last_reminder is not None and days_since_last_reminder < PERSISTENCE_REMINDER_COOLDOWN_DAYS:
        return False
    return True


@dataclass(frozen=True)
class ProviderCapabilities:
    read: bool = True
    list: bool = True
    write: bool = False
    create: bool = False
    query: bool = False
    atomic_append: bool = False
    compare_and_swap: bool = False
    snapshot: bool = False
    restore: bool = False

    @property
    def persistence_profile(self) -> str:
        if not self.read:
            return "NONE"
        if not self.can_durable_persist:
            return "READ_ONLY"
        if self.query and (self.atomic_append or self.compare_and_swap):
            return "TRANSACTIONAL_RW"
        if self.query:
            return "STRUCTURED_RW"
        if self.compare_and_swap:
            return "CAS_RW"
        return "FILE_RW"

    @property
    def can_authoritative_journal(self) -> bool:
        return self.can_durable_persist and (self.atomic_append or self.compare_and_swap or self.create)

    @property
    def can_durable_persist(self) -> bool:
        return self.read and self.write and self.create


def first_run_persistence_gate(capabilities: ProviderCapabilities, choice: str | None = None) -> str:
    """Resolve the mandatory new-user persistence decision before identity onboarding."""
    if choice is None:
        return "PROMPT_CLOUD_OR_SESSION" if capabilities.can_durable_persist else "PROMPT_CONNECT_OR_SESSION"
    normalized = choice.strip().lower().replace("_", " ")
    if normalized in {"continue session-only", "continue session only", "session-only", "session only"}:
        return "SESSION_ONLY"
    if normalized in {"use cloud storage", "use cloud", "cloud"}:
        if not capabilities.can_durable_persist:
            raise RuntimeError("cloud choice requires verified writable persistence")
        return "CREATE_PRIVATE_WORKSPACE"
    if normalized in {"storage connected", "connected"}:
        return "RECHECK_CAPABILITIES"
    raise ValueError("unrecognized persistence choice")


def verified_workspace_handoff(*, workspace_verified: bool, discovery: str | None,
                               later_persistence_upgrade: bool = False) -> list[str]:
    """Model a decision from independently supplied verification and discovery evidence.

    Capability flags are not workspace verification or proof of absence. Unknown,
    incomplete and malformed discovery results never enter identity intake/binding.
    """
    if workspace_verified is not True:
        return ["storage_verification_failed_offer_retry_other_provider_or_session_only"]
    if discovery not in ("VERIFIED_NEW", "EXISTING"):
        return ["discovery_recovery_required_offer_safe_choice"]
    if discovery == "EXISTING":
        if later_persistence_upgrade:
            return ["existing_account_discovery", "resolve_existing_account_before_session_binding"]
        return ["existing_account_discovery", "user_facing_account_selection_or_resume"]
    if later_persistence_upgrade:
        return ["bind_session_state_nondestructively", "resume_original_user_action"]
    return ["persist_identity_pending", "new_account_guidance"]


@dataclass
class Account:
    account_id: str
    status: str = "ACTIVE"
    facts: dict[str, Any] = field(default_factory=dict)
    fact_metadata: dict[str, dict[str, Any]] = field(default_factory=dict)
    history: list[tuple[str, Any, Any]] = field(default_factory=list)
    hot_cache: dict[str, Any] = field(default_factory=dict)
    state_health: dict[str, dict[str, Any]] = field(default_factory=dict)
    last_updated: str | None = None
    audit_session: dict[str, Any] | None = None


@dataclass(frozen=True)
class RuntimeSession:
    runtime_session_id: str
    account_id: str | None = None
    host_platform: str | None = None
    host_session_ref: str | None = None
    host_session_ref_source: str | None = None


@dataclass
class Checkpoint:
    checkpoint_id: str
    scope: str
    account_id: str | None
    objective: str
    runtime_session_id: str | None = None
    status: str = "OPEN"
    last_safe_point: str | None = None
    completed_actions: list[str] = field(default_factory=list)
    pending_actions: list[str] = field(default_factory=list)
    pending_user_input: str | None = None


@dataclass(frozen=True)
class JournalEvent:
    journal_id: str
    checkpoint_id: str
    event_type: str
    action: str
    verified: bool
    safe_point_after: str | None = None
    runtime_session_id: str | None = None


class RuntimeModel:
    def __init__(self) -> None:
        self.accounts: dict[str, Account] = {}
        self.active_account_id: str | None = None
        self.runtime_sessions: dict[str, RuntimeSession] = {}
        self.current_runtime_session_id: str | None = None
        self.checkpoints: dict[str, Checkpoint] = {}
        self._journal: list[JournalEvent] = []
        self.workspace_schema_version = "2.3"
        self.workspace_optional_structures = {"guidance_metadata", "audit_sessions", "runtime_checkpoints", "runtime_journal"}
        self.persistence_mode = "UNKNOWN"
        self.persistence_reminders_suppressed = False
        self._persistence_reminded_sessions: set[str] = set()
        self.persistence_last_reminder_day: int | None = None
        self.workspace_last_updated: str | None = None
        self._ingestion_counter = 0

    @property
    def journal(self) -> tuple[JournalEvent, ...]:
        return tuple(self._journal)

    def set_workspace_schema(self, version: str, *, optional_structures: set[str] | None = None) -> None:
        self.workspace_schema_version = version
        if optional_structures is not None:
            self.workspace_optional_structures = set(optional_structures)
        elif version == "2.1":
            self.workspace_optional_structures = set()
        elif version == "2.2":
            self.workspace_optional_structures = {"guidance_metadata", "audit_sessions"}
        elif version == "2.3":
            self.workspace_optional_structures = {"guidance_metadata", "audit_sessions", "runtime_checkpoints", "runtime_journal"}
        else:
            self.workspace_optional_structures = set()

    def migrate_workspace_schema(self, target: str = "2.3", *, fail_after_edge: str | None = None) -> list[str]:
        """Apply only validated additive schema edges, atomically from the model's view."""
        if self.workspace_schema_version == target:
            return []
        original = (
            self.workspace_schema_version,
            set(self.workspace_optional_structures),
            deepcopy(self.accounts),
            self.active_account_id,
            deepcopy(self.checkpoints),
            list(self._journal),
        )
        version = self.workspace_schema_version
        structures = set(self.workspace_optional_structures)
        applied: list[str] = []
        try:
            while version != target:
                edge = SUPPORTED_SCHEMA_EDGES.get(version)
                if edge is None:
                    raise RuntimeError(f"no validated workspace migration from {version} to {target}")
                next_version, additions = edge
                structures.update(additions)
                edge_name = f"{version}->{next_version}"
                applied.append(edge_name)
                version = next_version
                if fail_after_edge == edge_name:
                    raise RuntimeError("simulated migration failure")
            self.workspace_schema_version = version
            self.workspace_optional_structures = structures
            return applied
        except Exception:
            (
                self.workspace_schema_version,
                self.workspace_optional_structures,
                self.accounts,
                self.active_account_id,
                self.checkpoints,
                self._journal,
            ) = original
            raise

    def create_account(self, account_id: str, *, activate: bool = True) -> Account:
        if account_id in self.accounts:
            raise ValueError("account_id is immutable and unique")
        account = Account(account_id=account_id)
        self.accounts[account_id] = account
        if activate:
            self.active_account_id = account_id
        return account

    def migrate_legacy(self, account_id: str, legacy_facts: dict[str, Any]) -> Account:
        account = self.create_account(account_id)
        account.facts = dict(legacy_facts)
        return account

    def startup_from_storage(
        self,
        *,
        registry_accounts: dict[str, dict[str, Any]] | None = None,
        active_account_id: str | None = None,
        legacy_facts: dict[str, Any] | None = None,
        workspace_schema_version: str | None = None,
        provider_capabilities: ProviderCapabilities | None = None,
        persistence_choice: str | None = None,
        discovery_verified_new: bool = False,
        workspace_verified: bool = False,
        post_authorization_discovery: str | None = None,
    ) -> list[str]:
        if workspace_schema_version is not None:
            self.set_workspace_schema(workspace_schema_version)
        if registry_accounts is not None:
            steps = ["load_registry"]
            for account_id, facts in registry_accounts.items():
                account = self.create_account(account_id, activate=False)
                account.facts = dict(facts)
            if active_account_id is None or active_account_id not in self.accounts:
                raise RuntimeError("current registry requires a valid active_account_id")
            self.active_account_id = active_account_id
            self.persistence_mode = "DURABLE"
            steps.append("resolve_active_account")
            if self.workspace_schema_version != "2.3":
                self.migrate_workspace_schema("2.3")
                steps.append("workspace_schema_migrate")
            steps.extend(["recovery_first", "migration_reconcile"])
            return steps
        if legacy_facts is not None:
            steps = ["legacy_discovery"]
            self.migrate_legacy("legacy", legacy_facts)
            steps.extend(["register_legacy", "resolve_active_account"])
            if self.workspace_schema_version != "2.3":
                self.migrate_workspace_schema("2.3")
                steps.append("workspace_schema_migrate")
            steps.extend(["recovery_first", "migration_reconcile"])
            return steps

        if discovery_verified_new is not True:
            return ["discovery_recovery_required_offer_safe_choice"]
        caps = provider_capabilities or ProviderCapabilities(read=False, list=False)
        decision = first_run_persistence_gate(caps, persistence_choice)
        if decision == "PROMPT_CLOUD_OR_SESSION":
            return ["first_run_persistence_prompt_cloud_or_session"]
        if decision == "PROMPT_CONNECT_OR_SESSION":
            return ["first_run_persistence_prompt_connect_or_session"]
        if decision == "RECHECK_CAPABILITIES":
            return ["recheck_storage_capabilities"]
        if decision == "CREATE_PRIVATE_WORKSPACE":
            handoff = verified_workspace_handoff(workspace_verified=workspace_verified,
                                               discovery=post_authorization_discovery)
            if handoff[-1] == "new_account_guidance":
                self.persistence_mode = "DURABLE"
            return ["first_run_persistence_choice", "locate_or_create_private_workspace",
                    "verify_private_workspace", *handoff]
        if decision == "SESSION_ONLY":
            self.persistence_mode = "SESSION_ONLY"
            return ["first_run_persistence_choice", "session_only_acknowledged", "new_account_guidance"]
        raise AssertionError("unhandled persistence decision")

    def start_runtime_session(self, runtime_session_id: str, *, host_platform: str | None = None, host_session_ref: str | None = None, host_session_ref_source: str | None = None, account_id: str | None = None) -> RuntimeSession:
        if runtime_session_id in self.runtime_sessions:
            raise ValueError("runtime_session_id must be unique")
        if account_id is None:
            account_id = self.active_account_id
        if account_id is not None and account_id not in self.accounts:
            raise ValueError("runtime session account_id must reference an existing account")
        session = RuntimeSession(runtime_session_id, account_id, host_platform, host_session_ref, host_session_ref_source)
        self.runtime_sessions[runtime_session_id] = session
        self.current_runtime_session_id = runtime_session_id
        return session

    def consider_persistence_reminder(self, *, material_benefit: bool, day: int | None = None) -> bool:
        runtime_id = self.current_runtime_session_id or "volatile-runtime"
        reminded = runtime_id in self._persistence_reminded_sessions
        days_since = None
        if day is not None and self.persistence_last_reminder_day is not None:
            days_since = day - self.persistence_last_reminder_day
        eligible = should_offer_persistence_reminder(
            session_only=self.persistence_mode == "SESSION_ONLY",
            material_benefit=material_benefit,
            reminded_this_runtime=reminded,
            do_not_ask_again=self.persistence_reminders_suppressed,
            days_since_last_reminder=days_since,
        )
        if eligible:
            self._persistence_reminded_sessions.add(runtime_id)
            if day is not None:
                self.persistence_last_reminder_day = day
        return eligible

    def record_persistence_reminder_response(self, response: str) -> None:
        normalized = response.strip().lower()
        if normalized in {"don't ask again", "do not ask again", "never ask again"}:
            self.persistence_reminders_suppressed = True

    def switch_account(self, account_id: str) -> None:
        account = self.accounts.get(account_id)
        if account is None or account.status == "ARCHIVED":
            raise ValueError("target account is unavailable")
        self.active_account_id = account_id

    def write_fact(self, key: str, value: Any) -> None:
        if self.active_account_id is None:
            raise RuntimeError("active_account_id must resolve before mutation")
        account = self.accounts[self.active_account_id]
        old = account.facts.get(key)
        account.facts[key] = value
        account.history.append((key, old, value))

    def ingest_direct_evidence(
        self,
        observations: list[dict[str, Any]],
        *,
        observed_at: str,
        source: str = "direct",
        task_keys: set[str] | None = None,
        fail_after: str | None = None,
        now: str | None = None,
    ) -> dict[str, Any]:
        """Harvest every clear supported fact; task relevance never filters persistence."""
        if self.active_account_id is None:
            raise RuntimeError("active_account_id must resolve before evidence ingestion")
        account = self.accounts[self.active_account_id]
        accepted_by_key: dict[str, dict[str, Any]] = {}
        skipped: list[str] = []
        quarantined: list[str] = []
        # This executable model explicitly rejects external advice as observed account evidence.
        # Real provider adapters must implement the same guard before canonical mutations.
        if not direct_source(source):
            raise ValueError("external/advisory source cannot mutate canonical account facts")
        incoming_at = observation_time(observed_at)
        decision_time = observation_time(now)
        if incoming_at is None or (now is not None and decision_time is None):
            raise ValueError("observation and supplied decision times must be offset-aware and parseable")
        if decision_time is not None and incoming_at > decision_time:
            raise ValueError("future observation time cannot establish current state")
        seen_in_batch = {}
        for raw in observations:
            if (not clear_account_observation(raw, account.account_id)
                    or raw.get("source", source) != source):
                key = raw.get("key") if isinstance(raw, dict) else None
                skipped.append(key if isinstance(key, str) and key else "<ambiguous>")
                continue
            key = raw["key"]
            value = raw["value"]
            prior_meta = account.fact_metadata.get(key, {})
            prior_class = prior_meta.get("state_class")
            state_class = raw.get("state_class", prior_class or "MONOTONIC")
            confidence = raw.get("confidence", "HIGH")
            if key in seen_in_batch:
                prior_seen_value, prior_seen_class, prior_seen_confidence = seen_in_batch[key]
                if (prior_seen_value, prior_seen_class) != (value, state_class):
                    quarantined.append(key)
                    continue
                # Equivalent duplicates must not discard the supported HIGH observation.
                # Re-run admission for the stronger observation; keep one accepted row.
                if key in quarantined or prior_seen_confidence == "HIGH" or confidence != "HIGH":
                    skipped.append(key)
                    continue
            seen_in_batch[key] = (value, state_class, confidence)
            existing_at = prior_meta.get("observed_at")
            prior_at = None
            if existing_at is not None:
                prior_at = observation_time(existing_at)
                if prior_at is None or (decision_time is not None and prior_at > decision_time):
                    quarantined.append(key)
                    continue
                delta = (incoming_at - prior_at).total_seconds()
                if delta < 0:
                    skipped.append(key)
                    continue
                if delta == 0 and key in account.facts and account.facts[key] != value:
                    quarantined.append(key)
                    continue
            prior_value = account.facts.get(key)
            if (state_class not in STATE_CLASSES or (prior_class is not None and state_class != prior_class)
                    or unconfirmed_monotonic_decrease(state_class, prior_value, value, raw.get("reset_confirmed"))):
                quarantined.append(key)
                continue
            # Same instant, same value: only a HIGH observation over a non-HIGH one is new
            # information; any other replay (weaker, equal, or another offset spelling of the
            # same instant) cannot erase or rewrite verified direct provenance.
            if (prior_at == incoming_at and key in account.facts and prior_value == value
                    and direct_source(prior_meta.get("source"))
                    and (confidence != "HIGH" or prior_meta.get("confidence") == "HIGH")):
                skipped.append(key)
                continue
            if (
                account.facts.get(key) == value
                and prior_meta.get("observed_at") == observed_at
                and prior_meta.get("source") == source
                and prior_meta.get("confidence") == raw.get("confidence", "HIGH")
            ):
                skipped.append(key)
                continue
            accepted_by_key[key] = {
                "key": key,
                "value": value,
                "state_class": state_class,
                "confidence": confidence,
            }

        accepted = list(accepted_by_key.values())
        # One contradictory key in a single batch cannot be partially accepted.
        if quarantined:
            bad = set(quarantined)
            accepted = [item for item in accepted if item["key"] not in bad]
        # task_keys affects answer focus only, never the durable fact set.
        _ = task_keys
        durable = self.persistence_mode == "DURABLE"
        if not accepted:
            return {"committed": durable and not quarantined, "persisted_keys": [], "skipped_keys": skipped, "quarantined_keys": quarantined, "checkpoint_id": None}

        checkpoint = None
        surfaces = ["canonical", "history", "hot_cache", "state_health", "metadata", "verify"]
        if durable:
            self._ingestion_counter += 1
            checkpoint = self.create_checkpoint(
                f"INGEST-{self._ingestion_counter}",
                scope="ACCOUNT",
                account_id=self.active_account_id,
                objective="direct evidence durable commit",
                pending_actions=list(surfaces),
            )
            self.append_journal(checkpoint.checkpoint_id, "INTENT", "persist direct evidence transaction", verified=True)

        def record_surface(surface: str) -> None:
            if checkpoint is not None:
                checkpoint.completed_actions.append(surface)
                checkpoint.pending_actions = [x for x in surfaces if x not in checkpoint.completed_actions]
                self.append_journal(checkpoint.checkpoint_id, "WRITE_SUCCESS", surface, verified=False)

        def fail(surface: str) -> None:
            if fail_after != surface:
                return
            if checkpoint is not None:
                checkpoint.status = "RECOVERY_REQUIRED"
                checkpoint.pending_actions = [x for x in surfaces if x not in checkpoint.completed_actions]
                self.append_journal(checkpoint.checkpoint_id, "WRITE_FAILURE", surface, verified=False)
            raise RuntimeError(f"simulated evidence transaction failure after {surface}")

        old_values = {item["key"]: account.facts.get(item["key"]) for item in accepted}
        for item in accepted:
            key = item["key"]
            account.facts[key] = item["value"]
            account.fact_metadata[key] = {
                "state_class": item["state_class"],
                "observed_at": observed_at,
                "source": source,
                "confidence": item["confidence"],
            }
        record_surface("canonical")
        fail("canonical")

        for item in accepted:
            key = item["key"]
            if old_values[key] != item["value"]:
                account.history.append((key, old_values[key], item["value"]))
        record_surface("history")
        fail("history")

        for item in accepted:
            account.hot_cache[item["key"]] = item["value"]
        record_surface("hot_cache")
        fail("hot_cache")

        for item in accepted:
            account.state_health[item["key"]] = {
                "health_status": "CURRENT",
                "last_checked": observed_at,
                "source": source,
            }
        record_surface("state_health")
        fail("state_health")

        account.last_updated = observed_at
        self.workspace_last_updated = observed_at
        record_surface("metadata")
        fail("metadata")

        coherent = all(
            account.facts[item["key"]] == item["value"]
            and account.hot_cache.get(item["key"]) == item["value"]
            and account.state_health.get(item["key"], {}).get("health_status") == "CURRENT"
            and account.fact_metadata.get(item["key"], {}).get("observed_at") == observed_at
            for item in accepted
        )
        if not coherent or fail_after == "verify":
            if checkpoint is not None:
                checkpoint.status = "RECOVERY_REQUIRED"
                checkpoint.pending_actions = ["verify"]
                self.append_journal(checkpoint.checkpoint_id, "VERIFY", "direct evidence transaction", verified=False)
            raise RuntimeError("direct evidence durable verification failed")

        if checkpoint is not None:
            checkpoint.completed_actions.append("verify")
            checkpoint.pending_actions = []
            checkpoint.last_safe_point = "verified evidence commit"
            checkpoint.status = "COMMITTED"
            self.append_journal(checkpoint.checkpoint_id, "VERIFY", "direct evidence transaction", verified=True, safe_point_after=checkpoint.last_safe_point)
            self.append_journal(checkpoint.checkpoint_id, "COMMIT", "direct evidence transaction", verified=True, safe_point_after=checkpoint.last_safe_point)

        return {
            "committed": durable,
            "persisted_keys": [item["key"] for item in accepted] if durable else [],
            "skipped_keys": skipped,
            "quarantined_keys": quarantined,
            "checkpoint_id": checkpoint.checkpoint_id if checkpoint else None,
        }

    def resolve_account_view(
        self,
        *,
        fetch_canonical: Callable[[str], dict[str, Any] | None],
        required_keys: list[str],
        session_observations: list[dict[str, Any]] | None = None,
        now: str | None = None,
        max_volatile_age_hours: float = 24.0,
    ) -> dict[str, Any]:
        """Model mandatory read-preflight; stale caches/memory are never authoritative.

        This is a test reference model, not a real provider adapter or an assertion
        that ChatGPT successfully accessed cloud storage.
        """
        decision_time = observation_time(now)
        if now is not None and decision_time is None:
            return {"status": "NOT_VERIFIED", "reason": "invalid decision time", "fields": {}}

        account_id = self.active_account_id
        if account_id is None or self.persistence_mode != "DURABLE":
            return {"status": "NOT_VERIFIED", "reason": "no verified durable account", "fields": {}}
        try:
            snapshot = fetch_canonical(account_id)
        except Exception:
            return {"status": "NOT_VERIFIED", "reason": "canonical storage read failed", "fields": {}}
        if not isinstance(snapshot, dict):
            return {"status": "NOT_VERIFIED", "reason": "canonical account unavailable", "fields": {}}
        if self.active_account_id != account_id or snapshot.get("account_id") != account_id:
            return {"status": "NOT_VERIFIED", "reason": "canonical account mismatch", "fields": {}}

        facts = snapshot.get("facts", {})
        metadata = snapshot.get("fact_metadata", {})
        if not isinstance(facts, dict) or not isinstance(metadata, dict):
            return {"status": "NOT_VERIFIED", "reason": "malformed canonical records", "fields": {}}
        # Scope and admit each observation once, then reconcile only its field.
        # Preserve input order within each field (including equal timestamps).
        keys = dict.fromkeys(required_keys)
        by_key = {}
        for candidate in session_observations or []:
            if (not clear_account_observation(candidate, account_id)
                    or candidate["key"] not in keys or candidate["key"] not in facts
                    or not direct_source(candidate.get("source"))
                    or candidate.get("confidence", "HIGH") != "HIGH"):
                continue
            by_key.setdefault(candidate["key"], []).append(candidate)
        result = {}
        for key in keys:
            if key not in facts:
                result[key] = {"status": "NOT_VERIFIED", "reason": "missing canonical fact"}
                continue
            value = facts[key]
            meta = metadata.get(key) or {}
            if not isinstance(meta, dict):
                result[key] = {"status": "HISTORICAL_UNVERIFIED", "value": value, "reason": "malformed provenance"}
                continue
            observed_at = meta.get("observed_at")
            state_class = meta.get("state_class")
            source = meta.get("source", "unknown")
            prior_at = observation_time(observed_at)
            valid_prior_time = prior_at is not None and (decision_time is None or prior_at <= decision_time)
            status = ("VERIFIED_OBSERVED" if valid_prior_time and direct_source(source)
                      and state_class in STATE_CLASSES and meta.get("confidence") == "HIGH"
                      else "HISTORICAL_UNVERIFIED")

            # Reuse the ingestion admission rules for read-only reconciliation.
            # A contradictory direct observation with unestablished chronology
            # cannot certify either value. Unscoped/unsupported input is ignored.
            candidates = []
            for candidate in by_key.get(key, ()):
                incoming = observation_time(candidate.get("observed_at"))
                if incoming is None or (decision_time is not None and incoming > decision_time):
                    if candidate["value"] != value:
                        status = "CONFLICT"
                    continue
                candidates.append((incoming, candidate))
            candidates.sort(key=lambda pair: pair[0])
            for incoming, candidate in candidates:
                if prior_at is not None and incoming < prior_at:
                    continue
                if status == "CONFLICT":
                    continue
                if ((observed_at is not None and not valid_prior_time)
                        or state_class not in STATE_CLASSES or candidate.get("state_class", state_class) != state_class
                        or (prior_at is not None and incoming == prior_at and candidate["value"] != value)
                        or unconfirmed_monotonic_decrease(state_class, value, candidate["value"],
                                                          candidate.get("reset_confirmed"))):
                    status = "CONFLICT"
                    continue
                value, observed_at, source, status = (candidate["value"], candidate["observed_at"],
                                                       candidate["source"], "VERIFIED_OBSERVED")
                prior_at = incoming
                valid_prior_time = True

            if status == "VERIFIED_OBSERVED" and state_class == "VOLATILE":
                if (decision_time is None or not isinstance(max_volatile_age_hours, (int, float))
                        or isinstance(max_volatile_age_hours, bool) or not isfinite(max_volatile_age_hours)
                        or max_volatile_age_hours < 0):
                    status = "FRESHNESS_UNVERIFIED"
                elif (decision_time - prior_at).total_seconds() / 3600 > max_volatile_age_hours:
                    status = "STALE"
            result[key] = {"status": status, "value": value, "observed_at": observed_at, "source": source}
        complete = all(field["status"] == "VERIFIED_OBSERVED" for field in result.values())
        return {"status": "VERIFIED" if complete else "PARTIAL", "account_id": account_id, "fields": result}

    def durable_account_snapshot(self, account_id: str | None = None) -> dict[str, Any]:
        account_id = account_id or self.active_account_id
        if account_id is None or account_id not in self.accounts:
            raise RuntimeError("account snapshot requires a valid account")
        account = self.accounts[account_id]
        return {
            "account_id": account.account_id,
            "status": account.status,
            "facts": deepcopy(account.facts),
            "fact_metadata": deepcopy(account.fact_metadata),
            "history": deepcopy(account.history),
            "hot_cache": deepcopy(account.hot_cache),
            "state_health": deepcopy(account.state_health),
            "last_updated": account.last_updated,
            "workspace_last_updated": self.workspace_last_updated,
        }

    def load_durable_account_snapshot(self, snapshot: dict[str, Any], *, activate: bool = True) -> Account:
        account = self.create_account(snapshot["account_id"], activate=activate)
        account.status = snapshot.get("status", "ACTIVE")
        account.facts = deepcopy(snapshot.get("facts", {}))
        account.fact_metadata = deepcopy(snapshot.get("fact_metadata", {}))
        account.history = deepcopy(snapshot.get("history", []))
        account.hot_cache = deepcopy(snapshot.get("hot_cache", {}))
        account.state_health = deepcopy(snapshot.get("state_health", {}))
        account.last_updated = snapshot.get("last_updated")
        self.workspace_last_updated = snapshot.get("workspace_last_updated")
        self.persistence_mode = "DURABLE"
        return account

    def start_over(self, new_account_id: str) -> Account:
        if self.active_account_id is not None:
            self.accounts[self.active_account_id].status = "ARCHIVED"
        return self.create_account(new_account_id)

    def restore_account(self, account_id: str) -> None:
        self.accounts[account_id].status = "ACTIVE"

    def start_audit_session(self, session_id: str) -> None:
        if self.active_account_id is None:
            raise RuntimeError("active account required")
        self.accounts[self.active_account_id].audit_session = {"session_id": session_id, "account_id": self.active_account_id, "runtime_session_id": self.current_runtime_session_id, "status": "OPEN"}

    def create_checkpoint(self, checkpoint_id: str, *, scope: str, objective: str, account_id: str | None = None, pending_actions: list[str] | None = None) -> Checkpoint:
        if checkpoint_id in self.checkpoints:
            raise ValueError("checkpoint already exists")
        cp = Checkpoint(checkpoint_id, scope, account_id, objective, self.current_runtime_session_id, pending_actions=list(pending_actions or []))
        self._assert_checkpoint_scope(cp)
        self.checkpoints[checkpoint_id] = cp
        self.append_journal(checkpoint_id, "BEGIN", "checkpoint", verified=True)
        return cp

    def enter_waiting_user(self, checkpoint_id: str, boundary: str) -> None:
        cp = self.checkpoints[checkpoint_id]
        self._assert_checkpoint_scope(cp)
        if cp.status not in {"OPEN", "RECOVERY_REQUIRED", "WAITING_USER"}:
            raise RuntimeError("terminal or invalid checkpoint cannot enter WAITING_USER")
        cp.status = "WAITING_USER"
        cp.pending_user_input = boundary
        self.append_journal(checkpoint_id, "WAITING_USER", boundary, verified=True)

    def append_journal(self, checkpoint_id: str, event_type: str, action: str, *, verified: bool, safe_point_after: str | None = None) -> JournalEvent:
        checkpoint = self.checkpoints.get(checkpoint_id)
        event = JournalEvent(f"J{len(self._journal)+1}", checkpoint_id, event_type, action, verified, safe_point_after, checkpoint.runtime_session_id if checkpoint else self.current_runtime_session_id)
        self._journal.append(event)
        return event

    def resume_checkpoint(self, checkpoint_id: str, *, durable_probe: Callable[[str], bool | None], apply_action: Callable[[str], None]) -> None:
        """Recover in order. True = verified effect; False = confirmed safe to replay;
        None, nonliteral responses and exceptions = unresolved evidence, not absence.
        The probe must inspect actual durable artifacts, not checkpoint claims.
        """
        cp = self.checkpoints[checkpoint_id]
        self._assert_checkpoint_scope(cp)
        if cp.status in {"WAITING_USER", "COMMITTED", "ABORTED"}:
            return
        if cp.status not in {"OPEN", "RECOVERY_REQUIRED"}:
            raise RuntimeError("invalid checkpoint status")

        def stop(action: str, event: str = "VERIFY") -> None:
            cp.status = "RECOVERY_REQUIRED"
            self.append_journal(checkpoint_id, event, action, verified=False)

        def probe(action: str) -> bool | None:
            try:
                self._assert_checkpoint_scope(cp)
                result = durable_probe(action)
                self._assert_checkpoint_scope(cp)
            except Exception:
                return None
            return result if result is True or result is False else None

        # Completed claims may be stale or only acknowledged, not verified.
        # A contradictory completed effect requires reconciliation, not blind replay.
        for action in cp.completed_actions:
            if probe(action) is not True:
                stop(action)
                return

        while cp.pending_actions:
            action = cp.pending_actions[0]
            observed = probe(action)
            if observed is None:
                stop(action)
                return
            event = "VERIFY"
            if observed is False:
                try:
                    self._assert_checkpoint_scope(cp)
                    apply_action(action)
                except Exception:
                    stop(action, "WRITE_FAILURE")
                    return
                if probe(action) is not True:
                    stop(action)
                    return
                event = "WRITE_SUCCESS"
            if action not in cp.completed_actions:
                cp.completed_actions.append(action)
            cp.pending_actions.pop(0)
            cp.last_safe_point = action
            self.append_journal(checkpoint_id, event, action, verified=True, safe_point_after=action)

        cp.status = "COMMITTED"
        self.append_journal(checkpoint_id, "COMMIT", "checkpoint", verified=True)

    def _assert_checkpoint_scope(self, cp: Checkpoint) -> None:
        if cp.scope in {"ACCOUNT", "AUDIT"} and not cp.account_id:
            raise RuntimeError("account-scoped checkpoint requires account_id")
        if cp.account_id is not None and (cp.account_id != self.active_account_id or cp.account_id not in self.accounts):
            raise RuntimeError("account-scoped checkpoint cannot cross active_account_id")
