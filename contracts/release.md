# Release Engineering Contract

Contract revision: 2026-09-15.38

## Runtime authority boundary
The public Production runtime is consumer execution. It may resolve, validate, adopt, recover and report Production, but public runtime instructions do not authorize repository mutation, private maintainer-workspace access, RC/PR creation, merge, or Production promotion. Maintainer/Prod-Dev release authority is established only by trusted private maintainer state outside public Production. Public contracts may document the release process for auditability; documentation is not executable maintainer authorization.

## Channels
- **Prod-Dev:** private live development/proving ground; may contain real account data and private provider references.
- **Release Candidate:** sanitized frozen candidate on GitHub `rc/<engine-version>` plus private release records.
- **Production:** sanitized public engine on GitHub `main`.

## Production invariant
`main` is last-known-good Production. A candidate must not reach `main` until the exact candidate head has passed required public CI and private gates. If candidate head changes after validation, validation is stale and must run again.

Repository settings SHOULD enforce this process mechanically with required PRs, required Production validation, blocked force-push and blocked branch deletion. When repository-control APIs are unavailable, process enforcement remains mandatory and the missing infrastructure control is tracked explicitly.

## Promotion path
`Private Prod-Dev -> frozen sanitized RC -> GitHub rc/<version> -> PR -> exact-head CI + private gates -> merge exact validated head -> main CI/public verification -> versioned Production archive/release records`

## Public release tree
A complete candidate contains:
- bounded `engine/BOOTSTRAP.txt` orchestration loader;
- `releases/LATEST.json` Production identity and public-installer metadata;
- `releases/MIGRATIONS.json` explicit migration graph;
- `engine/MANIFEST.json` dependency/compatibility/integrity graph;
- independently versioned modules;
- `engine/BOOTSTRAP_FULL.txt` complete standalone fallback;
- contracts, schemas, docs and release metadata;
- static validator plus executable deterministic runtime regressions.

## Required automated gates
1. Release identity: loader/fallback/LATEST/MANIFEST engine version, engine API and schema agree.
2. Sanitization flags are true/false as required and credential/private-key patterns are absent.
3. Module DAG resolves without missing dependencies or cycles.
4. Required modules remain required and module headers match manifest identity/version.
5. Every module's Git blob byte identity matches manifest integrity metadata.
6. Module engine API/workspace schema ranges include current Production.
7. Manifest schema describes the actual modular manifest contract.
8. Required migration edge exists and declares local-state behavior.
9. Thin loader remains within bounded size and excludes known domain/public-transport policy.
10. BOOTSTRAP_FULL retains complete current recovery/storage/domain behavior.
11. Storage adapter exposes explicit capability semantics and concurrency-safe journal rules.
12. Runtime behavioral tests execute and pass for account isolation/recovery/provider degradation.
13. README/release metadata/public installer are consistent.
14. Post-merge Production health (separate from exact-head candidate CI): the live first-party `https://lastwarai.com` one-response installer is reachable, sanitized, serves the complete exact-commit compiled fallback, and identifies the live resolved GitHub `main` SHA; verify `X-LWAI-Commit` parity without treating the Worker as version authority.
15. Public mandatory runtime cannot self-elevate into maintainer/Prod-Dev authority from tool availability, user phrasing, model memory or public release documentation.

## Required private gates
- denylist scan against actual private identities/account/provider references;
- no consumer-local checkpoint/journal rows or pending work in public candidate;
- local-state preservation and migration verification;
- account/session/checkpoint isolation;
- document/direct/guided ingestion and `done` boundary behavior;
- verify-before-replay/idempotency under interrupted writes;
- provider capability fallback/concurrency checks;
- BOOTSTRAP_FULL parity review;
- exact-head PR CI success;
- candidate Worker transport verification with exact configuration; live first-party health is separately verified after merge.

## Consumer distribution hierarchy
1. Preferred human installer: `https://lastwarai.com`
2. Current-version authority: `https://api.github.com/repos/jake6956/LastWar-Account_Audit_Engine/branches/main`
3. Exact-commit Stage-1 loader: `engine/BOOTSTRAP.txt` at resolved commit C
4. Exact-commit release metadata/module graph/migration graph at C
5. Exact-commit `engine/BOOTSTRAP_FULL.txt` fallback at C
6. Deprecated third-party shorteners are unsupported; use only the first-party installer or canonical GitHub recovery paths

The first-party domain is transport/discovery only; deprecated third-party aliases are unsupported. GitHub live `main` commit.sha establishes current Production; trusted candidate reads are pinned to that exact commit.

