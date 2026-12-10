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

## External pre-fetch trust boundary

A host that cannot fetch the one-line public installer may respond before LWAI instructions ever enter the conversation. No instruction *inside* the configuration can prevent a host-generated false claim at that boundary. The observed false `.54` success on a `.57` public installer is a product trust defect under Engineering Issue #104. It remains open until a corrective delivery/onboarding mechanism or externally witnessed fail-closed behavior is demonstrated. Do not call the issue fixed because source text says to be honest, and do not claim universal ChatGPT host compliance.

## Release decision

The Engineering release decision is **PASS** only for the mode and exact SHA whose applicable critical evidence is independently observed and whose privacy/integrity/fail-closed gates pass. `NOT_APPLICABLE` is allowed **only** for instrumented activation in PROMPT_GUIDED mode, because it is not a deployed feature; it is never a substitute for an unobserved applicable test. Mode changes, altered prerequisites, or reduced critical-case coverage require a deliberate, versioned Engineering change, private maintainer review and exact-head retesting; they may not be applied retroactively to claim earlier tests passed.

Maintain separate source/CI, fresh-host, and private release-mirror gate results. The current `.58` candidate stays draft until these gates are satisfied. A tracked defect is not automatically a waiver. Promotion and post-promotion records follow the private maintainer release pipeline. Never update historical installed-engine state simply because Production advanced.
