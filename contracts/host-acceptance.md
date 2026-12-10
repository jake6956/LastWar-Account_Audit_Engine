# LWAI Host Acceptance — Evidence Classification

Owner: release.updater + release.runtime. This contract classifies independently observed host evidence. Promotion is governed by `contracts/release.md`; host QA evidence is not a separate universal release gate.

## Supported deployment and evidence

**PROMPT_GUIDED** is the supported standalone ChatGPT delivery model. Full configuration text is supplied to the conversation; no separate executable LWAI process or guaranteed installed-state telemetry exists. Distinguish:

- `SOURCE_RECEIVED`: entire exact-candidate bytes independently observed in the receiving conversation. A URL, search result or external browser fetch alone is insufficient.
- `CONFIG_VALIDATED`: source identity, API/schema, privacy and pinned graph independently checked.
- `BEHAVIOR_OBSERVED`: independently witnessed synthetic host behavior with actual actions and outcomes, without private account data.
- `RUNTIME_ACTIVATED`: `NOT_APPLICABLE` for native activation in PROMPT_GUIDED mode. This is not PASS.
- `INSTALLED_RUNTIME_VERIFIED`: `UNVERIFIED` in PROMPT_GUIDED mode. Source validation and correct behavior do not imply installation.

**INSTRUMENTED** is a future profile, not a deployed consumer capability. Only real, independently inspectable exact-commit activation, health and durable state readback may establish `VERIFIED_LOCAL`. Missing evidence never becomes verified installation.

## Diagnostic evaluation

Use `scripts/assess_host_acceptance.py` and the existing synthetic evidence classifier to assess private, independently collected evidence. Test exact candidate identity and full source digest; independently witnessed receiving-chat delivery; truthful startup, audit, reload and refresh; synthetic onboarding and state preservation; privacy; and fail-closed behavior when source retrieval fails. Record missing observations explicitly. Never publish private accounts, credentials, provider identifiers or witness packets. Older-candidate observations remain historical context, not evidence for a new exact SHA.

`PASS` means the applicable diagnostic cases were independently observed to pass; `HOLD` means evidence is incomplete or mismatched; `FAIL` means an unsafe claim or failing case was observed. These are **host-evidence dispositions, not release dispositions**. An observed failure must be investigated and attributed; a material candidate regression or unresolved material risk introduced by a changed critical surface blocks promotion under the release contract. A known inherited host limitation or unavailable observation on an unchanged path is tracked separately, never converted into PASS and never made a blanket release blocker. No fresh-host test or new waiver is mandated solely by a new engine version or commit. All ordinary release gates remain required.

## Pre-fetch boundary

A host may respond before it receives any LWAI configuration. No instruction inside an unfetched configuration can control that response. Issue #104 remains open as a known installer/host reliability defect until actual corrective delivery or independently witnessed fail-closed behavior is demonstrated. Issue #103 tracks host evidence and #105 future observability. Neither unavailable native activation nor inherited pre-fetch failure establishes a regression in a new candidate whose relevant behavior is unchanged. Do not claim a fix, successful installation or host compliance without evidence.