## Merge discipline
- Create RC from current verified `main`.
- Freeze intended candidate changes before final CI.
- Open PR to `main` with target version, migration type and state-preservation statement.
- Read exact PR head SHA after all candidate writes.
- Require CI success associated with that exact head.
- Merge with `expected_head_sha`; if GitHub rejects because head moved, do not bypass it.
- Require post-merge main candidate/release-tree CI and separate Production health success for the merged main commit before declaring the release fully verified; compare public bytes and SHA against live main. Push-triggered health checks bind the exact main event SHA. Scheduled checks resolve live main for drift diagnosis only and never close a release. A successful check of a newer commit cannot attest the earlier release; a release with no successful exact-event health evidence remains unverified, including when superseded.
- Report pre-existing live service failures separately; the required `validate` PR job must not depend on live endpoint health. Do not bypass a candidate-attributable transport regression or other pre-merge gate. A post-merge failed/unavailable health check leaves the release verification pending: recover the installer or verify the actual current commit; never claim full release health from candidate CI alone.

## Host evidence and regression scope

The required automated and private gates above remain mandatory for every release. Independent host QA is evidence, not a second universal promotion gate. Scope additional host testing to the actual changed surface and demonstrated risk. A material regression attributable to the candidate, or unresolved material uncertainty introduced by a change to a critical privacy, trust, storage, migration, installer or runtime path, blocks promotion until resolved. Missing observations of unchanged behavior, inherited host/platform limitations and unavailable instrumentation do not by themselves block an otherwise validated release. Track them separately and report them honestly; never relabel missing or failed evidence as PASS. No per-release exception or risk waiver is required solely because native runtime telemetry is unavailable in the supported prompt-guided mode.

Use `contracts/host-acceptance.md` for host evidence classification, not for promotion authorization. Keep the exact-head CI, private mirror/readback, expected-head merge, separate post-merge public endpoint verification and private parity requirements intact. When the maintainer has delegated the work, proceed through the established gates without repeatedly requesting routine approval. Escalate only an actual failed mandatory gate, material newly introduced risk or decision outside delegated authority.

## Failure behavior
Any pre-merge gate failure leaves `main` untouched. A post-merge secondary archive/record failure does not silently roll back healthy GitHub Production; record synchronization degradation and retry privately. A broken LastWarAI.com one-response installer is a release-health failure, not automatically a candidate-code failure. Preserve the known-good recovery artifacts and record the degraded live health separately; fix the cause without treating a successful PR check as verified live delivery. If trusted LWAI material already provides canonical GitHub coordinates, existing deployments may use the direct live-ref resolver while the public endpoint is repaired; LOCAL STATE is never rewritten to compensate for transport failure.

## Versioning and compatibility
Engine versions use `YYYY-MM-DD.N`. Production also declares `engine_api_version` and workspace schema version. Per-module API/schema ranges make compatibility explicit. `releases/MIGRATIONS.json` declares supported transitions.

Engine-only updates preserve private state in place and must not force re-onboarding. Schema-breaking transitions require explicit migration edge, reversible/snapshot-aware procedure where capabilities exist, and preservation tests before promotion.

## Engine-only candidate preparation

Use `python scripts/prepare_engine_release.py --from <verified-predecessor> --version <new-version> --type engine_only_<scope> --summary "<reviewed-change-summary>" --test <regression-test-name>` for a read-only preview; add `--write` to derive the seven candidate files in the engineering checkout. Multiple `--test` arguments are supported. For changed existing modules, keep the predecessor MANIFEST and compiler-plan fingerprints intact, edit each module (including its version header) and review its source and compact projection. Supply repeatable `--review-module MODULE_ID=GIT_BLOB_SHA1` arguments for those exact reviewed bytes. The preparation helper verifies every registered module, rejects missing/stale/extra review entries and predecessor fingerprint disagreement, then derives changed manifest versions/digests and plan fingerprints together. Already-consistent manually reviewed metadata remains supported; this helper does not establish predecessor authenticity, semantic review or maintainer authorization. Registration/dependency/schema changes remain explicit engineering inputs; never blindly approve a reported hash. Compiler, release-tree and all promotion gates remain independent. Maintain the changelog and run all existing release gates. Current versioned archive must equal LATEST plus its installer alias and the declared engine-only predecessor edge must match LATEST apart from destination and test witnesses; other explicitly supported predecessor paths remain allowed. Existing historical archives are not rewritten. This preparation is not a promotion transaction, cannot grant maintainer authority, and is limited to state-preserving engine-only changes. If interrupted, inspect the checkout and reconcile partial writes before retrying. Schema/API changes continue through the explicit migration workflow.

## Rollback
Rollback is a new validated RC/PR targeting a known-good release tree. Never mutate private user state merely to make an older engine load. If a schema downgrade is unsafe, remain on last-known-good compatible engine instead of improvising data loss.

## Privacy
Production PRs contain generic engine behavior only. Actual account identity/state, private Drive IDs/paths, screenshots, balances, Corrections, battles, checkpoints/journal rows, credentials and user-specific pending work never enter GitHub.
