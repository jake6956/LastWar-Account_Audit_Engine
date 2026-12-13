# LWAI Policy Architecture — Omega workstream

Status: **SHIPPED ENGINEERING-ONLY SHADOW REGISTRY, PARAMETER PROJECTIONS AND IMPACT ANALYSIS** (through .60). This is one workstream under the permanent [Omega doctrine](architecture.md#omega--governing-engineering-philosophy), not an independent runtime authority or the full Omega roadmap. Historical pass notes below retain their original context.

## Policy workstream objective

Make LWAI **policy-consistent by construction, evidence-driven in operation, and provably honest about what the host actually executed**. Every reusable governing requirement should have a single defensible owner, a machine-checkable trace to consumers, executable tests where possible, a documented precedence, immutable release provenance, and safe behavior on uncertainty. Policy configuration should become easy to change without duplicating authority or degrading account privacy, decision quality, recoverability, or user experience.

This is a bounded engineering workstream, **not** a promise that an LLM always obeys prose or that all defects can be eliminated. Genuine compliance requires deterministic gates wherever tools can enforce them and observed fresh-host evaluation where they cannot.

## Landscape and what not to rebuild

Production already has:

- `engine/MANIFEST.json`: module ownership, required/optional activation, compatibility, and immutable identity.
- `release.resolver`, `release.updater`, `release.runtime`, `release.bootstrap`, `release.dispatcher`: live ref, freshness, adoption, module lifecycle and safe fallback.
- `core.operating`, `core.recommendation-governance`, `core.state-freshness`, `core.persistence`, `core.preferences`: non-negotiable evidence, decision, privacy, account, and user-choice floors.
- Seven manually curated standalone capsules and a deterministic compiler whose `source_module_digests` require review when a source module changes; this is a **projection** of the same runtime, not separate product logic.
- Existing contracts, unit tests, CI, recovery packages and private maintainer release gates.

Consequently, a giant new `core.policy` that restates those contracts would create **more** drift and a recursive authority problem. No policy code may grant itself maintainer authority, bypass the host system/developer instructions, decide current GitHub `main` without the live resolver, access another account, or relax the privacy/evidence/recovery floors.

## Authority and precedence

1. Host/system security, authorization and privacy restrictions are external immutable constraints.
2. Verified live GitHub `main` SHA, commit-pinned sanitized manifest/modules and validated recovery rules establish *which* engine can run. A policy manifest cannot change this bootstrap trust root.
3. Existing global invariant owners establish minimum acceptable behavior (source/evidence, account isolation, safe update/recovery, decision gates). A specialized module inherits applicable invariants; it may extend or specialize compatible behavior and use defaults only as explicitly delegated. Additive governance is not additive restriction.
4. Domain-specific rules optimize within applicable invariant bounds. User goals and account preferences choose among safe alternatives, never change security or factual authority.
5. Historical release notes, private workspace projections, model memory and external advisory sources never override the current exact-commit runtime or private canonical account state.

The phrase *stricter wins* is safe only when restrictions are comparable. Incompatible rules with different meanings require explicit adjudication and should **block promotion**, not silently combine via a numeric `priority` or permissive override switch. Privileged break-glass access remains governed by the separate verified maintainer-only workflow, not public policy.

## Policy contract types and responsibilities

- **Immutable trust/safety floors:** Cannot be overridden by a consumer policy. Some are external host constraints; others live in mandatory existing core/release modules.
- **Cross-cutting invariants:** Goal-first, evidence provenance, account-isolation, recovery, source authority, safe irreversible action. Owner must be a mandatory public module; public policy registry maps consumers and proof surfaces.
- **Parameterized invariants:** Example: long-lived consequential-work freshness threshold. A future policy value may be single-source and deterministically projected, **only after** an exact semantic ownership and compatibility audit. Initial shadow registry checks the existing six-hour text/constant across surfaces but cannot change it.
- **Domain rules:** Remain in their domain modules. A public policy control may map applicability and required preflight but must not become a second source of hero/gear/season mechanics.
- **Private maintainer release gates:** Stay in private maintainer orchestration and durable private journals. A public registry can require consumer/maintainer separation but cannot publish private gate mechanics, private IDs, permissions, archives or telemetry.

## Bidirectional impact analysis

**Policy → module:** For every policy control validate a unique owner, mandatory ownership, source assertions, applicable public modules, dependencies (acyclic), contract/compiled projections, and regression-test surfaces. Before changing a rule, compute its exact consumer/module/capsule/test blast radius and identify privacy, API/schema, compatibility and migration consequences.

**Module → policy:** For every manifest module derive all applicable cross-cutting rules, detect missing only-blanket coverage, trace its governing owner and required preflight/host boundary. When adding a module or changing its `MUST`-level behavior, rerun the inverse map. A static word/anchor checker is a drift sentinel, **not** proof that prose has identical meaning or will be obeyed in a live model; human semantic review and executable tests remain required.

The public `policies/registry.json` begins in `shadow` mode and **indexes existing owners**. `scripts/validate_policy_registry.py` fails closed on missing/invalid owners, paths, duplicate controls, unresolved applicability, policy-dependency cycles, assertion mismatches, missing tests and incomplete module coverage. It does not evaluate player data or install untrusted runtime code. The exact control-to-module crosswalk is reproducible with `python scripts/validate_policy_registry.py --json`.

## Threat model / negative tests

| Failure mode | Required defense |
|---|---|
| Recursive governor / dynamic privilege escalation | No policy may authorize or update its own trust root; owner and schema validation fail closed; maintainers remain private |
| Mutable GitHub/cache mix | Resolver must pin one live SHA and all candidate bytes; recovery snapshots cannot claim live currency |
| Missing/duplicated policies or owner drift | Bidirectional graph validation, unique IDs, mandatory owner, test and projection inventory |
| Semantically conflicting policies | Static drift sentinels plus manual semantic audit; no automatic generic “stricter” merge for incomparable constraints |
| Generated standalone divergence | Deterministic compiler parity + source-module digests + governing control audit |
| Configuration becomes stale state | Separate current available Production, installed engine, and actually executed fresh-host evidence |
| Runtime update or policy change corrupts account facts | Atomic update, exact migration edge, local-state firewall, checkpoint and rollback tests |
| Private control plane leaks to consumer | Public sanitized source/CI checks; private maintainer journal/attestation never included in export |
| Unbounded rule loading/context bloat | Policy crosswalk is machine-readable; avoid reprinting all policies into every module; enforce size budgets |
| LLM claims execution it never performed | Traceable observed action/ref/readback evidence; missing signals produce `not verified`, never fabricated success |
| Canary/host failures under real provider latency | Fail to last-known-good or block unsafe operation; do not turn advisory alarms into account mutations |

## Historical delivery sequence and ongoing work

### Pass 0 — Baseline and threat audit (completed)
Pinned `.56` Production, catalogued 23 modules and duplicated update/governance surfaces, reproduced all 260 existing tests in a Git-equipped test environment, and recorded private checkpoint intent. The downloaded ZIP lacked Git metadata; four tests initially errored for harness reasons and passed once the local test fixture had an initialized Git repository. Do not misclassify this as a Production regression.

### Pass 1 — Source-bound shadow governance (shipped in .57)
Introduce registry + strict validator + mutation/negative tests + CI/release-tree enforcement and this RFC. **Zero user-visible runtime change.** Update plan after checking both policy→module and module→policy coverage. CI must reject inconsistent ownership, missing owner/consumer evidence, stale duplicate threshold projections and unregistered modules. This work shipped in .57; the earlier .56 baseline is historical.

### Pass 1 adversarial re-audit (2026-12-09; shadow revision 2)

Full-repository search found two additional **current** six-hour projections not in the initial mapping: `tests/reference_runtime.py` and `docs/deployment.md`. Both are now in the drift inventory and checked. Historical migration strings remain historical evidence, not current parameter sources. The compiled fallback is separately checked for byte-identical deterministic parity.

A separate *semantic* ambiguity remains: `core.persistence` says startup performs a lightweight `LATEST.json` check, while mandatory `release.resolver` explicitly requires a **live GitHub `main` SHA first, then exact-SHA pinned LATEST/MANIFEST/modules**. This appears to be imprecise shorthand, not proof of a broken loader, but it is unsafe to leave as divergent operating prose. Resolve it in the next **versioned runtime-owner change** with exact-commit module digest, standalone capsule, compiled artifact and source-order regression updates; do not modify a mandatory `.56` module inside this shadow candidate. The Python update-controller reference models version/adoption transitions but does not independently prove real live-ref network behavior. Fresh-host evaluation remains necessary.

The initial crosswalk's 167 control↔module applicability edges are **scope associations**, not 167 successfully executed enforcement checks. Its current validator proves names, ownership, source sentinels, tests and graph consistency; it does not claim formal semantic equivalence, native host interception, or automatic conflict arbitration.

### Pass 2 — Single-source parameters and deterministic generation
Decouple selected *parameters* (start with freshness) from duplicated prose by introducing a reviewed, versioned canonical policy spec and deterministic render/validation pipeline for module text, standalone capsule and Python reference. No runtime-fetchable policy toggle. Validate unit conversion/timeout semantics, provider rate limits, long-session vs startup boundaries, degraded fallback and unchanged-version no-op. Adopt a changed threshold only after explicit compatibility and fresh-host evidence; do not sneak a TTL change into a registry migration.

### Pass 3 — Optional `core.policy` evaluation (not implemented)
Only after shadow audits demonstrate real value: add the smallest mandatory `core.policy` facade for **cross-module applicability, conflict detection and preflight reporting**, not a second implementation of the existing governor modules. Bootstrap trust root remains manifest/resolver; `core.policy` cannot supersede `core.recommendation-governance` or `core.persistence`. Require manifest DAG/API/schema/integrity, compiler owner/capsule mapping, test/budget parity and isolated rollback; if size and ambiguity exceed benefit, *do not add the module*.

### Pass 4 — State-machine proofs, impact simulation and verification evidence
Add policy-diff impact maps, property-based transition tests, failure injection, source/sink coverage checks, and verified execution evidence: exact Production SHA checked, loaded/adopted SHA when actually verified, last-known-good, missing provider capability and checkpoint status. Distinguish model narrative from tool-observed actions. Evaluate fresh-host sessions and providers; no fabricated telemetry or silent public collection of private player data.

### Pass 5 — Release automation and continuing governance (opportunity, not a new gate)
Exact-head RC/private sanitized mirror attestation → PR/CI → expected-head merge → post-merge public endpoint parity → private artifact/module/release/Workspace/State Health projection readback. Align with the existing private maintainer release contract. Do not replace private gate records with public policy. Monitor drift on changes and repeat the **full bidirectional audit** at each iteration and after every release.

## Engineering review approach

1. Re-resolve live Production, checkpoint, active code, outstanding failures and prior verified writes.
2. Analyze policy→module and module→policy deltas, explicit goals, threat landscape, regressions, host realities and context/budget cost.
3. Choose the smallest value-producing slice, document the hypothesis, negative cases and no-change boundary.
4. Implement only the owning surfaces; do not edit generated artifacts directly; rebuild projections deterministically.
5. Run unit/static/security/privacy/release/compiled tests, repeatability tests, and fresh-host checks when possible. Do not confuse CI success with live model compliance.
6. Re-audit the entire graph and adjust this roadmap. Use the existing maintainer release pipeline; preserve a resumable checkpoint if incomplete. Reevaluate the review approach itself for useful simplification.

## Policy-workstream fitness measures

- **100% of registered cross-cutting controls** have a unique mandatory owner, applicable-module coverage, evidence surfaces and negative regression tests.
- **100% of public manifest modules** map back to applicable controls; new modules cannot enter without at least one nonblanket control.
- **0 unresolved source/projection drift** at promotion; deterministic built full fallback matches manifest and release source.
- **0 verified unauthorized account mutations** in update-policy regressions; no private maintenance artifacts leak into public builds.
- Report exact **fresh-host check/adoption success vs inconclusive** without inventing compliance metrics; define SLOs only after measuring real hosts and provider access.
- Do not increase hard instruction budgets, normal interaction latency or user interruptions as an unacknowledged governance side effect.

## Decisions deliberately deferred

The six-hour to 30-minute change in Issue #98 is a **separate policy decision** requiring measured host/provider impact. Signing policy bundles, remote toggles, autonomous background agents and automatic consumer telemetry are not authorized by this RFC. A formal policy interpreter that permits external mutable instructions is explicitly rejected.

## Rebaseline under Omega (.61)

The logical Global > Systemic > Module hierarchy is defined in `docs/architecture.md`. Registry `owner_module` and `applies_to` are ownership/applicability evidence, not a global/systemic/module classification or a complete policy inventory. Audit existing controls and actual consumers first; do not introduce a new schema or runtime traversal solely to label layers. The next implementation slice should follow demonstrated need, including semantic projection simplification, behavioral resilience and release-operation reduction. The existing impact report and registry remain engineering tools.

## Pass 2 implementation — Production 2026-12-09.57 (not host compliance proof)

- A private, immutable GitHub release candidate may carry a **build-time-only** `policies/parameters.json`: `release.consequential_freshness_minutes = 360`, owned by `release.updater`. It cannot grant overrides, background execution, a new resolver or maintainer rights.
- `scripts/generate_policy_parameters.py --check` compares six bounded parameter projections across five files. Persistence delegates update timing and transaction to `release.updater`; the compiled configuration includes the exact timing section, eliminating its separate numeric TTL projection. Its compact transaction delegates to the shared resolver, status and execution-proof boundaries; the full modular transaction remains the authoritative detailed procedure. `--write` preflights all anchors before writing any file and is used only in Engineering. Historical changelog statements are not regenerated. A changed value requires explicit independent release acceptance changes and a normal versioned PR/CI/mirror promotion.
- The 360-minute value and existing startup/reload/force semantics remain unchanged in this candidate. The 30-minute option from Issue #98 remains evaluation-only.
- `core.persistence` startup language now requires `release.resolver` to obtain the live branch SHA **before** reading exact-SHA pinned LATEST; no raw-main LATEST or cached index can establish current Production.
- All runtime text and compiled fallback retain their existing authority chain. No `core.policy` runtime module is introduced.
- Re-audit after any parameter or module modification: check every generated projection and all module→policy memberships, run mutation/transaction-failure tests, rebuild compiled output deterministically, and track live-host behavior as independent evidence under the regression-scoped release contract.

### Additional policy↔reference-model reconciliation (Pass 2)

The second functional pass discovered that `tests/reference_runtime.py` previously checked a six-hour age threshold even for inconsequential messages, while the normative `release.updater` contract requires *consequential work* at that boundary. The reference model now takes explicit `consequential`, `reload`, `schema_sensitive` and `force` flags and matches the owning module's trigger semantics. Existing `tests/update_controller.py` also previously recorded a healthy, successful no-op for a malformed, unsanitized, RC-channel, or older *equal/lower-version candidate*. Its state machine now requires a valid sanitized Production identity for a successful no-op and degrades without changing installed or last-known-good engine on invalid/stale candidates. This is a model and regression improvement; real-host behavior still requires separate observed evidence.

## Pass 3 — truthful available/installed state and model invariants (shipped in .58)
Cross-audit against the verified .57 implementation identified a remaining reference-model defect: equal-version candidates with failed API, workspace, migration, integrity, or health validation were still classified as healthy no-ops. The reference updater now validates all candidate flags before any same-version return. A separate evidence-typed status model tracks live-verified available Production, offline recovery, recorded installed version, and verified local adoption independently.

The policy graph continues to treat `release.updater` as owner, `release.resolver` as source authority, and host/security boundaries as immutable. No new `core.policy` runtime module is introduced. Status fields must not infer that latest available means installed, or that failure to resolve latest means a release is absent from main. The synthetic reference model is not live-host evidence; trusted caller input must be established by actual GitHub `main` and exact-C pinned validation. An equal version with a different verified SHA is a conflict, not an unqualified no-op.

Release review must re-run both policy→module and module→policy mappings, check compilation and instruction budget impact, test malformed evidence, and retain negative host-compliance limitations in Issue #99.

## Release governance correction — .59

Review of .55–.58 identified the late-.58 blanket exact-candidate host gate and version-specific exception as release-process regressions. Restore the established exact-head source, privacy, mirror, CI, endpoint and post-merge gates. Host evidence remains truthful and diagnostic; changed critical surfaces receive proportionate regression testing. Known unchanged host limitations and unavailable native instrumentation are not recurring release blockers. Retain .56 source purity and manifest hardening, .57 shadow ownership and parameter projection, and .58 status/integrity improvements. Do not introduce another policy interpreter, recurring exception or separate approval loop.


## Pass 4a — engineering-only source-to-sink impact report

`python scripts/policy_impact.py --base <40-hex-commit> --candidate <40-hex-commit>` reads exact tracked Git blobs into isolated temporary snapshots, audits both shadow registries and parameter projections, checks module and capsule ownership/fingerprints, and produces a sorted JSON report. It traces changed module/contract/projection/test sources to direct controls, dependent policies, applicable modules and reverse module dependencies using the union of old/new graphs. Removed or retargeted witnesses remain visible; changes in wildcard applicability and capsule ownership are detected. It reports reverse coverage and relevant witness/capsule paths, and leaves unbound paths explicit for semantic review. Affected modules are conservative review scope, not proof of a behavior change. It does not prove semantic compatibility or host compliance, grant policy authority, change TTL, or introduce another mandatory runtime module. Only compatible shadow registry snapshots are supported; malformed or absent inputs fail closed.

PR CI produces the report against the exact event base/head without changing the established promotion gate sequence. Existing release validators and full regressions still determine source consistency; semantic risks are assessed under the release contract. The report is not a new human approval or per-release exception gate.
