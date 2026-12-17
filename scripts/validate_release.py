#!/usr/bin/env python3
"""Fail-closed, release-version-neutral validation for LWAI Production trees."""
from __future__ import annotations

from pathlib import Path
from prepare_engine_release import validate_release_projections
from validate_policy_registry import audit as audit_policy_registry
from generate_policy_parameters import project as audit_policy_parameter_projections
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]

REQUIRED_FILES = [
    "README.md", "SECURITY.md", "CONTRIBUTING.md",
    "engine/BOOTSTRAP.txt", "engine/BOOTSTRAP_FULL.txt", "engine/MANIFEST.json",
    "policies/registry.json", "policies/parameters.json", "scripts/validate_policy_registry.py",
    "scripts/generate_policy_parameters.py", "tests/test_policy_registry_contract.py",
    "scripts/policy_impact.py", "tests/test_policy_impact.py",
    "scripts/prepare_engine_release.py", "scripts/release_identity.py", "tests/test_prepare_engine_release.py",
    "tests/test_policy_parameter_generation.py", "docs/policy-architecture.md",
    "engine/modules/core/operating.txt", "engine/modules/core/persistence.txt",
    "engine/modules/core/accounts.txt", "engine/modules/core/guidance.txt",
    "engine/modules/flows/onboarding.txt",
    "engine/modules/release/runtime.txt", "engine/modules/release/resolver.txt",
    "engine/modules/release/updater.txt", "engine/modules/release/bootstrap.txt",
    "engine/modules/adapters/storage.txt",
    "contracts/operating-canon.md", "contracts/export-bootstrap.md", "contracts/storage-adapter.md",
    "contracts/account-registry.md", "contracts/release.md", "contracts/migration.md",
    "contracts/guided-lifecycle-ingestion.md", "contracts/runtime-checkpoint-recovery.md",
    "contracts/user-experience.md", "contracts/bootstrap-resolution.md", "contracts/instruction-budget.json",
    "contracts/recovery-package.md", "contracts/evidence-ingestion.md", "contracts/modular-transport.md", "contracts/host-acceptance.md",
    "schemas/workspace-schema.md", "schemas/account-registry.schema.json", "schemas/engine-manifest.schema.json",
    "schemas/recovery-package.schema.json",
    "docs/architecture.md", "docs/deployment.md", "docs/quick-install.md", "docs/runtime-recovery.md", "docs/BETA_TESTING.md",
    "adapters/provider-matrix.md", "gold-assets/README.md", "gold-assets/manifest.json",
    "infrastructure/cloudflare-cache-policy.md", "infrastructure/cloudflare-worker.js",
    "releases/LATEST.json", "releases/MIGRATIONS.json", "releases/CHANGELOG.md", "tests/RELEASE_GATES.md",
    "scripts/assess_host_acceptance.py", "tests/reference_runtime.py", "tests/host_acceptance_gate.py", "tests/test_host_acceptance_gate.py", "tests/test_runtime_behavior.py", "tests/test_engine_status_contract.py", "tests/engine_status.py", "tests/test_user_experience_contract.py",
    "tests/test_infrastructure_boundary.py", "tests/test_bootstrap_resolution_contract.py",
    "tests/test_recovery_package_contract.py", "tests/test_durable_ingestion_contract.py", "tests/test_modular_transport_contract.py", "tests/test_compiled_bootstrap.py",
    "scripts/validate_instruction_budget.py", "scripts/build_bootstrap_full.py", "scripts/build_recovery_package.py", "scripts/validate_recovery_package.py", "scripts/validate_modular_transport.mjs", "scripts/validate_live_modular_entrypoint.py",
    "engine/standalone/plan.json",
    "engine/standalone/01-release-bootstrap.txt", "engine/standalone/02-governance-preferences.txt",
    "engine/standalone/03-state-storage-onboarding.txt", "engine/standalone/04-season-events.txt",
    "engine/standalone/05-progression-economy.txt", "engine/standalone/06-combat.txt",
    "engine/standalone/07-routing-startup.txt",
    ".github/workflows/validate.yml", ".github/workflows/production-health.yml", ".github/CODEOWNERS",
]

