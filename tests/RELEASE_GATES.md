# LWAI Release Gates

Every public promotion is fail-closed.

## Automated public-repo checks
- required loader, module graph, migration graph, full fallback, core/account/guidance/persistence modules, storage adapter, release modules, schemas, contracts and recovery documentation exist;
- `LATEST.json`, module manifest, loader and full fallback versions/API/schema agree;
- manifests assert `sanitized=true` and `account_state_included=false`;
- preferred public installer is the first-party `https://lastwarai.com` endpoint and the exact one-line instruction is synchronized across current docs/runtime metadata;
- deprecated URL shorteners are unsupported and absent from active runtime/current release metadata; historical release records may retain them only as history;
- supported LastWarAI.com root/config endpoints return HTTP 200 plaintext, the complete sanitized exact-commit BOOTSTRAP_FULL configuration, current `X-LWAI-Commit`, strong no-store headers and live GitHub Production parity;
- first-party transport remains delivery infrastructure rather than version authority; current Production comes from live GitHub `main` commit.sha;
- module graph dependencies resolve, contain no cycles and required modules are marked required;
- every module self-identifies with exact `module_id` / `module_version` and sanitization headers;
- every module declares engine API/workspace schema compatibility that includes current Production;
- every module `integrity.git_blob_sha1` exactly matches `git hash-object` for checked-out bytes;
- `schemas/engine-manifest.schema.json` describes the actual modular MANIFEST shape;
- migration-capable core/release/storage components support validated historical workspace schemas `2.1` through `2.3` while domain modules remain current-schema-only where intended;
- migration graph contains the required previous-Production edge and historical workspace-schema edges `2.1 -> 2.2 -> 2.3`;
- thin Stage-1 loader is <= 4 KiB, orchestration-only, contains live-ref/exact-commit resolution and does not embed public-installer, provider/account onboarding or game-domain policy;
- BOOTSTRAP_FULL contains complete current account/guidance/recovery/session/storage/integrity/migration/update and domain behavior;
- `scripts/build_bootstrap_full.py --check` reproduces checked-in BOOTSTRAP_FULL byte-for-byte from `engine/standalone/plan.json` and owned capsules; direct hand edits are not accepted; owner-bound exact section projections are resolved and digest-verified during compilation, never at runtime; timing regressions verify a single defaults owner and dependent reachability; decision-governance regressions verify exact shared decision and account-preflight sections, existing mandatory-owner activation before startup, and retained conflict reconciliation. These establish source/compiled parity, not observed host execution.
- storage adapter exposes `storage-api/1`, explicit capabilities, persistence profiles, absolute workspace isolation and concurrency-safe journal rules;
- recommendation-governance contract is present and automated consistency tests prove goal-first optimization, proactive preflight, no-false-winner behavior, research-before-guess, irreversible transaction-evidence gating, automatic confirmed-defect capture, module monotonicity and fallback parity;
- shared observation admission regressions exercise read/write scope, source and classification parity, malformed/future chronology, decision-clock freshness, monotonic reset confirmation, legitimate volatile decreases and exact owner projection; model results do not certify host behavior;
- decision comparison witnesses exercise candidate sufficiency, joint feasibility, hold/prerequisite alternatives, ties, objective-relative ranks, scenario-sensitive versus robust winners, and permutation invariance; exact owner projection is checked; synthetic ordinal fixtures do not establish actual game mechanics or host compliance;
- cross-domain discovery witnesses exercise repeated material intent selection, dependency closure/reuse, unavailable capability coverage, changed candidate winners and exact shared decision projection; the fixtures supply semantic categories and ordinal comparisons, not real host candidate discovery;
- research topology tests prove visibly terminal tech nodes cannot be given invented downstream unlocks and ambiguous/cropped continuation requests resolving evidence;
- deterministic runtime tests execute for first-run persistence choice, contextual persistence reminders, canonical-version reporting, automatic engine freshness, account isolation, archive/start-over, legacy migration, current/legacy startup, workspace-schema migration, Audit Session isolation, Runtime Session provenance, `WAITING_USER`, verify-before-replay, checkpoint-loss tolerance, append-only journal, provider degradation and installer canonicalization;
- README current Production identity matches release metadata and includes the first-party one-line installer;
- generic credential/private-key leakage patterns and known private release markers are absent.

