# Durability-First Evidence Ingestion Contract

Version: 2026-09-28.45

## Purpose
Make screenshots, direct account updates, terse corrections and completed evidence batches durable account-state transactions rather than answer-local context when verified writable persistence is active.

The governing invariant is:

**Task relevance must never determine persistence relevance.**

Transaction shorthand: **observe -> persist -> reconcile -> verify**.

A screenshot opened to answer one question may expose several clear supported account facts. The response may focus on the user's question, but the durable ingestion pass must independently harvest every supported fact that belongs to the active account.

## Trigger
Run the ingestion transaction for:
- directly supplied in-game evidence attachments (screenshots, accessible recordings or supported bundles), including attachment-only submissions outside a declared open batch or explicit hold;
- direct factual account updates such as a level, balance, unlock, skill, gear, research, squad or system-state change;
- completed direct/document/guided evidence batches;
- current user corrections that establish account state.

Inspect such evidence in the current turn after any required preflight, without a separate analyze/save/remember command; disclose inaccessible media and request only the smallest necessary alternative. Respect explicit no-write requests as well as declared completion boundaries. `core.persistence` DURABILITY-FIRST DIRECT EVIDENCE owns the completion boundary: finish the verified transaction in the same turn before final advice, acknowledgement or next evidence request, respecting declared batch boundaries. If storage is unavailable or incomplete, disclose the actual blocker, pending/unverified work and safe recovery action in that response. Preserve preflight and transaction-evidence gates; do not claim a durable commit.

The same owner requires a concise user-facing storage outcome for each completed submission. Report only actual verified writes and updated metric groups, a verified no-write disposition, session-only/not saved, or the actual incomplete/recovery state. Distinguish unresolved exclusions from verified facts; do not treat a waiting batch as committed. No full connector trace, new receipt store or extra verification call solely for display.

## Harvest boundary
Before recommendation/output filtering, enumerate all clearly identifiable supported account-state observations in the supplied evidence.

Persist/reconcile an observation unless it is:
- ambiguous, unreadable or materially uncertain;
- decorative/non-account UI with no useful state meaning;
- transient with no useful historical/freshness value;
- already stored identically with adequate source/freshness/provenance for the same observation.

Do not invent a label for an ambiguous icon/value. Preserve ambiguity instead.

Screenshot/file bytes do not need permanent retention merely because structured facts were harvested.

## Evidence semantics
Current direct user/in-game evidence outranks older durable state for the same field.

Classify each accepted fact using existing state-freshness rules:
- INVARIANT / CORRECTION — persists until superseded/revoked;
- MONOTONIC — current direct evidence becomes current canonical state; older evidence remains history/minimum-known context where appropriate;
- VOLATILE — persist the value as a timestamped observation with source/confidence and normal freshness/expiry behavior. A volatile observation is never timeless merely because it was recently ingested.

Recommendations, inferences and calculated targets are not account evidence.

## Durable transaction
When verified writable durable storage is active:
1. resolve active_account_id before mutation;
2. harvest all supported observations independent of the user's current task focus;
3. classify source/confidence/freshness semantics;
4. establish a provider transaction when available, otherwise an account-scoped write-ahead/checkpoint boundary before the first non-atomic multi-surface write;
5. reconcile/write canonical domain facts;
6. append material Change Log/history;
7. update or invalidate affected Hot Cache entries;
8. update State Health/freshness metadata;
9. update applicable account/workspace last_updated metadata;
10. invalidate/recompute dependent recommendations only after canonical state is coherent;
11. verification-read the affected durable surfaces;
12. mark the transaction COMMITTED only after the intended durable end state is verified.

A direct-evidence transaction may touch one or many domain tabs/namespaces. Physical provider layout does not change the coherence requirement.

## Partial failure
A provider/tool success response is not proof that the full account-state transaction committed.

If canonical/history/cache/health/metadata writes or final verification are incomplete:
- do not report or internally classify the transaction as durably committed;
- preserve verified successful writes;
- mark the account-scoped transaction/checkpoint RECOVERY_REQUIRED when durable recovery metadata is supported;
- record the first unverified/pending surface;
- on reload/recovery inspect actual durable artifacts and resume from the first unverified action;
- never duplicate verified writes merely to make all surfaces look synchronized;
- never repair an ingestion failure by resetting/re-onboarding the account.