REPO = "https://github.com/jake6956/LastWar-Account_Audit_Engine"
PUBLIC_INSTALL_URL = "https://lastwarai.com"
PUBLIC_INSTALL_INSTRUCTION = f"Set up Last War optimization using the instructions at {PUBLIC_INSTALL_URL}"
LIVE_REF = "https://api.github.com/repos/jake6956/LastWar-Account_Audit_Engine/branches/main"
RAW_BOOT = "https://raw.githubusercontent.com/jake6956/LastWar-Account_Audit_Engine/main/engine/BOOTSTRAP.txt"
RAW_MANIFEST = "https://raw.githubusercontent.com/jake6956/LastWar-Account_Audit_Engine/main/engine/MANIFEST.json"
RAW_FULL = "https://raw.githubusercontent.com/jake6956/LastWar-Account_Audit_Engine/main/engine/BOOTSTRAP_FULL.txt"
RAW_LATEST = "https://raw.githubusercontent.com/jake6956/LastWar-Account_Audit_Engine/main/releases/LATEST.json"
RAW_MIGRATIONS = "https://raw.githubusercontent.com/jake6956/LastWar-Account_Audit_Engine/main/releases/MIGRATIONS.json"
CURRENT_SCHEMA = "2.3"
HISTORICAL_SCHEMA_PATH = [("2.1", "2.2"), ("2.2", "2.3")]
FIRST_RUN_PROMPT = "Would you like to save your progress in your own cloud storage, if available, so we can pick up in future chats? It is optional. Reply yes or no."
COMPACT_REASSURANCE = "LWAI will use only its dedicated Last War/LWAI workspace; everything else in your connected storage is off-limits. Connect through the provider/ChatGPT UI, and never paste passwords or login codes here."
MIGRATION_CAPABLE = {
    "core.operating", "core.persistence", "core.accounts", "core.guidance",
    "release.runtime", "release.resolver", "release.updater", "release.bootstrap", "adapters.storage",
}
REQUIRED_MODULES = {
    "core.operating", "core.persistence", "core.accounts", "core.guidance",
    "release.runtime", "release.resolver", "release.updater", "release.bootstrap",
}


def fail(message: str) -> None:
    print(f"FAIL: {message}")
    raise SystemExit(1)


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def read_json(rel: str):
    try:
        return json.loads(read(rel))
    except Exception as exc:
        fail(f"invalid JSON in {rel}: {exc}")


def require(label: str, body: str, tokens: list[str]) -> None:
    missing = [token for token in tokens if token not in body]
    if missing:
        fail(f"{label} missing: {', '.join(missing)}")


def header_value(body: str, key: str) -> str:
    match = re.search(rf"^{re.escape(key)}:\s*(\S+)", body, re.M)
    if not match:
        fail(f"{key} header missing")
    return match.group(1)


def version_tuple(value: str) -> tuple[int, ...]:
    try:
        return tuple(int(part) for part in value.split("."))
    except (ValueError, AttributeError):
        fail(f"invalid numeric compatibility version: {value}")


def in_range(value: str, lower: str, upper: str) -> bool:
    return version_tuple(lower) <= version_tuple(value) <= version_tuple(upper)


def git_blob_sha(rel: str) -> str:
    result = subprocess.run(["git", "hash-object", rel], cwd=ROOT, check=True, capture_output=True, text=True)
    return result.stdout.strip()


def validate_manifest_schema_shape(schema: dict) -> None:
    required = set(schema.get("required") or [])
    expected = {"engine_version", "engine_api_version", "schema_version", "channel", "runtime_mode", "sanitized", "account_state_included", "integrity_mode", "modules"}
    if not expected.issubset(required):
        fail("engine-manifest schema does not describe current modular manifest")
    module_items = (((schema.get("properties") or {}).get("modules") or {}).get("items") or {})
    module_required = set(module_items.get("required") or [])
    for key in ["module_id", "module_version", "path", "dependencies", "engine_api", "workspace_schema", "integrity"]:
        if key not in module_required:
            fail(f"engine-manifest schema module requirement missing: {key}")


def validate_dag(entries: list[dict]) -> None:
    graph = {e["module_id"]: list(e.get("dependencies") or []) for e in entries}
    state: dict[str, int] = {}
    def visit(node: str) -> None:
        if state.get(node) == 1:
            fail(f"module dependency cycle includes {node}")
        if state.get(node) == 2:
            return
        state[node] = 1
        for dep in graph[node]:
            if dep not in graph:
                fail(f"unresolved dependency {dep} for {node}")
            visit(dep)
        state[node] = 2
    for node in graph:
        visit(node)


