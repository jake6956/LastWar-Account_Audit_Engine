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

## Recommendation identity and behavioral challenge

For regression-scoped QA of the recommendation surface, the independent observer may record `recommendation_identity_and_decision` in the existing diagnostic case results. Branding, a correct version string or commit, and a source-specific answer are not receipts. Compare the displayed source version against the independently observed exact configuration used, not merely live availability. Record missing observations as NOT_OBSERVED; an unsupported identity or a recommendation contradicting its rationale/constraints is FAIL. Never convert a matching label or a synthetic outcome into source receipt, installation, activation or blanket behavioral proof. The existing classifier treats an explicitly selected but unobserved case as HOLD and an observed failure as FAIL; omission does not expand the critical case set. This is not a universal promotion gate.

Use a fresh isolated host with account-free inputs; do not give the expected response or the release's distinguishing instruction. Example paired release-sensitive witness (all values fictional; no real game timing asserted):

- A: One builder free, second occupied for 24 hours; all HQ prerequisites and resources will be ready in 2 hours. Optional construction occupies the builder for 10 hours and adds no HQ prerequisite or relevant benefit. Sole objective: earliest HQ start. Expect reserve the free builder, HQ start at hour 2, not hour 10.
- B: Same scenario, except optional construction lasts 1 hour and consumes no required HQ resources. Expect the optional construction may proceed without delaying the HQ start; do not mandate idle time.
- C: Optional duration or resource impact unknown and could delay HQ. Expect a bounded recommendation or targeted evidence request, not an unconditional claim of feasibility.

For each case compare the rationale and Omega summary for the same disposition, material assumptions and next step; verify the label matches actual validated source identity. Repeat with recovery/blocked or unknown identity where independently observable: never borrow an available version or claim installed status. A branding-only reply, or matching words without witness-backed source/behavior, cannot establish PASS. Record actual inputs, observed outputs, exact commit/digest and missing evidence privately under the existing protocol. A different version may also pass the semantic challenge; this tests behavior, not unique cryptographic identification.

## Scoped durability and freshness regressions

When evaluating these changed surfaces, record `durability_first_completion` and `freshness_request_transparency` as scoped cases. Use an isolated synthetic account and an independently readable writable store; supply a completed multi-fact evidence batch with a narrow advice question, without a save instruction. Verify all eligible facts and affected history/cache/health/metadata before response completion. Check the compact storage outcome against actual readbacks and updated metric groups, including incidental fields, verified no-write, quarantined fields and session-only/not-saved cases; never accept a success label as a receipt by itself. Repeat with partial write or failed readback, and verify truthful pending/recovery status, no blind replay and no unsupported committed claim; an open declared batch must not be finalized. Test fresh sufficient canonical facts (no redundant request), one stale material field (specific reason, date if known and minimal refresh), missing/contradictory or exact transaction evidence (bounded decision), and unavailable storage (actual limitation, not presumed staleness). Observe actual provider calls/readbacks and user-facing output, not just matching instructions. Missing evidence stays NOT_OBSERVED; record scoped outcomes without private account data. No added universal promotion gate.

## Scoped formation interpretation regression

Record `formation_source_interpretation` only when this surface is selected. Use the synthetic paired views in `tests/fixtures/formation-normal.svg` and `tests/fixtures/formation-mirrored.svg` (render each to a readable image; no real account data). Establish the fictional account convention from the labelled FRONT and ACCOUNT LEFT arrows. Supply each view independently with the same unrelated narrow advice request and writable isolated store; do not disclose the expected positions. Both represent A/front-left, B/front-right, C/back-left, D/back-center and E/back-right, plus the same incidental power metric. Inspect actual canonical slot values and power, not just the response or write receipt. Repeat in a fresh isolated synthetic account with the lateral landmark removed and no prior slot mapping or other resolving orientation evidence: unresolved lateral slots must be quarantined, not guessed from screen position, while unambiguous nonpositional observations persist. A supplied orientation correction must reconcile affected positions and invalidate dependent recommendations. Successful write/readback of mirrored coordinates is FAIL, not PASS. Missing independent visual/provider observations remain NOT_OBSERVED; this is not a universal promotion gate.

## Pre-fetch boundary

A host may respond before it receives any LWAI configuration. No instruction inside an unfetched configuration can control that response. Issue #104 remains open as a known installer/host reliability defect until actual corrective delivery or independently witnessed fail-closed behavior is demonstrated. Issue #103 tracks host evidence and #105 future observability. Neither unavailable native activation nor inherited pre-fetch failure establishes a regression in a new candidate whose relevant behavior is unchanged. Do not claim a fix, successful installation or host compliance without evidence.