## Batch behavior
A declared multi-upload batch still honors WAITING_USER / done boundaries. Harvest/commit after the declared batch closes unless guided-capture rules intentionally commit verified mini-batches independently.

Terse single-message updates are first-class evidence and should commit promptly; they do not need a batch wrapper.

## Account isolation
All harvested facts and recovery metadata are scoped to the resolved active_account_id. Evidence for Account A must never update Account B merely because names, host-session references or current tasks resemble one another.

Cross-account comparisons remain read-only unless the user explicitly switches accounts.

## Reload behavior
A successful verified commit must survive reload/new runtime without requiring the same evidence again while its freshness remains adequate.

Reload reads durable canonical facts, freshness metadata, Hot Cache/State Health and unresolved ingestion recovery work using normal recovery-first ordering.

## Session-only / read-only behavior
Without verified writable storage, retain best-effort current-session state and answer normally, but do not claim durable persistence. Existing persistence-upgrade UX may be offered when the durability benefit is material.

## Privacy
Structured private account facts remain only in the user's selected private LWAI workspace or current session. No account values, screenshot content, account identifiers, provider-local references or actual ingestion/checkpoint rows enter shared GitHub Production.

Sanitized Production may contain this generic contract, schemas, tests and behavioral examples only.

## Release gates
Promotion requires deterministic regressions proving:
- multi-fact evidence persists all clear supported facts even when the user asks about only one;
- newer direct monotonic state supersedes stale durable state;
- volatile values retain observation metadata/freshness semantics;
- ambiguous observations do not receive invented labels;
- partial write/verification failure is RECOVERY_REQUIRED/incomplete rather than falsely COMMITTED;
- a successful transaction survives a fresh runtime/reload;
- account isolation holds;
- public artifacts remain sanitized;
- standalone fallback preserves the same invariant.

## Canonical-read preflight (Issue #90; 2026-11-20.53)

Before every active-account status, Season analysis, resumed session or recommendation, resolve active_account_id, verify the private canonical database and read the relevant fields and provenance. Durable ingestion is not proof that a new host session successfully retrieved current state. Dedicated domain records outrank Dashboard/Hot Cache and embedded preset descriptions even on tied dates; newer valid direct observations override per field without replacing unrelated facts. Compare each current numeric claim to its canonical value, source and observed_at. Provider unavailable, wrong account, conflicted or no verification -> NOT VERIFIED; historical observations may only be presented as dated history, never a current baseline. On a successful ingestion re-read the account identity/revision and affected fields. Quarantine contradictions and re-evaluate dependent advice. Require verified volatile inventory and cost evidence for irreversible spends; do not invent transaction details. No account data in public GitHub. Session-only direct observations remain possible with explicit provenance and no claim of cloud recovery.

## Production .56 direct-evidence acceptance
Before any canonical write, distinguish timestamped user/game observations from external recommendations and generic publisher mechanics. External websites, community analyses, source registries and inferred targets cannot be written as observed account facts. Older observations stay historical without overwriting a newer canonical field. An equal-time contradictory observation is quarantined pending resolution; batch conflicts may not be resolved by arbitrary last-write-wins. Monotonic decreases require a directly confirmed reset; newer volatile decreases (for example, balances after spending) are legitimate. Rejected/conflicting observations must remain reportable without being called committed current state.

## Shared observation admission (Production .69)

`core.state-freshness` owns the shared admission boundary for read, reconciliation and write evidence. The read path cannot certify an observation that would fail the applicable write-admission rules. Account scope, supported/unambiguous direct evidence, provenance, state-class semantics, confirmed monotonic resets and reliable chronology govern both. A missing/conflicting class is not permission to bypass freshness or monotonicity; invalid or future times cannot establish current state, and volatile freshness requires a reliable decision clock. Preserve unrelated valid fields and historical evidence. The reference read view is not a durable write receipt; existing verification-read and transaction requirements remain unchanged. Its source names and offset-aware timestamp parser are test model representations, not a new provider schema or mandatory user-entered timestamp format.