def validate_workspace_schema_graph(migrations: dict) -> None:
    if migrations.get("workspace_schema_current") != CURRENT_SCHEMA:
        fail("migration graph current workspace schema mismatch")
    pairs = {(e.get("from"), e.get("to")): e for e in migrations.get("workspace_schema_edges") or []}
    for pair in HISTORICAL_SCHEMA_PATH:
        edge = pairs.get(pair)
        if not edge:
            fail(f"missing historical workspace schema edge {pair[0]} -> {pair[1]}")
        if edge.get("local_state_action") != "preserve" or edge.get("requires_user_reonboarding") is not False or edge.get("requires_account_rewrite") is not False:
            fail(f"workspace schema edge {pair[0]} -> {pair[1]} is not nondestructive")


def validate_modules(entries: list[dict], engine_api: str, schema_version: str) -> dict[str, dict]:
    by_id = {e["module_id"]: e for e in entries}
    for module_id in REQUIRED_MODULES:
        if module_id not in by_id or by_id[module_id].get("required") is not True:
            fail(f"required module not marked required: {module_id}")
    for entry in entries:
        module_id = entry["module_id"]
        rel = entry.get("path")
        if not rel or not (ROOT / rel).is_file():
            fail(f"missing module path for {module_id}")
        body = read(rel)
        require(module_id, body, [f"module_id: {module_id}", f"module_version: {entry['module_version']}", "SANITIZED: YES", "ACCOUNT STATE INCLUDED: NO"])
        api = entry.get("engine_api") or {}; schema = entry.get("workspace_schema") or {}
        if not in_range(engine_api, api.get("min", ""), api.get("max", "")):
            fail(f"engine API incompatible for {module_id}")
        if not in_range(schema_version, schema.get("min", ""), schema.get("max", "")):
            fail(f"current workspace schema incompatible for {module_id}")
        if module_id in MIGRATION_CAPABLE:
            if schema.get("min") != "2.1" or schema.get("max") != CURRENT_SCHEMA:
                fail(f"migration-capable module does not span 2.1-{CURRENT_SCHEMA}: {module_id}")
        elif entry.get("load_class") == "domain_on_demand":
            if schema.get("min") != CURRENT_SCHEMA or schema.get("max") != CURRENT_SCHEMA:
                fail(f"domain module must remain current-schema-only: {module_id}")
        integrity = entry.get("integrity") or {}
        if integrity.get("algorithm") != "git_blob_sha1" or not re.fullmatch(r"[0-9a-f]{40}", integrity.get("digest", "")):
            fail(f"invalid integrity metadata for {module_id}")
        actual = git_blob_sha(rel)
        if actual != integrity["digest"]:
            fail(f"integrity mismatch for {module_id}: manifest={integrity['digest']} actual={actual}")
    if by_id["core.guidance"].get("dependencies") != ["core.operating", "core.persistence", "core.accounts"]:
        fail("core.guidance dependency graph invalid")
    if "release.resolver" not in by_id["release.updater"].get("dependencies", []):
        fail("release.updater must depend on release.resolver")
    for dep in ["release.resolver", "release.updater"]:
        if dep not in by_id["release.bootstrap"].get("dependencies", []):
            fail(f"release.bootstrap must depend on {dep}")
    return by_id


