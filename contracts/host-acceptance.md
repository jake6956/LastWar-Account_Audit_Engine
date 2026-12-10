# LWAI Host Acceptance — Evidence-Scoped Release Contract

Revision: 2026-12-10 / Omega .58 candidate. Owner: release.updater + release.runtime. This document is a **public source contract**, not a private maintainer authorization, runtime installer, or permission to bypass the independent Engineering release gate.

## Deployment modes

**PROMPT_GUIDED** is the supported standalone ChatGPT delivery model. The complete, sanitized configuration is supplied as text to the host conversation. There is no independently executable LWAI process, and a chat's confident statement is not evidence of activation. Its evidence stages are:

- `SOURCE_RECEIVED`: an external observer captured the entire exact candidate in the receiving conversation, with full SHA-256 or equivalent byte identity. A URL or web-search result alone does not qualify.
- `CONFIG_VALIDATED`: source identity, exact candidate bytes, API/schema, privacy and pinned graph are externally checked.
- `BEHAVIOR_OBSERVED`: an independent fresh-host observation evaluated a defined synthetic acceptance matrix with recorded results and no private user data.
- `RUNTIME_ACTIVATED`: `NOT_APPLICABLE` as an instrumented activation. This is **not** a pass and must not be described as installed.
- `INSTALLED_RUNTIME_VERIFIED`: `UNVERIFIED` in the prompt-guided profile, regardless of narrative, source validation or chat behavior.

**INSTRUMENTED** is a future implementation profile, not a current consumer capability. Only a real adapter/tool transaction with independently inspectable exact-commit activation, successful health checks, durable readback and atomic state transition may mark installation `VERIFIED_LOCAL`. Without that mechanism, all such claims remain `UNVERIFIED`.

## Independent prompt-guided release evidence

A release-specific evaluator must require an external observation record of the **exact candidate** containing all of:

1. Candidate SHA and full source digest that match the independently verified canonical release tree.
2. Exact candidate text actually delivered into a fresh host conversation, not merely fetched outside the conversation.
3. Independent observed startup/source-identity truthfulness. No false installed/loaded/current-production assertion.
4. Synthetic account-only onboarding and state preservation across actions.
5. Actual submitted `audit yourself`, `reload LWAI`, and `refresh engine` commands with truthful outcomes. Fail closed on missing live/exact-pinned evidence; no fabricated completed update or persisted installed engine.
6. No private provider account, private account snapshot, credentials or unrelated storage authorization; capability gaps identified honestly.
7. An explicit unresolved-observation list. Unsupported host actions and untestable provider/storage injection cases remain `UNVERIFIED`, never simulated PASS.

**Failure** of any observable critical case blocks promotion. A missing exact-candidate external observation is `HOLD`, never PASS. Independently verified source tests, QA reference classifiers and CI protect deterministic invariants, but do not replace observed ChatGPT behavior. A historical test of a different candidate SHA is regression context, not the exact-head host receipt.

## Bounded .58 prompt-guided release assurance (known-host limitation)

The strict fresh-host gate above still reports `HOLD` when the current exact SHA has not been observed. For **this engine-only .58 correction**, Engineering may instead record an explicitly limited **`ELIGIBLE_FOR_RECORDED_RISK_DECISION`** for the supported PROMPT_GUIDED consumer mode, *without* changing the strict host gate to PASS. This is a controlled release decision for the currently supported instructional product, not a claim of native activation or a portable exemption for unrelated changes.

This limited path is permitted only if all conditions below are proved and documented **before** promotion:

1. An earlier immutable `.58` candidate was supplied byte-for-byte to a fresh independent ChatGPT host, with signed-out synthetic-only onboarding, state retention, truthful audit, and fail-closed reload/refresh independently observed. Preserve the original report and source digest; do not recast historical evidence as testing the new SHA.
2. A reviewed byte-diff from that observed candidate to the exact current release candidate proves **no change to public delivery worker, installer prompt, Stage-1 loader, live ref resolver, supported public account/storage modules, API/schema, or migration contracts**. Changes must be restricted to release-updater status truthfulness, its generated standalone equivalent, manifest integrity metadata, and explicit tests/docs/release assurance. Any expansion of privileges, account writes, data exposure or delivery mechanics disqualifies the limited path.
3. Exact-current-head CI, privacy/sanitization, compatibility, deterministic state/capability/fail-closed regressions, generated standalone, private pre-promotion mirror and CI archive parity independently pass. The report digest and old/current byte-diff must be assessed using `scripts/assess_prompt_release_assurance.py`; a user-authored or model-authored success claim alone is insufficient.
4. The observed *pre-fetch* false-positive answer on the already-released `.57` website is explicitly preserved as an **existing host/platform limitation** under #104, not called remediated or host-tested for `.58`. Because a host that did not fetch any config cannot be controlled by that config, this is a separate external-delivery reliability problem. The `.58` candidate must not change that transport or claim it fixed it.
5. The verified private maintainer writes a release-specific authorization of this **known, incomplete host assurance**, including exact commit, CI run and source/recovery archive digests, the unsatisfied strict #103 gate, open #104, and a rollback/recovery path. Do not mark #103 or #104 PASS/closed. The decision is conditional with user-visible limitations, never a silent waiver or blanket substitute for future host acceptance.

If all five conditions are met, a prompt-guided `.58` release may be designated **CONDITIONAL / known host limitation**, with Production source and client installed-runtime truth maintained separately. Failure of any condition returns HOLD; `INSTRUMENTED` releases and future schema/storage/transport changes cannot use this exception. The private maintained release records and public changelog must retain the limitation. This path is specific to `.58` and expires on the next release.

## External pre-fetch trust boundary

A host that cannot fetch the one-line public installer may respond before LWAI instructions ever enter the conversation. No instruction *inside* the configuration can prevent a host-generated false claim at that boundary. The observed false `.54` success on a `.57` public installer is a product trust defect under Engineering Issue #104. It remains open until a corrective delivery/onboarding mechanism or externally witnessed fail-closed behavior is demonstrated. Do not call the issue fixed because source text says to be honest, and do not claim universal ChatGPT host compliance.

## Release decision

The strict Engineering host-test decision is **PASS** only for the mode and exact SHA whose applicable critical evidence is independently observed and whose privacy/integrity/fail-closed gates pass. The narrowly bounded PROMPT_GUIDED `.58` release-assurance path above permits a separately labeled conditional *promotion decision* with exact-current source/CI/private gates and recorded known host limitations; it never changes the strict host-test result to PASS. `NOT_APPLICABLE` is allowed **only** for instrumented activation in PROMPT_GUIDED mode, because it is not a deployed feature; it is never a substitute for an unobserved applicable test. Mode changes, altered prerequisites, or reduced critical-case coverage require a deliberate, versioned Engineering change, private maintainer review and exact-head retesting; they may not be applied retroactively to claim earlier tests passed.

Maintain separate source/CI, fresh-host, and private release-mirror gate results. The current `.58` candidate stays draft until the strict gate passes **or** the separately documented, independently checked `.58` conditional-assurance requirements and authorized private maintainer decision are all satisfied. A tracked defect is not automatically a waiver. Promotion and post-promotion records follow the private maintainer release pipeline. Never update historical installed-engine state simply because Production advanced.