## Installer acceptance tests
1. Fresh user prompt is exactly `Set up Last War optimization using the instructions at https://lastwarai.com`.
2. Supported ChatGPT installation is one user-supplied bare-origin fetch of `https://lastwarai.com`; root/install/config return the complete compiled BOOTSTRAP_FULL in one response.
3. Root/config expose current `X-LWAI-Commit`, sanitized/no-account-state identity, strong mutable no-cache headers and exact live-GitHub Production parity.
4. Stage-1 and all trusted release/module reads use one exact immutable commit; stale/cached alias/README/raw-main content cannot override newer live GitHub Production.
5. Deprecated URL shorteners are unsupported; `share LWAI` returns only the LastWarAI.com installer.
6. Public-entrypoint failure never mutates LOCAL STATE and existing compatible deployments can retain last-known-good ENGINE.
7. Existing `/modular` and exact-SHA snapshot surfaces are compatibility/recovery-only, non-default, and absent from normal install discovery.
8. `/snapshot/C/<runtime-path>` accepts only exact 40-hex C plus allowlisted runtime paths, is immutable, rejects traversal/disallowed paths before raw retrieval, and never resolves mutable main.
9. Default modular cutover is closed for the supported ChatGPT host unless host retrieval capabilities materially change and are deliberately revalidated.

## Required private pre-promotion checks
- private-identifier/account/provider-reference denylist scan across exact candidate patch/tree;
- no actual Runtime Session rows/host-session refs, Runtime Checkpoint/Journal rows, account IDs or user-specific pending actions in public candidate;
- local-state preservation/migration test;
- module graph/full fallback parity test;
- capability/provider fallback test;
- legacy state reuse and multi-account isolation tests;
- guidance/direct-document-guided ingestion and explicit `done` boundary tests;
- account-scoped Audit Session/checkpoint isolation;
- runtime_session_id remains usable when host_session_ref is absent and host_session_ref remains non-authoritative;
- recovery after context loss following successful writes does not replay verified writes;
- persisted `WAITING_USER` boundary survives reload and does not finalize early;
- Runtime Journal remains append-only using atomic append, CAS/revision control or immutable unique-event strategy;
- installer transport is non-authoritative and live GitHub exact-commit resolution is verified before active-version claims;
- exact-head PR CI succeeds on final candidate SHA;
- candidate `validate` CI does not fetch the live installer; after merge, main CI plus separate live LastWarAI.com Production health verification succeeds for the exact merged SHA before release completion;
- interrupted release before merge leaves last-known-good main unchanged.

## Non-executable contract regressions
- shared gear remains transferable within an account rather than hero-owned;
- default and specialist presets remain separate;
- squad-slot tech stays tied to actual deployment slot;
- formation left/right is explicit before lateral advice;
- stale volatile values do not drive consequential recommendations;
- research includes prerequisite/opportunity cost;
- user corrections supersede stale engine assumptions;
- engine refresh preserves Workspace Registry, `active_account_id`, every account namespace, Audit Sessions, optional Runtime Sessions, Runtime Checkpoints and Runtime Journal;
- no-cloud deployment functions without claiming durable recovery/provenance;
- unsupported provider capabilities are never invented;
- UID remains optional/private;
- existing state is discovered before redundant onboarding;
- supported older workspace schemas migrate before normal domain work;
- unsupported/no-path schemas fail closed rather than re-onboard;
- cross-account compare is read-only;
- archive/restore preserves immutable `account_id` and history;
- actual consumer identities/runtime rows/provider-local IDs/paths never appear in public Production;
- failed/interrupted pre-merge releases preserve last-known-good main.


## Deterministic recovery-package gate
Every candidate must build a sanitized multi-file recovery package from the exact candidate SHA and validate it before promotion.

Required checks:
- identical source + options produce byte-identical ZIP bytes;
- RECOVERY_MANIFEST / LATEST / MANIFEST identity agrees;
- SHA256SUMS covers exact package payload bytes;
- every MANIFEST module exists and reproduces its declared Git blob identity;
- no package/network mixing is permitted during recovery;
- a package built without BOOTSTRAP_FULL is still structurally complete for modular recovery;
- tampering with a payload file fails validation;
- no account/private maintainer state appears in the package;
- the exact validated RC package is mirrored privately before merge and the actual Production package is archived after merge.

Production .48 keeps LastWarAI.com root/install/config as the supported one-response ChatGPT transport. Multi-request modular transport is compatibility/recovery-only.


## Durability-first evidence-ingestion gate
Every candidate that changes account ingestion/persistence must prove:
- task relevance never filters the persistence set for clear supported direct evidence;
- canonical facts, material history, Hot Cache, State Health/freshness and update metadata reconcile coherently;
- verification precedes COMMITTED;
- partial multi-surface failure remains RECOVERY_REQUIRED/incomplete;
- successful evidence survives a fresh runtime without redundant recapture;
- ambiguous observations are not assigned invented labels;
- active-account isolation and sanitized distribution boundaries remain intact;
- standalone fallback preserves equivalent behavior.