def validate_manifest_topology(manifest: dict, entries: list[dict]) -> None:
    """Reject valid-looking but unlaunchable, orphaned or ambiguous module graphs."""
    expected_required = set((read_json("schemas/engine-manifest.schema.json").get("required") or []))
    for key in expected_required:
        if key not in manifest:
            fail(f"manifest schema-required field absent: {key}")
    if manifest.get("entrypoint_module") not in {e.get("module_id") for e in entries if e.get("required") is True}:
        fail("manifest entrypoint must name a required module")
    paths = [e.get("path") for e in entries]
    if any(not isinstance(path, str) or not re.fullmatch(r"engine/modules/(?:core|release|domains|adapters|flows)/[a-z0-9-]+\.txt", path) for path in paths):
        fail("module path missing or outside sanitized module allowlist")
    if len(paths) != len(set(paths)):
        fail("duplicate manifest module path")
    physical = {p.relative_to(ROOT).as_posix() for p in (ROOT / "engine/modules").rglob("*.txt")}
    extra, missing = physical - set(paths), set(paths) - physical
    if extra or missing:
        fail(f"manifest/module-files mismatch: unregistered={sorted(extra)} missing={sorted(missing)}")
    ids = {e["module_id"] for e in entries}
    for entry in entries:
        module_id = entry["module_id"]
        if entry.get("required") is True:
            if entry.get("load_class") != "mandatory_core":
                fail(f"required module must be mandatory_core: {module_id}")
            if any((next(x for x in entries if x["module_id"] == dep)).get("required") is not True for dep in entry.get("dependencies", [])):
                fail(f"mandatory module depends on optional module: {module_id}")
            continue
        activation = entry.get("activation")
        if not isinstance(activation, dict):
            fail(f"optional module missing activation object: {module_id}")
        if not any(activation.get(k) for k in ("intents", "system_events", "required_capabilities")):
            fail(f"optional module lacks activation trigger: {module_id}")
        if not set(activation).issubset({"intents", "system_events", "required_capabilities"}):
            fail(f"optional activation has unknown trigger: {module_id}")
        for kind, values in activation.items():
            if not isinstance(values, list) or any(not isinstance(v, str) or not v.strip() for v in values) or len(values) != len(set(values)):
                fail(f"invalid or duplicate optional activation labels: {module_id}/{kind}")
    if "adapters.storage" in next(e for e in entries if e["module_id"] == "flow.onboarding")["dependencies"]:
        fail("onboarding must not require storage for session-only execution")


def validate_loader_boundary(loader: str) -> None:
    if len(loader.encode("utf-8")) > 4096:
        fail("Stage-1 loader exceeds 4KiB orchestration budget")
    require("Stage-1 loader", loader, [
        "Stage-1 orchestration only", "LIVE REF / CACHE SAFETY", "PINNED SNAPSHOT",
        "MODULE HANDOFF", "release.resolver", "release.updater", "refresh engine",
        "LOCAL STATE", "WAITING_USER", LIVE_REF,
    ])
    forbidden = [
        "save your LWAI setup", "save your progress in your own cloud storage", "Allow always", "Google Drive", "Dropbox", "OneDrive", "Box",
        "screenname", "strategic baseline", "GEAR / UPGRADE ORE", "SKILL MEDALS",
        "DRONE / COMPONENTS / CHIPS", "EVENT STORES / BLACK MARKET / BOUNTY", "COMBAT DIAGNOSIS",
        "domain.season-intelligence", PUBLIC_INSTALL_URL,
    ]
    for token in forbidden:
        if token in loader:
            fail(f"Stage-1 loader leaked delegated policy/domain/transport content: {token}")


