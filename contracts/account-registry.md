# Account Registry & Multi-Account Contract

## Purpose
Define how LWAI discovers, identifies, resumes, switches, compares and isolates multiple Last War accounts without exposing private identity or corrupting state.

## Identity model
Every managed account has an immutable LWAI-generated `account_id` used as the database/storage primary key. Human-recognition fields are mutable metadata: optional/private game UID, screenname, alliance, server, nickname, HQ, primary unit type and updated dates. UID is useful but never required.

At identity collection, briefly explain that identifying values are for the user's own internal/local account management and are not sent to the shared LWAI Production repository. Never request game passwords, session cookies/tokens, captured auth files, ChatGPT credentials or equivalent credentials for normal operation.

Optional Runtime Session provenance such as `runtime_session_id`, `host_platform` or opaque `host_session_ref` is not account identity. Host conversation/session references may assist private support/audit correlation only. They must never create, merge, select, authenticate or route an account, and must never override `account_id`, `active_account_id`, UID/recognition evidence, or explicit user confirmation. Missing/duplicate/changing host references are expected and non-authoritative.

## Workspace registry
A persistent deployment maintains a workspace-level registry separate from account-local state. Minimum account fields: `account_id`, `nickname`, `game_uid`, `uid_suffix`, `screenname`, `alliance`, `server`, `active`, `status`, `last_identity_confirmed`, `last_updated`, `database_provider`, `database_artifact_id_or_path`, `database_artifact_title`, `notes`.

Workspace metadata includes `active_account_id`, `workspace_schema_version`, account-discovery policy, provider adapter and privacy policy. Optional Runtime Sessions remain separate workspace-level provenance metadata rather than registry identity fields.

## Isolation
Each account has its own canonical database/logical namespace for Account Identity, Heroes, Gear Pool, Presets, Tech/queues, Resources, Drone, Decorations, Profession, Season/Overlord, Battle Log, Change Log, Corrections, local mechanics observations, Hot Cache, State Health, staleness state, screenshots/assets, preferences, Audit Sessions and snapshots. Shared generic engine/mechanics material may be reused. Mutable account facts never cross accounts implicitly.

## Discovery
`core.accounts` EXISTING-ACCOUNT DISCOVERY is the shared runtime owner; guidance delegates and the standalone compiler projects that exact section. Failed, incomplete or ambiguous discovery is not verified absence. Repeat after provider authorization/change before identity intake or binding. Register supported pre-registry state nondestructively before account recovery.

Before new-account Phase 1 when readable persistent LWAI state exists, inspect current registry state and accessible legacy state, enumerate active/non-archived accounts when a registry exists, present compact recognizable labels, then ask whether to resume, create another account or start clean. Do not silently choose between multiple plausible accounts. Confirm even one strong match after a fresh install/migration. Legacy single-account state migrates in place rather than forcing re-onboarding. Never use a host-session reference alone as evidence that two account records are the same.

## Context switching
`core.accounts` CONTEXT SWITCHING owns the transaction in both runtime modes; the standalone compiler projects the exact section. Resolve an explicit target and preserve current-account pending changes, Audit Session progress and open batch boundaries before rebinding. Apply the existing preflight, write-ahead and recovery rules; verify the target binding and applicable durable effects before confirming or routing updates. Failed verification blocks dependent writes, not just the confirmation. Session-only switches remain ephemeral. Reload resolves `active_account_id`, never conversational recency or host-session provenance.

## Archive, restore and start over
`core.accounts` ARCHIVE / RESTORE owns these lifecycle operations in both runtime modes. Archive retains the immutable account ID, database and history; restore/unarchive reactivates the existing entry without recreation.

Starting over creates a new clean account and archives the prior entry by default. Destructive deletion requires explicit user intent after disclosure of what will be removed.

## Cross-account comparison
`core.accounts` CROSS-ACCOUNT OPERATIONS is projected exactly in both runtime modes: comparisons mount selected accounts read-only, do not merge/overwrite source data or session state, and preserve the prior active account unless the user explicitly switches.

## Identity sanity checks
Periodically or when evidence conflicts, confirm screenname, alliance, server and optionally UID. Update mutable identity fields on the same account when continuity is supported. Preserve immutable `account_id`. Host-session provenance cannot resolve a material identity contradiction by itself.

## Migration
Single-account -> multi-account: generate `account_id`; create registry; register existing canonical database in place; add Account Identity when supported; set `active_account_id`; preserve domain state; run reload/isolation checks. No re-onboarding solely because the runtime gained multi-account support. Runtime-session provenance is additive/optional and requires no account rewrite.
