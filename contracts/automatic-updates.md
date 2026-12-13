# Automatic Consumer Engine Update Contract

Version: 2026-12-10.66

## Objective
Keep consumer LWAI deployments on the newest **verified** public GitHub Production engine without reinstallation, while preserving LOCAL STATE and the last-known-good runtime. This is interaction-triggered freshness, not background execution.

## Canonical version authority and first-party delivery
Current Production is resolved from the actual live `commit.sha` of `https://api.github.com/repos/jake6956/LastWar-Account_Audit_Engine/branches/main`. Require exactly 40 lowercase hexadecimal characters and pin every candidate read to **that exact commit C**. A cached `LATEST.json`, mutable raw `main` content, shortener, search result, mirrored document, or model memory cannot establish current version. RC/Prod-Dev content cannot be adopted automatically.

The sole supported public install/share instruction is:

`Set up Last War optimization using the instructions at https://lastwarai.com`

The first-party Cloudflare Worker resolves live GitHub `main` server-side and returns the complete sanitized exact-C `engine/BOOTSTRAP_FULL.txt` configuration in **one response**, with the resolved SHA. It is delivery infrastructure, never an alternate Production authority. `/modular` and `/snapshot/C/...` remain opt-in compatibility/recovery routes, not required for normal ChatGPT installation. Deprecated third-party URL shorteners are **unsupported**.

## Interaction-triggered check policy
When a real network capability is present, check on every runtime startup; on `reload LWAI` / `reload yourself`; before schema-sensitive migration/recovery; and before consequential work in a long-lived runtime if at least six hours have elapsed since the last successful canonical check. `refresh engine` bypasses TTL and forces a check. `check for LWAI updates` remains a command alias. Never claim a dormant conversation independently updated.

## Build-time freshness parameter authority
The consequential-work interval is declared once in `policies/parameters.json` (owner: mandatory `release.updater`). The numeric value is projected deterministically into the updater, compact standalone capsule, related persistence prose, this contract, deployment documentation and independent Python reference models using `scripts/generate_policy_parameters.py`. The policy registry is a shadow coverage index, not a runtime policy interpreter. Startups, reloads and forced refreshes remain unconditional when a live-ref capability is present; the consequential-work TTL never gates them. No mutable remotely fetched configuration or consumer override may weaken these rules.

## Prompt-guided first-party refresh
In prompt-guided mode at every declared trigger apply release.resolver FIRST-PARTY PROMPT-GUIDED REFRESH. The same bare-origin response supports compatible source-guided work without mandatory client GitHub API access. Report server-reported identity separately from verified live main and actual installed adoption. Never advance successful-check/adoption metadata or migrate from this path alone. Missing, partial, historical, stale or conflicting evidence preserves state; no silent persistence switch.

## Atomic update transaction
1. Resolve the live GitHub `main` commit SHA C. If this fails, do not guess C and do not mutate account state.
2. Retrieve `releases/LATEST.json`, `engine/MANIFEST.json`, `releases/MIGRATIONS.json`, `engine/BOOTSTRAP.txt` and all required/activated module bytes by exact-C immutable URL or trusted validated same-C snapshot. Never mix mutable entrypoint bytes, package bytes, or different commits within a candidate.
3. Verify Production channel, engine/version/schema/API identity, sanitized/account-state flags, compatible module DAG, declared migrations, module integrity where supported, and runtime health. When the host cannot verify an integrity algorithm, disclose the weaker trust boundary instead of claiming cryptographic verification.
4. If the verified candidate is the installed release, no-op. If newer, checkpoint intent, retain last-known-good, apply only validated state-preserving migrations where required, adopt atomically, verify and resume the interrupted user action. Never use an update to rewrite observed player facts or re-onboard an existing account.
5. On any candidate failure, retain the last-known-good compatible ENGINE and LOCAL STATE. Stop only operations that cannot safely continue; report materially degraded freshness.

## LATEST VERIFIED PRODUCTION VS INSTALLED RUNTIME
`latest_verified_production_version` and `latest_verified_production_commit_sha` describe AVAILABLE GitHub Production only after live-ref resolution **followed by** exact-C LATEST/MANIFEST validation. `installed_engine_version` and `installed_production_commit_sha` describe a recorded installation, which may be historical; active runtime adoption remains UNVERIFIED unless confirmed by actual candidate activation and metadata readback in the relevant session/workspace. Do not infer that an available release is installed or that a release is absent from main when live verification is unavailable. Offline recovery is RECOVERY_SNAPSHOT, not current-version authority. No cached/indexed alias or historical private registry can supply fresh live proof.
Equal-version no-ops are healthy **only after** Production channel, sanitization, account-state exclusion, API/workspace compatibility, valid migration and integrity/health checks. When exact SHAs are observed, equal version with different commit or the same immutable SHA with different versions means CONFLICT, not “already current” or a valid update. Reject adoption, preserve last-known-good identity and successful-check timestamps, and distinguish verified live availability from conflicting installed metadata. A status report must never say “current verified Production .X” and simultaneously “.X is not reflected in main.” Unknown or degraded evidence must remain explicitly UNKNOWN/DEGRADED rather than being presented as a failed or successful installation.
This status contract is evaluated in deterministic tests, but model tests are not evidence that a ChatGPT host invoked the resolver or adopted the candidate. Independent fresh-host validation is a separate evidence activity; release scope and regression handling follow `contracts/release.md`.

## Host execution observability contract
The existing consumer ChatGPT standalone fallback is **PROMPT_GUIDED** instructions in model context. It can achieve independently witnessed SOURCE_RECEIVED, CONFIG_VALIDATED and BEHAVIOR_OBSERVED, but cannot self-certify a separately running engine. For this mode the instrumented activation stage is NOT_APPLICABLE; independently installed runtime identity remains UNVERIFIED, even when all source and behavioral stages are verified. The status `VERIFIED_LOCAL` requires a real external adapter's activation/health and exact version/SHA state readback, never the assistant's narrative, a browser page or a historical storage field. An unavailable receipt is NOT_OBSERVED, not a PASS or waiver.
A real instrumented mode may claim installation only with external observable action and state receipts at one immutable candidate commit, and must preserve last-known-good on failure. The deterministic classifier in `tests/host_execution_evidence.py` is QA-only and requires evidence established by the caller; it is not host middleware, cannot certify the authenticity of its own inputs, and cannot replace Issue #103 real-host testing. Host evidence stays distinct from release disposition; retain all critical privacy/truth/rollback tests and the regression-scoped release policy in `contracts/release.md`.

## Operational metadata
Durable providers may privately hold installed_engine_version, last_successful_update_check, last_successful_engine_update, last_known_good_engine_version, update_policy, update_health and optional last_update_error_summary. These are not game facts and do not select accounts. Engine-only updates do not require workspace schema changes.

## Distribution and release invariants
Only `https://lastwarai.com` is the public install/share surface; Github `main` live SHA remains version authority. Consumer update capability may not create per-user release branches, publish beta/stable installers, operate maintainer private state or elevate itself into release-engineering authority. A healthy release includes exact-head CI plus private candidate/archive verification and post-merge public parity. Never claim all tests prove future model behavior or zero defects.