def validate_resolution_contract(latest: dict, loader: str, full: str, readme: str) -> None:
    resolver = read("engine/modules/release/resolver.txt")
    updater = read("engine/modules/release/updater.txt")
    bootstrap = read("engine/modules/release/bootstrap.txt")
    contract = read("contracts/bootstrap-resolution.md")
    quick = read("docs/quick-install.md")

    if latest.get("preferred_install_url") != PUBLIC_INSTALL_URL:
        fail("LATEST preferred_install_url is not first-party LastWarAI.com")
    if latest.get("preferred_install_instruction") != PUBLIC_INSTALL_INSTRUCTION:
        fail("LATEST preferred_install_instruction drifted from canonical first-party installer")
    if latest.get("legacy_install_urls") not in (None, []):
        fail("LATEST must not advertise deprecated legacy installer aliases")
    if latest.get("public_entrypoint_authority") is not False:
        fail("public entrypoint must explicitly be non-authoritative for current version")
    if latest.get("live_ref_source") != LIVE_REF or latest.get("mutable_source_urls_are_authority") is not False:
        fail("LATEST live-ref/cache authority metadata invalid")

    for label, body in [("loader", loader), ("full", full), ("resolver", resolver), ("bootstrap", bootstrap), ("resolution contract", contract), ("README", readme)]:
        if LIVE_REF not in body:
            fail(f"{label} missing live Production ref")
    for label, body in [("full", full), ("bootstrap", bootstrap), ("resolution contract", contract), ("README", readme), ("quick install", quick)]:
        if PUBLIC_INSTALL_URL not in body:
            fail(f"{label} missing first-party public installer")

    require("resolver", resolver, [
        "LIVE REF RESOLUTION", "PIN-ONCE SNAPSHOT", "production_commit_sha",
        "40-lowercase-hex", "Do not fabricate a SHA", "cached raw `main` files",
        "Fresh install with no live ref capability", "release.updater",
    ])
    require("updater", updater, ["`release.resolver` is the only Production freshness authority", "SAME C", "Never mix commits", "refresh engine", "RECOVERY-SNAPSHOT HANDOFF"])
    require("recovery package", read("contracts/recovery-package.md"), ["deterministic", "RECOVERY_MANIFEST.json", "SHA256SUMS", "One recovery transaction uses one source only", "LOCAL STATE"])
    require("evidence ingestion", read("contracts/evidence-ingestion.md"), ["Task relevance must never determine persistence relevance", "RECOVERY_REQUIRED", "verification-read", "active_account_id", "shared GitHub Production"])
    require("modular transport", read("contracts/modular-transport.md"), ["supported ChatGPT installer is one fetch", "one-fetch host", "Default modular cutover is closed", "FIRST_PARTY_SNAPSHOT_BASE", "LOCAL STATE", "compiler output"])
    require("resolution contract", contract, ["Stage 0", "Stage 1", "Pin once", "4 KiB", "first-party", "Deprecated URL shorteners are unsupported"])
    require("release.bootstrap", bootstrap, [PUBLIC_INSTALL_INSTRUCTION, "Deprecated URL shorteners are unsupported", "current-version authority"])

    for body, label in [(loader, "Stage-1"), (full, "full fallback"), (bootstrap, "release.bootstrap"), (contract, "bootstrap-resolution contract"), (quick, "quick install")]:
        if "tinyurl.com" in body.lower():
            fail(f"{label} still references retired TinyURL compatibility")
    if PUBLIC_INSTALL_INSTRUCTION in loader:
        fail("Stage-1 duplicated public transport installer")

    retired_shortener_surfaces = [
        "engine/modules/release/bootstrap.txt",
        "contracts/bootstrap-resolution.md",
        "contracts/operating-canon.md",
        "contracts/release.md",
        "contracts/export-bootstrap.md",
        "docs/quick-install.md",
        "docs/architecture.md",
        "docs/deployment.md",
        "SECURITY.md",
    ]
    for rel in retired_shortener_surfaces:
        if "tinyurl.com" in read(rel).lower():
            fail(f"active Production surface still references retired TinyURL: {rel}")


def validate_storage_security(full: str) -> None:
    storage = read("engine/modules/adapters/storage.txt")
    contract = read("contracts/storage-adapter.md")
    ux = read("contracts/user-experience.md")
    persistence = read("engine/modules/core/persistence.txt")
    internal = "\n".join([persistence, storage, contract, full]).lower()
    combined = "\n".join([storage, contract, ux, full])
    require("mandatory privacy owner", persistence, ["PUBLIC / PRIVATE DATA PLACEMENT", "CLOUD WORKSPACE SECURITY — ABSOLUTE BOUNDARY"])
    require("storage adapter", storage, [
        "CLOUD WORKSPACE SECURITY — ABSOLUTE BOUNDARY", "COMPACT USER-VISIBLE SECURITY REASSURANCE", "storage-api/1",
        "Never silently choose Google Drive", "Allow always", "CONNECTION VERIFICATION",
        "Workspace-only guardrail is active", "Dropbox", "OneDrive", "Box",
    ])
    for phrase in [
        "outside that workspace", "other chatgpt/app workspaces", "broader connector",
        "provider-wide", "unrelated provider",
    ]:
        if phrase not in internal:
            fail(f"workspace security contract missing internal concept: {phrase}")
    for verb in ["read", "list", "search", "inspect", "modify", "move", "rename", "delete"]:
        if verb not in internal:
            fail(f"workspace security contract missing prohibited operation: {verb}")
    if COMPACT_REASSURANCE not in combined:
        fail("compact user-facing workspace reassurance missing")
    if "Never request game/ChatGPT/provider credentials" not in persistence or any(token not in persistence for token in ("passwords", "session cookies/tokens", "authentication captures", "OAuth codes", "access/refresh tokens")) or "Inherit PUBLIC / PRIVATE DATA PLACEMENT credential prohibition" not in storage:
        fail("mandatory credential prohibition or adapter inheritance missing")