## Compatibility modular transport gate
Before any release that changes compatibility Worker routing:
- actual Worker source is executed under mocked upstreams in CI;
- root/install/config one-response behavior is proven unchanged;
- /modular resolves exactly one live Production SHA and snapshot transport remains exact-SHA/allowlisted;
- /snapshot rejects arbitrary repository browsing, traversal, invalid SHA shapes and disallowed paths before raw retrieval;
- exact-SHA snapshot responses are immutable and auditable;
- invalid live-ref or Stage-1 sanity fails closed;
- compatibility routes remain absent from default install discovery;
- compatibility-route failure cannot mutate LOCAL STATE or affect the supported one-response root;
- no release may describe these routes as the supported ChatGPT default without new host evidence and an explicit architecture change.

## Compiled single-response gate
Every candidate using the generated fallback must prove:
- `engine/standalone/plan.json` covers every MANIFEST module through explicit capsule ownership;
- source-module Git blob fingerprints match MANIFEST exactly;
- `scripts/build_bootstrap_full.py --check` reproduces checked-in `engine/BOOTSTRAP_FULL.txt` byte-for-byte;
- compiler output preserves current engine/API/privacy identity and all standalone behavioral regressions;
- direct edits to BOOTSTRAP_FULL without corresponding compiler-input changes fail validation;
- fallback and mandatory-module budgets remain within policy;
- preference resolution remains mandatory while preference learning/management may activate on demand without losing existing preference application.

## Hot cross-chat recovery regression gate

- The shared mandatory module and compiled standalone both implement the same private hot-ledger recovery commands and 72-hour event TTL.
- Test that event IDs conflict safely, ACCOUNT scopes do not cross accounts, unverified INTENT is not treated as COMMIT, ordinary expired events disappear, unresolved checkpoint pointers remain pinned, and provider failure cannot imply a verified save.
- The ledger must not contain user data in public release artifacts and must not replace fresh canonical account retrieval.

## Issue #90 canonical account preflight

Test a fresh reference runtime with stale conversation/cache and a newer private canonical snapshot; only canonical field values pass. Block provider outages, wrong-account storage, same-time contradiction and stale volatile values from being asserted as current. A newer direct observation supersedes only its field. Verify current transaction evidence before irreversible spends. Assert both mandatory module and compiled fallback include canonical-read barriers. Synthetic CI does not substitute for an actual new-chat host smoke test; report the host guarantee as unverified until observed.

## Approved public source integrity

Validate the approved source Gold Asset registration, exact allowed host, conditional publisher/community/comment tiers, URL/date/cohort citation policy, in-game priority, no automatic account fact ingestion, and parity in mandatory core and compiled fallback. Current wiki announcements can be source evidence only after page-level classification; community posts and comments never become official by domain alone.

## Exact source snapshot purity gate (2026-12-09.56)
The Actions source artifact must be a ZIP of the complete immutable Git tree at the checked-out exact candidate `HEAD`, not the mutable index or runner working directory. The existing source builder owns the committed path/mode/blob inventory used by both archive builders and the source validator. Source validation checks every expected path, byte identity and mode; source and recovery builders exclude uncommitted additions, retain committed inventory despite index-only deletions, and reject missing, redirected or modified selected bytes. Generated bytecode and unsupported committed entry types fail closed. Recovery Gold Assets come only from the committed tree; generated package metadata remains separate from source payload. The offline recovery validator checks internal consistency, not independent live commit provenance. GitHub's downloadable Actions artifact is an OUTER ZIP containing this inner deterministic source ZIP. Verify the inner archive, never claim the wrapper itself is the source manifest. Recovery Actions artifact likewise wraps an inner recovery ZIP.

## Versioned shadow-policy parameter projection gate (2026-12-09.57)

- Run `python scripts/generate_policy_parameters.py --check` before other source tests and in CI. The generator is **build-time-only**; no runtime remote policy loading or discretionary overrides.
- The first parameter remains 360 minutes to preserve `.56` long-lived runtime behavior. Existing independent boundary test asserts that release-specific acceptance; future changes need a consciously reviewed expectation change and fresh-host/provider measurements.
- Changes to mandatory modules require updated module_version, MANIFEST Git blob digest, standalone source_module_digests and deterministic compiler output, exact migration edge and versioned release metadata.
- Assert `core.persistence` resolves live main SHA before pinned LATEST and cannot claim installation or an account-data migration from an availability check.
- Validate the complete policy↔module inverse map, mutation/error cases, sandbox/privacy constraints, source and recovery snapshot parity, and no new operating instruction footprint creep.
- This gate does not establish live-host LLM compliance; record independent evidence or mark that category UNVERIFIED.

## Versioned status-truth and equal-version candidate gate (2026-12-09.58)

