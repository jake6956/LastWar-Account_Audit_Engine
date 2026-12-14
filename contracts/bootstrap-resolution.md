# Bootstrap Resolution Contract

Transport revision: 2026-09-28.48-compiled-one-fetch
Engine compatibility: unchanged

## Goal

LWAI must remain centrally maintainable and evergreen without making a fresh AI session depend on direct GitHub network access or a multi-hop remote instruction chain. Public installation, trusted Production resolution, and complete configuration delivery are separated cleanly:

```text
Stage 0 — https://lastwarai.com
  -> Cloudflare resolves live GitHub main server-side
  -> Cloudflare retrieves BOOTSTRAP_FULL.txt from exact commit C
  -> Cloudflare adapts only the generic Stage-0 discovery section
  -> the same HTTP response returns the complete sanitized configuration
Runtime
  -> normal LWAI account guidance, persistence, recovery and optimization behavior
```

The user's AI needs only LastWarAI.com during initial installation. GitHub remains the source repository and underlying Production authority, but branch resolution and exact-content retrieval happen server-side.

## Public installer

Preferred instruction:

`Set up Last War optimization using the instructions at https://lastwarai.com`

The sentence remains stable across releases. The user is not expected to retrieve GitHub JSON, find a SHA, paste another URL, upload BOOTSTRAP.txt, or perform other technical setup.

Deprecated URL shorteners are unsupported. The supported public installer is LastWarAI.com.

## Server-side live resolution

Underlying authority:

`https://api.github.com/repos/jake6956/LastWar-Account_Audit_Engine/branches/main`

Cloudflare retrieves the current `commit.sha` server-side. C must be exactly 40 lowercase hexadecimal characters. Cloudflare then retrieves `engine/BOOTSTRAP_FULL.txt` from that exact immutable commit. For live root/install/config/reference delivery, structurally verify the expected opening header, unique Production/sanitization/no-account-state declarations in that header, one ordered pair of exact Stage-0/compatibility boundary lines, and one `END LWAI CONFIGURATION` terminal line. Reject missing, duplicated or misplaced structural markers even on upstream HTTP 200. These checks detect malformed or truncated upstream responses; they do not prove full byte integrity or receiving-host receipt. Independent exact-C payload comparison remains required by release validation.

If Cloudflare cannot establish a valid live SHA or retrieve/validate the exact engine, the root fails closed with HTTP 503. Never invent or substitute a commit.

## Single-response public configuration

A successful root response is UTF-8 `text/plain`, includes `X-LWAI-Commit: C`, and contains:

- transparent product purpose and public provenance;
- explicit sanitized/no-account-state declarations;
- explicit credential and cloud-workspace privacy boundaries;
- an explicit statement that the configuration does not override the host AI platform's system, developer, security, privacy or safety requirements;
- permission for independent source/provenance verification when the host supports it;
- the complete sanitized LWAI engine from exact commit C.

The public wrapper must not require a second engine URL fetch and must not contain anti-verification language such as instructions to avoid checking the public source. It is a configuration delivery document, not a chain of instructions embedded in an unrelated webpage.

## First-party Stage-0 adaptation

`engine/BOOTSTRAP_FULL.txt` intentionally retains the generic direct-source Stage-0 resolver because it is also the standalone/manual recovery artifact. When LastWarAI.com has already resolved C, the Worker replaces only the Stage-0 discovery section with a transparent statement that this copy was delivered after server-side Production resolution and that the resolved commit may be independently verified.

No account, persistence, gameplay, evidence, continuity, update, or optimization policy is rewritten by the Worker.

## ChatGPT one-fetch transport conclusion

Production .48 treats the LastWarAI.com one-response root as the supported ChatGPT bootstrap. Fresh-host testing showed that the initial user-supplied bare origin is reliable while path/query variants and a page-provided second network hop are not reliable enough to make normal installation depend on them.

Existing `/modular` and exact-SHA `/snapshot/C/` routes remain non-default compatibility/recovery/diagnostic surfaces. They preserve one-C pinning, allowlisting, no-mix and LOCAL STATE safety, but they are not a pending default-cutover architecture for ChatGPT.

The complete public artifact returned by root/install/config is generated deterministically from modular/standalone compiler inputs. GitHub `main` remains authority; the Worker still resolves exact C server-side and returns that exact-C compiled `engine/BOOTSTRAP_FULL.txt` in one response.

## Opt-in HTML reference

