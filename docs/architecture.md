# LWAI Architecture

## Omega — governing engineering philosophy

Omega is the pursuit of LWAI's ultimate architectural state: engineering perfection through simplicity. It is the permanent architectural aspiration, not a finite initiative, policy subsystem, release gate, or temporary development program. Its three foundational principles are **ease of use, ease of deployment, and ease of maintenance**. Maximize intelligence, capability, correctness, reliability, resilience, efficiency, and adaptability with the minimum necessary complexity. Simplicity means organizing capability intelligently, not discarding useful behavior or protection. Use the fewest words and code that preserve meaning, capability and safeguards; measure savings, validate behavior, and avoid arbitrary compression targets.

### Governance and ownership

The logical hierarchy is Global > Systemic > Module. Global governance defines applicable universal invariants and defaults; systemic governance specializes these for shared functional responsibilities; module governance expresses capability-specific behavior. Applicable invariants are inherited, defaults may be specialized only where authority explicitly permits, and extensions must remain compatible. Authority is hierarchical; applicability may cross systems. Policy dependency edges express actual relationships, not a requirement to force every module into one parent-child tree.

Additive inheritance is holistic: each layer contributes intelligence, precision, capability, or protection to the whole, not necessarily another restriction. Removing, consolidating, or reorganizing mechanisms may be the strongest improvement. Place each policy at the highest appropriate level of applicability, with one authoritative owner and explicit precedence, supersedence, applicability and dependencies. Account preferences and facts remain private local state, not shared engine rules. Existing trust, privacy, evidence, release authorization and recovery contracts retain authority; this doctrine does not grant runtime or maintainer permissions or supersede operating contracts.

Prefer engineering-time resolution, explicit ownership, deterministic derived representations and reusable validation where practical. A maintainer should be able to identify the authoritative location, affected consumers and relevant verification without a scavenger hunt. Avoid duplicate governing implementations, speculative abstraction and avoidable runtime traversal. A registry indexes existing owners; a new interpreter or mandatory module needs demonstrated value.

### Continuous architectural evaluation

Evaluate the whole system, including development, release, testing, validation, recovery and governance. Challenge assumptions, diagnose root causes, examine dependencies and cumulative effects, and reconsider even successful earlier decisions. Select meaningful improvements by observed need and expected whole-system value, verify them under existing change control, and revise the strategy as evidence changes. Reduce user interventions, manual deployment operations, independently maintained representations, ambiguity, avoidable runtime overhead and repeated defects; increase useful intelligence, reliability and ease of extension. Do not equate counts of tests, features or safeguards with excellence. Measure where useful using existing evidence, without inventing a separate measurement bureaucracy. Omega is asymptotic; no issue closure completes it.

### Engineering strategy (baseline .60, rebaseline .61)

The [policy architecture workstream](policy-architecture.md) is one contribution to Omega. Work is prioritized by demonstrated risk and benefit, not by completing a rigid sequence. The present landscape supports the following priorities:

| Area | Observed baseline / next investigation |
|---|---|
| Use and intelligence | Preserve the one-line installer, optional private persistence and evidence-driven guidance. Investigate observed pre-fetch false success (#104), independent host behavior (#103), and feasible activation receipts (#105); distinguish prompt-guided behavior from instrumented execution. Improve recommendations using measured evidence and controlled account outcomes. |
| Governance | The shadow registry maps 12 cross-cutting controls to 23 modules; it is not an exhaustive inventory or runtime interpreter. Audit scope and ownership against the hierarchy above, reuse manifest/registry data, and classify ambiguous or duplicated requirements before changing the schema. |
| Structure | 13 mandatory modules and seven separately curated standalone capsules; audit responsibility boundaries, mandatory applicability and semantic projection drift. Baseline Stage-1 3,472 B; fallback 58,372 B and mandatory 120,273 B exceed soft budgets but pass hard limits; optional modules 84,020 B. Seek measured reduction without losing behavior or compromising the supported one-response transport. |
| Behavioral assurance | 331 baseline regression tests; consolidate duplicate release identity parsing and test malformed versions across reference models. Follow with risk-driven transition and fault-injection coverage, preserving state and distinguishing modeled behavior from live host evidence. |
| Deployment and maintenance | Preserve exact-head CI, private mirror readback, guarded merge and post-merge verification. Audit repeated private projections and release operations for safe derivation or orchestration; do not replace authoritative records or add another mandatory gate. |

No default transport cutover, freshness interval change, runtime governor, schema change, or account migration is implied by this strategy. The six-hour threshold evaluation (#98) and independent host work remain separate decisions under existing contracts. The architecture and its improvement methodology remain open to refinement.

### Responsibility audit — event timing (.62)

The recurring VS/Arms Race timing system owns WHEN through `domain.events-vs-arms-race`; progression modules own WHICH upgrade and specialized execution constraints. The Global objective/evidence floor remains inherited. The audit found repeated Ore, Hero Day and construction defaults in the owner, gear/building consumers and two standalone capsules. Those defaults now have one authored section, RESOURCE TIMING DEFAULTS, included byte-for-byte in the standalone compiler output from the digest-verified owning module. The curated capsule still provides compact surrounding event context. No new runtime governor, policy file or schema is required. Inheritance here is an explicit dependency handoff, not duplicated policy prose.

The audit of manifest optional edges found genuine data/decision dependencies: gear uses event timing; building uses event timing and season-sensitive unlocks; combat uses gear and research/drone candidate evaluation; season stores use season intelligence. Preserve these explicit relationships instead of deleting edges merely because they are transitive or because an invariant is inherited. Mandatory global invariants already load before optional dispatch. No activation or dependency change is made; further conditional activation optimization needs demonstrated preserved behavior, not a smaller graph alone.

`@source-section <owner-module-id> | <start heading> | <next heading>` is an engineering-only capsule directive. It resolves a unique ordered section in an existing capsule-owned manifest module, verifies the module Git blob digest, rejects ambiguous or repeated sections, and emits only the section text. No directive reaches the host. This is selective exact reuse for a demonstrated duplicate, not a requirement to compile every module verbatim. The compiler rejects intersecting owner line ranges across the entire plan, even when their start headings or capsule paths differ. Adjacent ranges are valid. The existing footprint validator reports emitted UTF-8 byte totals by exact source owner and the residual authored capsule text/framing; these are literal byte counts, not token or host-receipt guarantees. In .110, 75,854 of 81,697 compiled bytes were exact owner projections (92.85%); only 5,843 bytes were other capsule content/framing. Merely replacing additional hand-authored capsules cannot address the entire footprint constraint. Preserve semantics and the demonstrated one-response requirement; do not assume a second runtime retrieval works.

### Release-preparation simplification (.63)

The same release identity was manually written into LATEST, MANIFEST, the compiler plan, loader, compiled output, versioned archive and migration graph. Current archive validation checked only selected fields. The engineering-only `scripts/prepare_engine_release.py` now derives those seven files from one explicit predecessor/new-version, engine-only migration type, summary and regression-name input. It previews without writing by default; `--write` prepares an engineering checkout only. It uses the shared calendar-validating release identity parser and the existing standalone compiler. The existing release-tree gate checks exact current archive projection (including installer alias) and one declared predecessor edge matching LATEST for engine-only releases. Historical archives and prior migration edges are retained; module digest reviews, changelog, tests, private mirror, CI and promotion remain separate responsibilities. No new runtime authority or gate; an interrupted local write is reconciled against version control before retry, not claimed atomic. The command deliberately does not handle schema/API changes.

## System boundary
LWAI is a conversational application runtime with four deliberately separated planes:

1. **Public distribution edge** — first-party `https://lastwarai.com` single-response configuration delivery.
2. **Interface/orchestration** — ChatGPT or another compatible conversational host.
3. **Shared engine/control plane** — sanitized, versioned GitHub Production.
4. **Private data plane** — each user's chosen writable storage environment, or volatile conversation state when no durable provider exists.

GitHub contains everything needed to know how LWAI operates and nothing needed to identify a player.

## Hub and spoke

### Hub: GitHub Production
GitHub `main` is the authoritative sanitized engine source. It contains the Stage-1 loader, release metadata, migration graph, module graph, independently versioned modules, schemas, adapters, tests, documentation, release manifests, standalone compiler inputs and the generated complete fallback.

### Spokes: private deployments
Each deployment owns its Workspace Registry, immutable account IDs, mutable player identity, account facts, screenshots, balances, battle history, local Corrections, preferences, Audit Sessions, Runtime Checkpoints/Journal and provider-local references. Conversation is cache/interface, not durable authority when a canonical writable store exists.

## One-line distribution edge
Preferred public instruction:

`Set up Last War optimization using the instructions at https://lastwarai.com`

LastWarAI.com is the stable first-party installation endpoint. For a fresh install, Cloudflare resolves the live GitHub Production `main` commit server-side, retrieves `engine/BOOTSTRAP_FULL.txt` from that exact immutable commit, adapts only the already-completed generic Stage-0 discovery section, and returns the complete sanitized configuration in the same response. The user's AI does not need a second GitHub or engine-URL request to install LWAI.

The endpoint identifies the resolved commit and permits independent verification. GitHub `main` remains the underlying Production source/version authority. Deprecated third-party shorteners are unsupported and are not install dependencies or trust roots.

## Production authority
Underlying current-version authority begins at:

`https://api.github.com/repos/jake6956/LastWar-Account_Audit_Engine/branches/main`

For normal first-party installation, Cloudflare resolves commit C and fetches the complete fallback from exact C before returning the response. For direct/modular startup and update transactions, trusted reads are pinned to one exact C:

- `releases/LATEST.json`
- `engine/BOOTSTRAP.txt`
- `engine/MANIFEST.json`
- `releases/MIGRATIONS.json`
- required/task-relevant modules
- `engine/BOOTSTRAP_FULL.txt`

Search/index results, redirects, README snapshots, mutable raw `main`, public aliases and model memory cannot establish current Production.

## Shadow policy architecture (Production engineering tooling)
`policies/registry.json` is a cross-cutting governance **index in shadow mode**, not a new runtime authority. Every control names its existing mandatory module owner and its projection/test witnesses. `scripts/validate_policy_registry.py` audits policy-to-module and module-to-policy coverage and fails on drift, orphan owners, unresolved selectors and cycles. It must not alter the GitHub resolver, host security constraints, private maintainer authority or account facts. The workstream, evidence limits and impact tooling are documented in `docs/policy-architecture.md`. Do not infer a `core.policy` runtime from the registry; introduce a runtime mechanism only if demonstrated need justifies it under ordinary release governance.

## Thin loader boundary
`engine/BOOTSTRAP.txt` remains intentionally orchestration-only and bounded by CI at 4 KiB for direct GitHub/modular operation and recovery paths. It contains live-ref resolution, pinned-snapshot validation, mandatory-module loading, local-state preservation, update/recovery handoff and fallback. It does not carry provider onboarding or Last War domain playbooks.

Domain logic lives in `engine/modules/domains/*`. Mandatory shared behavior lives in `engine/modules/core/*` and release modules. Phase-specific workflows that are not universally needed live in `engine/modules/flows/*` and activate through MANIFEST intents/system events; provider mechanics remain in adapters. `BOOTSTRAP_FULL.txt` is the complete sanitized standalone/recovery runtime used by LastWarAI.com's single-response initial-install transport. It is generated deterministically from `engine/standalone/plan.json` plus owned compact capsules and MANIFEST identity; it is not hand-maintained as a second runtime source.

## Consumer configuration identity and release validation ownership

The compiled `BOOTSTRAP_FULL.txt` is normal first-party consumer delivery, not a failure state. The existing `COMPLETE PRODUCTION FALLBACK` title and `standalone_fallback` mode are legacy compatibility identifiers. The deployed Worker and live endpoint validators depend on the title; changing it requires coordinated compatibility verification, not a text-only rename. Recovery is a conditional procedure, independent of which distribution artifact was received.

`release.resolver` owns direct candidate compatibility and live-ref discovery. The modular updater delegates the compatibility gate before version comparison; the compiled configuration includes the exact resolver sections using existing source-section compilation. The direct live-ref route remains **after** the Stage-0 replacement boundary so the first-party response does not lose the coordinates needed for independent verification or exceptional retrieval. The Worker, supported default URL, privacy/adoption gates, API/schema and instruction budgets are unchanged.

## ChatGPT transport boundary and compiled one-response runtime
Fresh ChatGPT compatibility work established a practical one-fetch bootstrap boundary: the initial user-supplied bare LastWarAI origin is reliable, while path/query variants and a page-provided second network hop are not reliable enough to make normal installation depend on them.

Accordingly, the supported ChatGPT path is the one-response LastWarAI.com root. The existing `/modular` and exact-SHA `/snapshot/C/<runtime-path>` surfaces remain useful compatibility/recovery/diagnostic mechanisms for hosts that can use them, but they are not a pending default-cutover architecture.

Canonical authoring remains modular. Since Production .48, the engine compiles the complete one-response runtime deterministically from seven owned standalone capsules plus MANIFEST identity. `scripts/build_bootstrap_full.py --check` must reproduce checked-in `engine/BOOTSTRAP_FULL.txt` byte-for-byte. Module changes are fingerprinted in `engine/standalone/plan.json`, forcing explicit review of the compact projection instead of allowing fallback prose to drift independently.

This architecture separates authoring modularity from host transport constraints: features grow in modules; the supported fresh-install artifact remains one bounded generated response.

## Recovery package plane
Since Production .44, LWAI includes a deterministic sanitized multi-file recovery package around the existing Stage-1 kernel; it does not add another bootstrap implementation. The package carries exact LATEST/MANIFEST/MIGRATIONS, every manifest module, runtime schemas/contracts/assets, RECOVERY_MANIFEST and SHA256SUMS. Package recovery is a fixed exact-commit snapshot with degraded freshness until canonical live GitHub can be checked. One recovery transaction is package-only: package and network candidate bytes are never mixed.

LastWarAI.com still returns BOOTSTRAP_FULL in one response. The package supports modular offline recovery; Stage-1 is a compatibility/recovery path, not a pending default cutover.

## Manifest, compatibility and integrity
`engine/MANIFEST.json` is both dependency graph and compatibility/integrity contract. It declares Production engine/schema/API identity; load classes/dependencies; shared vs local state scope; required/optional status; API/schema ranges; activation metadata; and exact Git blob byte identity for each module.

CI reproduces module Git blob identity using the checkout. A host without that primitive must not claim cryptographic verification; it relies on exact-commit pinning, canonical source and last-known-good fallback.

## Migration graph
`releases/MIGRATIONS.json` defines supported version transitions. Engine-only edges preserve private state in place. Schema-changing edges require explicit transformations plus state-preservation tests before promotion. Missing required migration edges fail closed rather than inviting improvised transformations.

## Storage capability abstraction
Provider brand is not an architectural primitive. `storage-api/1` exposes verified capabilities for read/list/write/create/query/atomic-append/CAS/snapshot/restore and maps them to persistence profiles from NONE through TRANSACTIONAL_RW.

Recovery journaling requires atomic append/transaction, CAS/revision-controlled append, or immutable uniquely identified event creation. Guessed-next-row writes are not authoritative under concurrency.

## Runtime state layers
1. **ENGINE** — sanitized rules, modules, schemas, adapter contracts, commands, update/recovery logic.
2. **Workspace state** — Account Registry, `active_account_id`, provider metadata, optional recovery metadata.
3. **Account-local canonical state** — facts, evidence, Corrections, history, preferences, assets, sessions.
4. **Hot Cache** — compact derived working state; disposable/rebuildable.
5. **Gold Assets** — optional versioned sanitized shared references.

Engine refresh may replace layer 1 only unless an explicit validated migration transforms schema while preserving local meaning.

## Self-healing loop
Input -> resolve account -> parse supported facts -> compare canonical state -> reconcile by evidence/freshness/confidence -> record material change -> invalidate stale derived recommendations -> recompute affected targets -> refresh cache -> answer concisely.

Runtime/release recovery adds: inspect checkpoint intent -> inspect actual durable artifacts -> verify committed writes -> replay only genuinely missing work -> advance safe point -> commit only after intended durable end state is verified.

## Behavior-as-tested-code
Production CI includes the following complementary checks:

- **public-entrypoint validation** checks that the supported LastWarAI.com root/config path returns one transparent complete sanitized configuration, exposes the resolved SHA, matches live GitHub Production, and is not serving a stale mutable response;
- **opt-in modular compatibility validation** executes the Worker with mocked upstreams and proves exact-SHA Stage-1/snapshot routing, strict runtime-path allowlisting, fail-closed behavior and root compatibility; these routes are not the supported ChatGPT default;
- **compiled single-response validation** regenerates `BOOTSTRAP_FULL.txt` from the standalone plan/capsules and fails on any byte mismatch or stale source-module fingerprint;
- **policy ownership, parameter projection and impact analysis** audit registered owners, applicability, generated parameters and exact PR base/head change scope; they do not prove host compliance;
- **release-tree validation** checks identity/version/API/schema parity, module DAG, module byte integrity, migration graph, privacy markers, 4 KiB loader boundary and fallback completeness;
- **instruction-budget validation** reports Stage-1, mandatory-core, optional-module and complete-fallback growth against explicit budgets;
- **recovery-package validation** builds the same exact candidate twice for determinism, validates checksums/module integrity/privacy/no-mix structure, proves a modular package works without BOOTSTRAP_FULL, and rejects tampering;
- **deterministic runtime regressions** execute account isolation, archive/start-over, migration preservation, Audit Session isolation, `WAITING_USER`, verify-before-replay, checkpoint-loss tolerance, append-only journal exposure, provider degradation, UX staging and infrastructure-boundary behavior.

## Public cache boundary
The mutable LastWarAI.com entrypoint is a gateway/router and must execute for every request so it can resolve current GitHub Production. Deployment-level Workers Caching for the default entrypoint must therefore be disabled. Exact-SHA engine retrieval remains safe to cache immutably because commit-addressed GitHub content cannot change. Response-level `no-store` headers remain defense in depth, not a substitute for disabling front-of-Worker caching.

## Release loop
Private Prod-Dev -> frozen private RC -> GitHub `rc/<version>` -> exact-head PR CI + private gates -> exact validated-head merge -> main CI/public entrypoint verification -> private archive/release record synchronization.

Failed pre-merge candidates preserve last-known-good `main`.

## Privacy boundary
The public configuration contains sanitized engine material only. Public GitHub provenance remains discoverable and truthful. Private user state never flows back into shared Production.

## Design objective
Installation friction is one stable first-party line; first install is one transparent public configuration response; active context stays bounded; domain modules load only when needed; durable users can recover across conversation loss; non-durable users degrade honestly; engine upgrades are centrally maintained; private state remains user-owned and isolated.
## Runtime status truth (introduced in Production 2026-12-09.58)

`release.resolver` remains the only live-GitHub commit authority, and `release.updater` remains the owner of update/freshness policy. A verified available Production version/SHA is **not** evidence that a given runtime adopted it. Installed/adopted status requires current operational verification; historical Workspace metadata is labeled such. A failed current resolution reports unavailable verification rather than incorrectly stating the verified release does not exist on main. See `contracts/automatic-updates.md`, `policies/registry.json`, and `tests/engine_status.py` for the separate evidence classes. These checks do not create new model middleware.

### Responsibility audit — mandatory recommendation governance (.64)

The existing required `core.recommendation-governance` module owns the shared decision contract (governing objective, consequential decision pipeline, proactive certainty, irreversible transaction evidence, no false winner, no self-evidence, research duty, monotonicity, defect capture, challenge and output semantics). `core.operating` inherits those rules and retains global epistemic integrity, account-evidence precedence, conflict quarantine and transaction reconciliation. All required modules are loaded before startup; no dependency edge or new governor is needed. Domain-specific constraints continue to specialize the decision floor.

The existing standalone compiler projects the exact bounded decision section and the operating account-preflight section into the governance capsule. Source/digest/ownership checks and regression tests protect the exact projection; the standalone's richer evidence-jurisdiction/source-advice firewall remains distinct. The prior compact fallback paraphrase omitted some explicit details of the modular decision contract; this slice prioritizes consistent authored semantics over a byte-count-only reduction. Mandatory module bytes fall from 120,273 to 116,970; standalone bytes rise from 58,281 to 60,948 because it now carries the precise shared contract and account conflict handoff. Both remain within existing hard budgets; soft-budget warnings remain. This is source/compiled parity, not independent proof of conversational-host behavior. Continue auditing redundant mandatory and standalone content, preserving semantics rather than blindly shortening or adding abstractions.

### Responsibility audit — global evidence and research (.65)

The global evidence and advisory firewall rules were independently authored in core operating, recommendation governance, flow continuity, and the standalone governance capsule. Consolidate their material requirements into the existing `core.operating` owner: epistemic integrity, provenance hierarchy and jurisdiction, conditional wiki approval and research inputs, two-lane account firewall, source synthesis and confounders, current corroboration, uncertainty routing and calculation/recommendation provenance. Mandatory recommendation governance and continuity delegate research policy to this owner while retaining decision and UX specialization. The existing compiler projects the exact bounded global evidence section. The .64 decision and account-preflight projections remain intact. No new interpreter, module, dependency or activation change. Tests follow the relocated ownership, including exact compiled equality and required evidence clauses. Module source review and compiler parity are not evidence of observed host compliance. Mandatory bytes decrease from 116,970 to 111,237 (below the unchanged 112,640 soft budget); standalone decreases from 60,948 to 60,761 B, still above soft budget; optional and Stage-1 unchanged.


### Behavioral assurance — immutable update identity (.66)

A deterministic audit reproduced two inconsistent comparisons: the updater accepted a different version at the same immutable SHA, while the status fixture called the verified local identity merely outdated. Non-string SHA inputs could also throw an uncontrolled exception; truthy but nonliteral verification flags could pass. The existing `release.updater` owner and standalone projection now explicitly reject conflicting version/SHA pairs in either direction. Shared engineering/reference identity helpers validate exact SHA values and compare validated identity pairs; one candidate metadata check precedes both no-op and adoption. Failure sequences retain all previously committed identity and success metadata, with valid subsequent adoption and no-op tested. These are reference-model and source-contract corrections, not proof of actual host activation. No new runtime mechanism, graph, transport, freshness interval, API/schema or local-state behavior. Dedicated standalone redundancy review remains tracked in #99.

### Behavioral assurance — ordered checkpoint recovery (.67)

The deterministic recovery reference model previously replayed ABORTED checkpoints, allowed later dependent writes after failed verification, left probe exceptions unclassified, and accepted ACCOUNT/AUDIT checkpoints without account identity. The existing `core.persistence` owner, recovery contract and standalone projection clarify terminal disposition, verify-before-replay evidence and ordered recovery. The model distinguishes confirmed verified effects, confirmed safe replay and unresolved evidence; it revalidates completed claims and stops at the first unresolved verification. Synthetic tests cover interruption before/after writes, stale completion claims, missing account identity and terminal states. No new runtime mechanism, storage interface, schema, transport or gate. These are model/contract tests, not observed host execution.

### Standalone installer redundancy audit (.68)

Review the seven owned standalone capsules and compiled artifact against the supported single-response transport. The .67 artifact was 61,232 B (4,304 B hard headroom). Classify repeated instructions by whether they add contextual precision, duplicate an existing section, or introduce an ambiguity; preserve standalone completeness rather than moving work into a required second fetch. The first dedicated revision consolidates the post-storage handoff into NO-DEAD-AIR / DURABLE ONBOARDING CONTINUITY, delegates generic UX/season/freshness rules to existing sections, combines physical inventory and cardinality checks, and uses boss-variant-specific candidate selection with the shared candidate model. FRIENDLY BOOT UX no longer lists unqualified success examples; it explicitly applies the existing host proof and storage verification boundaries. Preserve user choice, exact cloud prompts, account identity, ordered recovery, privacy, direct-transaction evidence and boss-specific mechanics.

All 23 modular source bodies, four exact owner-section directives, Stage-0 delivery replacement boundary, host proof/update/authority block, exact decision/evidence projections, canonical-read and durability-first block, storage/privacy/authorization block, WAITING_USER through recovery/derived-state block, and event timing block remain unchanged. Source review and byte comparison cover those protected blocks; two additional compiled-artifact regressions check the unique onboarding handoff and explicit proof-bound status UX. Existing deterministic tests and release gates apply, not a claim of observed host compliance. Standalone is 59,330 B (-1,902; 6,206 B hard headroom), still above its existing soft budget; mandatory/optional/Stage-1 and budgets unchanged. No new module, projection mechanism, graph, transport, schema, freshness interval, private-state change or gate. Retain necessary contextual reinforcement; future compaction must justify its semantic risk rather than meet a cosmetic byte target.

### Behavioral intelligence assurance — shared observation admission (.69)

The deterministic preflight read model previously certified advisory-source canonical values, admitted wrong-account or ambiguous session observations, accepted unconfirmed monotonic decreases, raised on invalid timestamps, and treated future observations as fresh. It also skipped several legitimate direct-evidence source categories. Align read/write admission using the existing `core.state-freshness` owner and exact bounded standalone projection. Test scope, supported evidence, source, field classification, real chronology, decision-time freshness and literal reset confirmation; preserve independent valid fields and allow legitimate volatile decreases. Reference helpers share source admission, observation parsing and monotonic checks; no runtime interpreter or schema change. These tests establish reference-model behavior and source projection, not independent conversational-host decision quality or durable writes.

### Behavioral intelligence assurance — candidate sufficiency (.70)

The previous shared decision pipeline required a candidate set and sensitivity check, but did not define sufficiency, exclusion or uniqueness. Existing recommendation checks largely asserted source text rather than executable comparison semantics. Extend the existing `core.recommendation-governance` owner and its exact compiled section: preserve explicit scope and hard constraints, compare materially competitive alternatives including holding resources and prerequisite sequences when relevant, evaluate joint feasibility and opportunity cost on a common objective/horizon, and retain plausible decision-reversing alternatives or ties. No exhaustive search mandate or invented scoring function. A finite synthetic ordinal reference comparison tests missing candidates, infeasible bundles, uncertainty, ties, stable winners and input-order invariance over all two-scenario, three-candidate combinations; it assumes evidence supplies the candidate universe, feasible set and ordering for each supported scenario. It does not discover actual game candidates, derive mechanics, or certify live-host decisions. No new runtime module, graph, schema, transport or gate.

### Behavioral intelligence assurance — cross-domain discovery and adaptation (.71)

Candidate sufficiency is a shared intelligence responsibility, not a fixed initial domain selection. The mandatory recommendation owner requires provisional candidate discovery from relevant private and public evidence, cross-domain alternatives and combinations within explicit scope, and re-evaluation when mechanics or measured outcomes change material premises. The dispatcher repeats existing manifest selection for newly relevant semantic work categories, with existing compatibility, integrity and failure boundaries. The standalone compiler inherits the same decision section exactly; all domain knowledge is already present in the single response. Reuse existing account evidence, Corrections and outcome history; no separate learning store, runtime optimizer, exhaustive module loading, invented scoring or automatic publication. Measure improvement through representative cross-domain decision scenarios and observed host/account outcomes where available, not test counts or source parity alone.

### Behavioral intelligence assurance — domain decision parity (.72)

Construction candidate order is a heuristic subordinate to the shared objective and comparison owner; preserve a builder when a near-term HQ gate makes waiting better. Store BUY labels must describe a jointly affordable plan after reserves and limits, with holding and refresh alternatives compared. Delegate shared season and evidence policy rather than duplicate it, and retain Bounty Hunter voucher/bullet/milestone distinctions in the compiled progression capsule. Existing contract tests check each path and synthetic timing/budget witnesses; these do not prove observed host compliance or real game coefficients. No new runtime component or gate.

Public evidence-ingestion regressions now assert generic privacy boundaries rather than embedding actual maintainer identity literals as negative fixtures. Actual identity/provider denylist checks remain in private release validation. Historical Git objects are not rewritten.


### Behavioral intelligence assurance — combat and progression decision parity (.73)

The supported standalone transport now inherits the existing combat owner's counter/meta model, battlefield-versus-dueling distinction and empirical battle loop through three bounded exact-source directives. Consolidate duplicated boss-evidence rankings without removing boss-specific mechanics, comparison or recording requirements. Preserve joint research scheduling, deterministic chip-choice feasibility and the option to wait for an imminent Profession unlock in the existing progression capsule. Shared objective, feasibility and empirical-learning governance remains authoritative; no new module, policy owner, runtime include, provider state, transport, budget or gate. The existing compiler rejects owner/digest/boundary errors and the focused comparison regressions check exact projection plus synthetic goal-relative ranks, joint resource feasibility, uncertainty and timing. These are source and reference-model witnesses, not observed game performance or host adoption.

### Omega recommendation identity and behavioral diagnostics (.74)

`core.guidance` owns the branded actionable summary and source-version attribution; the existing compiler projects that section exactly. The summary is adaptive UX, not an independent decision path or runtime receipt. The host-acceptance contract uses synthetic paired scenarios and observer-backed exact source identity to evaluate both the actual decision and its presentation. Matching labels do not prove source receipt, freshness, installed adoption or unique release identity. Existing host diagnostic and release semantics remain unchanged; no new telemetry, module, schema, graph, provider state or gate.

### Standalone governance consolidation (.75)

The existing state/storage, progression and combat capsules delegate duplicated shared evidence, privacy, decision and empirical-learning rules to already compiled authoritative sections, while retaining local chronology/authority checks, provider isolation, exact gear transaction inputs and objective-dependent building/boss behavior. All 23 module bodies, exact source projections, protected boot/onboarding/recovery boundaries and the Omega recommendation section remain unchanged. The compiled fallback is 62,086 B (down 1,720 B from .74), leaving 3,450 B under the unchanged 65,536 B hard limit; inherited soft warnings remain. The focused compiler regression verifies unique governing sections and preserved domain handoffs/constraints. No new policy owner, runtime abstraction, dependency, budget, transport, schema/API or gate; these checks establish source-level assurance rather than independently observed host behavior.

### Evidence completion and freshness-request transparency (.76)

Existing persistence and freshness owners now define explicit response completion and evidence request boundaries, projected exactly into standalone. Completed evidence submissions expose the compact storage outcome based on actual readback; concise recommendations cannot hide an incomplete transaction. The reference model distinguishes session-only observation from durable commit. The host diagnostic observes actual storage calls, independently verified writes and decisions; static/reference tests alone do not certify host behavior. No new runtime subsystem or weakened evidence, recovery, privacy or batch boundary.


### Shared-governance consolidation (.77)

Persistence previously restated live-ref resolution, version comparison and a lightweight no-op, duplicating the existing complete `release.updater` transaction. That wording could be read as a LATEST-only shortcut, even though stricter owner governance already applied. Delegate these responsibilities and compact update metadata to the updater/resolver, while retaining persistence-specific recovery ordering and local-state preservation. The canonical 360-minute parameter no longer needs two persistence prose projections; seven existing build-time projections across six files remain. The decision and flow owners delegate overlapping research, uncertainty and objective requirements without changing scope, priorities or thresholds. Standalone status reporting delegates comparison/no-op and adoption claims to the existing controller/proof boundaries, retaining explicit immutable identity conflicts in the controller. The .76 durability and freshness-request owner sections remain byte-identical, as does the Omega recommendation summary. The change reduces mandatory instructions by 1,238 B and standalone by 216 B; no new runtime component, module graph, API/schema, budget, provider, transport or release gate. Source and reference-model validation do not establish actual host compliance.

### Source interpretation and formation orientation (.78)

Semantic source interpretation precedes evidence admission. The existing freshness owner requires field meaning, units and coordinates to be resolved using applicable domain rules, including incidental observations. Verified storage is not proof of accurate extraction. The combat owner specifies independent row/lateral mapping against account orientation and visual landmarks; unresolved positions are quarantined without discarding other eligible facts. Standalone projects FORMATIONS exactly and delegates from presets. Paired synthetic visual fixtures support scoped independent host evaluation, not vision-model certification. No new runtime component, schema, provider, dependency graph, budget or gate.

### Shared observation admission and canonical reconciliation (.79)

The existing freshness owner now contains the complete shared admission rules, including older observations, equal-time contradictions, conflicting batch keys and legitimate volatile decreases. Both execution paths use the same admission, canonical-read, domain precedence, output freshness and conflict-reconciliation sections; the separate standalone write-acceptance copy is removed. The operating owner delegates preflight and reconciliation to the existing decision/freshness/persistence owners. Preserve verified .76 durability and request transparency, .78 semantic interpretation and orientation, and Omega summary. Paired reference-model read/write conflict tests demonstrate no certified conflicting current value or loss of unaffected eligible facts. These are not live host evidence. Standalone 64,062 B (-423), mandatory 112,189 B (-3,107), hard standalone headroom 1,474 B; mandatory soft budget satisfied. No new component, dependency, graph, schema, provider, budget or gate.


### Shared preference resolution and learning (.80)

The mandatory `core.preferences` resolution shell owns scope, precedence, application, consent and privacy. The manifest-activated `core.preference-learning` companion owns notebook lifecycle, learning, management, mutation/recovery and pause/resume of durable preference capture independent of account persistence. Both execution configurations now consume the same shared sections; standalone compiles them exactly, without importing modular-only routing/handoff prose. The previous combined-source control test could conceal an omission in one mode, and did not assert the pause/resume controls. Check scoped user controls and lifecycle independently in each mode and exact unique owner sections. The fallback startup/status/routing condensation delegates to existing authoritative policies, preserves cross-topic questions, and leaves the ingestion/admission/orientation, update transaction and Omega summary sections unchanged. No new module, runtime component, dependency, provider, schema/API, budget or gate. The subsequent revision also projects the shared recovery ledger, recovery-first startup, write-ahead/idempotency and authoritative journal rule directly from the persistence/storage owners. Journal attempts and results even when verification fails; advance safe points only after verification. The ledger retains account isolation, terminal checkpoint pins and explicit privacy restrictions. Condense repeated decision/source and gear preflight wording without changing the protected evidence, admission, orientation, update and summary sections. The damage-boss optimizer now projects a single compact owner section, retaining variant-specific mechanics, decision inputs, transferable gear, targeted refresh and empirical evidence. Remove the separately authored fallback and repeated evidence-ranking prose. Exact unique projection regression covers both configurations. A full event-timing projection and a broader gear projection were evaluated but not adopted because they would increase fallback size. Mandatory 107,576 B; optional 75,287 B; standalone 64,027 B with 1,509 B hard headroom. This is source/reference parity, not independent host evidence.


### Shared onboarding, storage and progression evidence (.81)

The existing `flow.onboarding` owner supplies exact first-run persistence choice and benefit-triggered upgrade sections in both modes. Restore the standalone single-provider/session-only choice, reminder consent, cooldown, per-runtime cap and suppression without another runtime component. `adapters.storage` supplies the exact workspace access boundary, concise reassurance, actual host authorization and connection-verification sections; consolidate provider-specific authorization repetitions while retaining explicit selection, capability verification, privacy and nondestructive same-turn handoff. `domain.research-drone-progression` supplies exact topology and stage-cost evidence sections, preserving direct structural evidence and separate Drone stage/level costs. Compact overlapping standalone state, onboarding, derived-view, gear and event language; marginal ROI remains subject to the governing objective. Independently scoped source tests and unique exact owner projections prevent drift. The existing reminder and recovery reference models do not establish actual host execution. Standalone 64,688 B (848 B hard headroom); mandatory 107,576 B; optional 71,420 B. No new runtime component, module, provider, graph, schema/API, budget or gate. The inherited standalone soft-budget warning remains.


### Gear and store decision evidence parity (.82)

Use exact bounded sections of the existing gear owner for next-transaction evidence, rarity interpretation, physical identity, preset reconciliation and inventory cardinality. The standalone store capsule inherits Bounty Hunter counter semantics and explicit paid-offer consent/opt-out and no-purchase outcome from the existing store owner. Preserve the shared admission, decision and preference floors. The initial broader progression projection exceeded the existing hard installer budget; retain the established building and other store guidance rather than expanding the whole optional module graph into standalone. Compact duplicated domain wording while retaining separately verifiable source rules. Independently scoped tests now check both execution modes, and the existing projection witness checks exact owner text. These source/reference tests do not establish observed host behavior. No new module, dependency, provider, transport, schema/API, budget or release gate.

The final .82 candidate also condenses existing standalone discovery, state/derived-view and routing handoffs while preserving the shared owner projections. Restore the modular account owner’s fresh-install/migration single-match confirmation in standalone; ordinary resolved resumes remain direct. Standalone 64,831 B (705 B hard headroom); mandatory 107,576 B; optional 65,394 B.


### Release archive source ownership (.83)

The source builder and validator previously enumerated the mutable Git index; a staged deletion could disappear from both and still pass exact-source verification. The recovery builder independently walked the working Gold Assets directory and accepted modified non-module payload files. Both defects were reproduced in isolated synthetic checkouts. The existing source snapshot builder now supplies one immutable committed path/mode/blob inventory from `git ls-tree` at the declared HEAD to both builders and the source validator. Verify selected worktree bytes before packaging; ignore uncommitted additions, reject missing/dirty/redirected selected sources, and compare the complete source ZIP inventory, modes and blob identities against C. This removes per-file Git subprocesses and duplicate source enumeration while preserving deterministic ZIPs and all existing release gates. The offline recovery validator remains standalone and checks package consistency, not independent live commit provenance. No runtime module, capsule, schema/API, transport, package format, provider, or player-state change.


### Reviewed module metadata derivation (.84)

Release preparation previously compared MANIFEST and compiler-plan fingerprints but checked actual module bytes only when rendering an exact source section. A synthetic change to an existing non-projected module passed preparation with stale metadata; later release-tree validation would catch it. The existing preparation helper now checks every registered source file, derives its version from the unambiguous source header and computes its exact Git blob identity locally. For edited existing modules, an explicit reviewed `MODULE_ID=GIT_BLOB_SHA1` input binds review to those bytes; the helper derives the manifest version/digest and compiler-plan fingerprint together. Changed/unreviewed bytes, stale approvals, extra approvals, unchanged module versions and predecessor manifest/plan disagreements fail before output writes. Existing manually reviewed consistent inputs remain supported. Review of source semantics and compact projections remains required, as do independent compiler and release-tree checks; a hash is not proof of review or authorization. No new runtime component, provider, package format, schema/API, transport or release gate.


### Scoped evidence reuse (.85)

The existing `core.state-freshness` canonical-read owner and its exact standalone projection permit reuse of freshly verified scoped fields within one uninterrupted same-turn decision. Batch only where supported; retrieve missing scopes, re-read affected scopes after writes/recovery/revision drift/uncertain continuity, discard on turn/account/provider/engine/schema change or interruption, and reconcile new evidence with decision-time freshness and transaction constraints. Neither a prior-turn cache nor assumed provider atomicity/revision can certify state. This is an explicit reuse boundary in the current decision process, not a new cache or provider abstraction. The existing reference read path previously rescanned every incoming observation for each requested key. Index admitted observations once by canonical field and deduplicate requested keys; preserve per-field chronology, quarantine, direct-source admission, account isolation and read-only semantics. A synthetic 240-field/240-observation test measures 57,600 prior admission calls versus 240 after indexing; sorting and reconciliation still depend on observations per field. This is a reference-model measurement, not observed conversational-host latency, tool count or adoption. Existing evidence and release gates remain unchanged.

### Exact domain projections and installer budget review (.86)

The former 64 KiB standalone hard budget was a conservative engineering guard, not a measured host retrieval limit. The existing event, building and store owners now provide exact bounded sections to the same compiler, replacing independently maintained fallback summaries. Building runway, capacity and producer economics; detailed daily event categories, current scoring and reset/urgency safeguards; and offer unit price, refresh, carry-over and hoarding rules remain in their original owners. The building/event module changes delimit projection sections without changing their rules. Compiled payload grows from 65,250 to 74,585 UTF-8 bytes (+9,335, +14.3%, about 2,334 extra tokens by the existing byte heuristic). Set the standalone hard guard to 80 KiB, with 7,335 B headroom; leave all other soft/hard limits unchanged. This is an explicit maintainability/capability tradeoff, not an inferred ChatGPT limit or permission for unbounded growth. The existing local Worker transport test now exercises the actual compiled candidate, not only a tiny synthetic fallback: a complete 75,543 B wrapped response uses the same one live-ref and one engine upstream read. The live installer validator previously relied on identifying markers and root/alias equality without independently comparing the full engine to the pinned GitHub source; equal truncated payloads could pass. Strengthen the existing gate by verifying the embedded root against its immutable compatibility response and both against exact-SHA GitHub source outside the one authorized Stage-0 adaptation. Reject overflow of the validator read bound rather than silently truncating. Independent receiving-host source receipt and behavior remain distinct and unobserved; HTTP byte parity and local transport tests do not establish host context capacity. No runtime component, transport route, provider, schema/API, or additional release gate.

### Season and progression ownership parity (.87)

The .86 standalone season summary omitted explicit cohort/phase/applicability checks, private mechanic provenance, conflict handling and knowledge-refresh independence. Inherit the existing season owner's bounded section, replacing its repeated global evidence hierarchy, source-quality and uncertainty policies with references to `core.operating` and `core.recommendation-governance`; preserve its season-specific verification, no-web, privacy and sanitization requirements. Project the existing shared marginal ROI/resource-lane owner into the governance capsule, including current target, breakpoint, remaining cost and confidence for each lane. Replace independently authored gear spend, skill/EW/shard, research queue, squad-slot tech, drone, decoration and Profession summaries with their existing exact domain sections. Preserve the standalone's explicit joint queue feasibility and wait-before-respec comparison in the research owner. Project combat diagnosis exactly. No new runtime mechanism, module graph, schema/API, transport or budget. The source/reference checks do not demonstrate independent conversational-host receipt, decision quality or latency.


### Verified workspace discovery before account creation (.88)

An authorization-return reference model defaulted to new-account guidance from capability flags and an omitted existing-user boolean; the startup model similarly treated missing registry/legacy inputs as absence and set durable mode on a cloud choice without a separate verification result. Connection capability, verified workspace access and account discovery are distinct evidence. The existing `core.accounts` discovery owner now explicitly rechecks the selected workspace after authorization/provider change and routes failed, partial or ambiguous discovery to recovery rather than onboarding. The standalone compiler projects that section exactly. The storage owner prohibits creation after an inconclusive lookup; onboarding retains same-turn continuation, explicit session-only help and verified nondestructive binding only after account identity reconciliation. Both reference entry paths reuse one handoff decision with independent verification and discovery inputs. Synthetic regressions cover missing/unverified evidence, discovered existing accounts, and upgrade identity reconciliation; they do not claim a live host or provider defect was observed or fixed. Engine-only preserve; no new runtime component, schema/API, transport, budget or release gate.


### Host evidence diagnostic integrity (.89)

The existing host acceptance assessor and execution classifier accepted truthy JSON strings such as `"false"` as affirmative witness and activation flags. The acceptance assessor could also report verified installed identity while exact source delivery or independent observation was absent. Synthetic reproduction yielded PASS and VERIFIED_LOCAL from malformed inputs. Require literal booleans, valid receipt identities, unambiguous JSON keys and named case results; instrumented activation/adoption requires the exact independently witnessed source, validated receipts and matching readback. Reuse the existing diagnostic validation functions across both models. This closes the diagnostic false-positive path, not the receiving host's pre-fetch defect (#104). A current Engineering connector retrieval confirmed the complete .88 Git blob; ordinary web retrieval and sandbox DNS did not reach the public origin. No clean consumer-host trial or native adoption was observed. The runtime policy, standalone body except version, module graph, budget, schema/API, transport and release gates remain unchanged.