- Current GitHub `main` availability, a stored historical installed commit, actual observed runtime adoption and RECOVERY_SNAPSHOT must never be conflated.
- Same release version still requires API/workspace compatibility, Production channel, sanitization/account-state exclusion, migration, integrity and health checks before silent healthy no-op.
- Reference `tests/engine_status.py` is deterministic contract simulation and **not** a host-side network resolver or proof of LLM execution. Live host tests are a separate release-quality workstream.
- Preserve API 1.0, workspace schema 2.3, state isolation and unchanged 360-minute TTL; verify compiled fallback and exact owner-module manifest fingerprint.

## Host evidence (PROMPT_GUIDED versus INSTRUMENTED)

The supported ChatGPT standalone runtime is PROMPT_GUIDED: source delivery and observable chat behavior are testable; native activation is NOT_APPLICABLE and installed identity is UNVERIFIED. The diagnostic `scripts/assess_host_acceptance.py` evaluates independently witnessed private evidence for an exact SHA; 0=PASS, 2=HOLD/incomplete evidence, 1=FAIL. These are evidence dispositions, not release dispositions. Never claim host compliance from CI, old candidate observations or self-report. Promotion follows `contracts/release.md`: block material candidate regressions or material unresolved risk introduced by changed critical surfaces, not unavailable observations on unchanged paths or inherited host limitations. Keep open host defects tracked; do not waive or fabricate their results. All exact-head CI, privacy, mirror, installer and post-merge verification gates remain mandatory.


## Omega exact-commit impact analysis

For PR review, `scripts/policy_impact.py` compares the event base and exact candidate commit. It audits both snapshots; reports old/new path and policy bindings, dependency closure, capsule/evidence witnesses and unbound paths; and never asserts live-host compliance. An unbound path is a review signal, not an automatic rejection or approval. Malformed inputs or invalid graphs fail closed. Full contract/CI/mirror/endpoint checks still apply.

## Reference-model release identity consistency

Complete test discovery exercises the shared `scripts/release_identity.py` parser across updater, status and reference-runtime models. Malformed date/version inputs cannot advance installed identity or successful-check timestamps; a subsequent valid update can recover normally. This is deterministic reference-model evidence, not a live-host installation or a new release gate.


### Engine-only candidate preparation (.63)

Complete discovery tests deterministic read-only planning, exact archive/migration and compiler parity, unchanged module fingerprints, rejection of invalid/stale versions and duplicate archives/edges, and preservation of prior release metadata. Current release-tree validation checks the derived archive and declared predecessor edge. The .84 preparation regressions exercise all-module raw-byte checks (including modules without exact-section projections), deterministic derivation from explicit reviewed blob fingerprints and module version headers, stale/extra/duplicate/unknown approvals, and changed/ambiguous identity rejection without writes. Existing compiler and release-tree validations still execute independently. This is a refinement of existing preparation and validation, not a new promotion gate.

### Global evidence ownership (.65)

Validate the exact bounded `core.operating` evidence section in the compiled fallback, including named research inputs, conditional article-level wiki approval, external account-write prohibition, corroboration, uncertainty routing and provenance. Verify material-source synthesis and adaptive comparison are a single exact projection from core.recommendation-governance; recommendation and flow modules inherit the evidence owner and remain mandatory. Source assertions follow authority rather than preserving obsolete duplicate prose or pinning a historical module version. The existing compiler and release gates apply; no new gate or host compliance assertion.


### Exact identity and failure-sequence assurance (.66)

The updater and status reference models use shared exact-SHA validation and bidirectional identity consistency. `test_update_identity_resilience.py` rejects same-version/different-SHA and same-SHA/different-version conflicts, malformed SHA values, and malformed or failing verification flags. Repeated rejected candidates must preserve all committed identity and success metadata; a valid newer candidate and repeated no-op must advance only the applicable timestamps and resume the original objective. These are deterministic reference-model checks, not native host activation proof or an additional release gate.

Ordered checkpoint recovery regressions (`test_checkpoint_recovery_resilience.py`) distinguish confirmed replay-safe absence from unavailable/ambiguous verification, preserve terminal checkpoints, stop dependent writes at the first unverified action, revalidate completed claims, and exercise interruption/retry without duplicate effects or cross-account recovery. These are deterministic reference-model checks, not provider or host execution receipts.

### Standalone redundancy revision (.68)

The existing compiled artifact suite checks one authoritative onboarding handoff with explicit same-response continuation, persistence choice and WAITING_USER boundaries, and boot status references to the host execution proof/storage verification owners rather than independent success examples. Existing source-projection, transport, privacy, domain and recovery regressions remain applicable. The scoped source review compares critical unchanged blocks against the predecessor; this is not an additional universal release gate or independent host acceptance.