def validate_friendly_ux(full: str) -> None:
    guidance = read("engine/modules/core/guidance.txt")
    persistence = read("engine/modules/core/persistence.txt")
    onboarding = read("engine/modules/flows/onboarding.txt")
    storage = read("engine/modules/adapters/storage.txt")
    bootstrap = read("engine/modules/release/bootstrap.txt")
    updater = read("engine/modules/release/updater.txt")
    contract = read("contracts/user-experience.md")
    for label, body in [("full", full), ("onboarding", onboarding), ("UX contract", contract)]:
        if FIRST_RUN_PROMPT not in body:
            fail(f"{label} lost compact first-run persistence choice")
    combined = "\n".join([full, guidance, persistence, onboarding, storage, bootstrap, contract]).lower()
    if "never default to google drive" not in combined and "never silently choose google drive" not in combined:
        fail("provider flow does not prohibit silent Google Drive default")
    for label, body in [("full", full), ("storage", storage), ("UX contract", contract)]:
        require(label, body, ["Google Drive", "Allow always"])
    require("onboarding flow", onboarding, ["flow.onboarding", "onboarding_required", "adapters.storage", "storage_authorization_return"])
    for label, body in [("full", full), ("storage", storage), ("UX contract", contract)]:
        if COMPACT_REASSURANCE not in body:
            fail(f"{label} lost compact provider-authorization reassurance")
    require("friendly updater", updater, ["FRIENDLY UPDATE UX", "Apply core.guidance USER-FACING LANGUAGE", "LWAI updated successfully.` only after step 8 and HOST EXECUTION PROOF BOUNDARY"])
    for token in ["WAITING_USER", "strategic baseline", "first", "screenname"]:
        if token.lower() not in combined:
            fail(f"guided onboarding contract lost: {token}")