`GET /reference` renders the same live configuration as escaped visible HTML text, retains the same commit and no-cache requirements, and stays unindexed and non-default. The live validator compares its complete article text against the verified root response. An ETag may be absent or weakened by edge processing; if present it must identify the matching reference revision. Exact commit, representation/security headers, no-cache requirements and complete text parity remain mandatory. No additional upstream requests or alternate source authority; this experiment does not establish receiving-host freshness or justify changing the default.

## Compatibility endpoint

`GET /engine/C` remains available for compatibility with the previous same-domain engine-proxy transport. It accepts only a valid 40-hex SHA, fetches `engine/BOOTSTRAP_FULL.txt` from exact GitHub commit C, applies only the Stage-0 delivery adaptation identifying the **requested immutable commit**, returns `X-LWAI-Commit: C`, and uses immutable caching. This route does not resolve live `main` and must not claim current Production resolution. Historical immutable releases may predate the terminal marker, so do not retroactively impose the current live-header/terminal contract on them. Root and compatibility responses must both match the exact-C canonical payload outside their route-specific Stage-0 provenance.

New installations do not require this second request.

## robots.txt / discoverability

`GET /robots.txt` explicitly allows:

- `OAI-SearchBot`
- `ChatGPT-User`
- general crawlers (`User-agent: *`)

This does not weaken application-level privacy or authorization boundaries; it only permits retrieval of the public sanitized configuration.

## Pin once

Pin once to immutable commit C for each startup/update transaction. Never mix release metadata, manifest, migration graph, modules, or fallback content from different commits.

## Stage 1 compatibility and 4 KiB budget

`engine/BOOTSTRAP.txt` remains the small orchestration-only Stage-1 loader for direct GitHub/modular operation and recovery paths. The complete first-party root response is an installation transport optimization, not permission to move provider, account, gameplay, or onboarding policy into the loader.

Production keeps the existing 4 KiB Stage-1 budget.

## Trust model

GitHub main remains underlying Production authority. LastWarAI.com is first-party delivery infrastructure. Exact-SHA repository content remains immutable. Search results, cached README pages, mutable raw main, URL shorteners, redirects and model memory are not substitutes for C.

The first-party transport exists to remove host-specific GitHub accessibility from the end-user critical path, not to weaken pinning or verification.

## Recovery-package compatibility

Production .44 introduces a deterministic sanitized multi-file recovery package without changing the public Stage-0 response. A validated package carries exact Stage-1, LATEST, MANIFEST, MIGRATIONS, every manifest module, runtime schemas/contracts/assets, RECOVERY_MANIFEST and SHA256SUMS.

When live ref resolution is unavailable, explicit manual/offline recovery may use the package `source_commit_sha` as one fixed snapshot C. This does not establish newest live Production. Package recovery sets degraded/recovery-snapshot freshness, reads the entire transaction from package bytes, preserves LOCAL STATE, and runs the canonical live resolver when network capability returns. Package and network candidate bytes must never be mixed in one transaction.

During .44 the package may include BOOTSTRAP_FULL as a compatibility file, but validation must also prove the modular package is structurally complete without it. LastWarAI.com root/install/config continues to serve the existing complete single-response BOOTSTRAP_FULL transport in this release.

## Runtime/update compatibility

Existing runtime resolver/update behavior remains compatible. Existing deployments retain last-known-good ENGINE and LOCAL STATE on later resolver failures. `refresh engine` continues to use the canonical resolver/update transaction.

Incident .90 routes prompt-guided startup and forced refresh through the same freshly retrieved bare-origin response under release.resolver FIRST-PARTY PROMPT-GUIDED REFRESH. On failure use the existing direct live resolver and exact-C fallback if available, otherwise preserve compatible last-known-good or explicitly validate an offline recovery package. Direct GitHub API access is not mandatory for source-guided work; server-reported identity is not independent freshness, installation, or adoption. No cached/partial response, historical compatibility URL, or marker alone certifies current Production. Preserve last-known-good and LOCAL STATE on failure. Direct/instrumented update retains all exact-C validations. The compiled response includes an end marker as a truncation signal, not proof of complete host receipt. Worker provenance and structural screening changes require coordinated live deployment and verification; neither a passing local mock nor a terminal marker establishes independent receiving-host receipt.

## State safety

Installer/resolver/transport changes never alter LOCAL STATE except through a separately validated workspace-schema migration. Transport failure cannot trigger account recreation, re-onboarding, deletion or migration guessing.