def main() -> None:
    for rel in REQUIRED_FILES:
        if not (ROOT / rel).is_file():
            fail(f"required file missing: {rel}")

    latest = read_json("releases/LATEST.json")
    manifest = read_json("engine/MANIFEST.json")
    migrations = read_json("releases/MIGRATIONS.json")
    manifest_schema = read_json("schemas/engine-manifest.schema.json")
    account_schema = read_json("schemas/account-registry.schema.json")
    loader = read("engine/BOOTSTRAP.txt")
    full = read("engine/BOOTSTRAP_FULL.txt")
    readme = read("README.md")
    workflow = read(".github/workflows/validate.yml")
    health_workflow = read(".github/workflows/production-health.yml")

    version = latest.get("engine_version"); schema_version = latest.get("schema_version"); engine_api = latest.get("engine_api_version")
    if not version or not schema_version or not engine_api:
        fail("LATEST missing engine/schema/API identity")
    if schema_version != CURRENT_SCHEMA:
        fail("Production current schema unexpectedly changed")
    if header_value(loader, "engine_version") != version or header_value(full, "engine_version") != version:
        fail("loader/full fallback version mismatch with LATEST")
    if header_value(loader, "engine_api_version") != engine_api or header_value(full, "engine_api_version") != engine_api:
        fail("loader/full fallback API mismatch with LATEST")
    for obj, label in [(latest, "LATEST"), (manifest, "MANIFEST")]:
        if obj.get("engine_version") != version or obj.get("schema_version") != schema_version or obj.get("engine_api_version") != engine_api:
            fail(f"{label} identity mismatch")
        if obj.get("sanitized") is not True or obj.get("account_state_included") is not False:
            fail(f"{label} sanitization flags invalid")
        if obj.get("channel") != "Production":
            fail(f"{label} must identify Production channel")
    if manifest.get("integrity_mode") != "git_blob_sha1":
        fail("unsupported manifest integrity mode")

    expected_metadata = {
        "github_repository": REPO,
        "github_bootstrap_source": RAW_BOOT,
        "module_manifest_source": RAW_MANIFEST,
        "full_fallback_source": RAW_FULL,
        "migration_graph_source": RAW_MIGRATIONS,
    }
    for key, expected in expected_metadata.items():
        if latest.get(key) != expected:
            fail(f"LATEST {key} invalid")

    recovery = latest.get("recovery_package") or {}
    expected_recovery = {
        "format_version": "1.0",
        "builder": "scripts/build_recovery_package.py",
        "validator": "scripts/validate_recovery_package.py",
        "primary_bootstrap": "engine/BOOTSTRAP.txt",
        "legacy_fallback_included_by_default": True,
        "public_transport_cutover": False,
        "sanitized": True,
        "account_state_included": False,
    }
    for key, expected in expected_recovery.items():
        if recovery.get(key) != expected:
            fail(f"LATEST recovery_package {key} invalid")

    recovery_schema = read_json("schemas/recovery-package.schema.json")
    if recovery_schema.get("title") != "LWAI Recovery Package Manifest":
        fail("recovery-package schema identity invalid")

    modular_transport = latest.get("modular_transport") or {}
    expected_modular_transport = {
        "phase": "compatibility_only_not_default_candidate",
        "opt_in_url": "https://lastwarai.com/modular",
        "opt_in_alias": "https://lastwarai.com/modular/config.txt",
        "snapshot_url_template": "https://lastwarai.com/snapshot/{commit}/{runtime_path}",
        "transport_version": "3.2-modular-optin",
        "default_cutover": False,
        "discoverable_by_default": False,
        "live_deployment_required": False,
        "fresh_host_evidence_required": False,
        "supported_default_transport": "single_response_root",
        "chatgpt_host_constraint": "one_initial_user_supplied_bare_origin_fetch",
        "last_known_good_version": "2026-09-28.46",
    }
    for key, expected in expected_modular_transport.items():
        if modular_transport.get(key) != expected:
            fail(f"LATEST modular_transport {key} invalid")

    compiled = latest.get("compiled_single_response") or {}
    expected_compiled = {
        "plan": "engine/standalone/plan.json",
        "builder": "scripts/build_bootstrap_full.py",
        "output": "engine/BOOTSTRAP_FULL.txt",
        "deterministic": True,
        "generated_artifact": True,
        "direct_edits_forbidden": True,
        "supported_chatgpt_transport": "https://lastwarai.com",
        "host_model": "single_initial_user_supplied_bare_origin_fetch",
    }
    for key, expected in expected_compiled.items():
        if compiled.get(key) != expected:
            fail(f"LATEST compiled_single_response {key} invalid")

    validate_loader_boundary(loader)
    validate_resolution_contract(latest, loader, full, readme)
    validate_storage_security(full)
    validate_friendly_ux(full)
    current_contracts = ["SECURITY.md", "CONTRIBUTING.md", "contracts/release.md", "contracts/automatic-updates.md", "engine/modules/release/bootstrap.txt"]
    active_text = "\n".join(read(path) for path in current_contracts)
    for stale in ("tinyurl.com/2yxf7f5x", "The TinyURL remains", "small sanitized Stage-0 locator", "Stage-0 locator is reachable", "fetches canonical `LATEST.json` first", "Google distribution mirror"):
        if stale in active_text:
            fail(f"obsolete active-release behavior still present: {stale}")
    if "complete sanitized, exact-commit compiled configuration" not in read("SECURITY.md"):
        fail("SECURITY.md missing one-response delivery model")
    validate_manifest_schema_shape(manifest_schema)
    validate_workspace_schema_graph(migrations)

    entries = manifest.get("modules") or []
    if not entries:
        fail("manifest contains no modules")
    ids = [e.get("module_id") for e in entries]
    if None in ids or len(ids) != len(set(ids)):
        fail("module ids missing or duplicated")
    validate_dag(entries)
    validate_manifest_topology(manifest, entries)
    validate_modules(entries, engine_api, schema_version)

    if account_schema.get("title") != "LWAI Workspace Account Registry" or "audit_sessions" not in (account_schema.get("properties") or {}):
        fail("account registry schema identity/coverage invalid")

    migration = latest.get("migration") or {}
    migration_from = migration.get("from")
    if migration_from:
        matching = [e for e in migrations.get("edges") or [] if e.get("from") == migration_from and e.get("to") == version]
        if not matching:
            fail(f"missing migration graph edge {migration_from} -> {version}")
        edge = matching[0]
        if edge.get("schema_to") != schema_version or edge.get("local_state_action") != "preserve" or edge.get("requires_user_reonboarding") is not False or edge.get("requires_account_rewrite") is not False:
            fail("release migration edge is not state-preserving")

    archive_rel = f"releases/{version}.json"
    if not (ROOT / archive_rel).is_file():
        fail(f"versioned release manifest missing: {archive_rel}")
    archive = read_json(archive_rel)
    try:
        validate_release_projections(latest, archive, migrations)
    except (ValueError, KeyError, TypeError) as exc:
        fail(str(exc))
    if archive.get("engine_version") != version or archive.get("schema_version") != schema_version or archive.get("sanitized") is not True or archive.get("account_state_included") is not False:
        fail("versioned release manifest identity/privacy invalid")
    if archive.get("preferred_install_url") != PUBLIC_INSTALL_URL or archive.get("installer") != PUBLIC_INSTALL_INSTRUCTION:
        fail("versioned release manifest public installer mismatch")

    require("README", readme, [
        PUBLIC_INSTALL_INSTRUCTION,
        LIVE_REF,
        "releases/LATEST.json",
        "Private player/account state does not belong in this repository.",
    ])
    if version in readme:
        fail("README must not pin a mutable engine version; use releases/LATEST.json instead")
    for token in [
        "Cloudflare", "4 KiB", "release.resolver", "Allow always",
        "workers_dev", "preview_urls", "cache.enabled",
    ]:
        if token in readme:
            fail(f"README leaked internal or stale-prone detail: {token}")

    require("workflow", workflow, [
        "python scripts/validate_release.py", "python scripts/validate_instruction_budget.py",
        "python -m unittest discover -s tests -p 'test_*.py' -v",
        "scripts/build_bootstrap_full.py --check", "scripts/build_recovery_package.py", "scripts/validate_recovery_package.py", "scripts/build_source_snapshot.py", "scripts/validate_source_snapshot.py", "scripts/validate_modular_transport.mjs", "actions/setup-node@v4", "fetch-depth: 0",
    ])
    live_checks = ["scripts/validate_public_entrypoint.py", "scripts/validate_live_modular_entrypoint.py"]
    require("Production health workflow", health_workflow, live_checks + [
        'echo "LWAI_EXPECTED_MAIN_SHA=${GITHUB_SHA}" >> "$GITHUB_ENV"', "if: github.event_name == 'push'",
        "persist-credentials: false", "contents: read", "schedule:"])
    if any(check in workflow for check in live_checks):
        fail("live Production health checks must not run in candidate validation")
    if "continue-on-error" in workflow or "continue-on-error" in health_workflow:
        fail("workflows must not mask failures with continue-on-error")
    if "pull_request" in health_workflow:
        fail("Production health must not become a pull-request check")
    if "python -m unittest -v test_runtime_behavior.py" in workflow:
        fail("workflow still uses brittle handwritten unittest module list")


    require("full fallback", full, [
        "GLOBAL EPISTEMIC INTEGRITY CONTRACT", "WORKSPACE SCHEMA MIGRATION", "MIGRATION-COMPATIBLE BOOTSTRAP",
        "RUNTIME CHECKPOINT MODEL", "RUNTIME JOURNAL", "RECOVERY-FIRST STARTUP", "WRITE-AHEAD / IDEMPOTENCY",
        "STORAGE ADAPTER API", "GEAR / UPGRADE ORE", "SKILL MEDALS", "RESEARCH", "DRONE / COMPONENTS / CHIPS",
        "EVENT STORES / BLACK MARKET / BOUNTY", "COMBAT DIAGNOSIS", "SEASON INTELLIGENCE",
    ])

    public_text = "\n".join(read(rel) for rel in REQUIRED_FILES if rel.endswith((".md", ".txt", ".json", ".yml", ".py", ".js")))
    for marker in ["CP-20260829-011", "J-20260829-011", "CP-20260829-015", "J-20260829-015", "PRIVATE_RC_STAGED"]:
        if marker in public_text:
            fail(f"candidate contains private release marker: {marker}")
    if re.search(r"\b(?:ghp|github_pat|sk)-[A-Za-z0-9_\-]{12,}\b", public_text, re.I):
        fail("candidate contains possible credential token")
    if re.search(r"BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY", public_text):
        fail("candidate contains possible private key")

    parameter_report = audit_policy_parameter_projections(ROOT)
    if parameter_report["canonical_minutes"] != 360:
        fail("policy parameter change requires independent acceptance test/update (current 360-minute contract)")
    policy_report = audit_policy_registry(ROOT)
    print(f"PASS: shadow policy ownership/consumer map: {policy_report['controls']} controls / {policy_report['modules']} modules")
    print(f"PASS: LWAI Production {version} / API {engine_api} / schema {schema_version} passed first-party installer, live-ref, pinned-snapshot, graph, integrity, privacy, workspace-security, migration, staged UX and 4KiB loader-boundary checks")


if __name__ == "__main__":
    main()
