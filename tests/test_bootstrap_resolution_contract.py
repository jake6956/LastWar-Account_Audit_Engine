import html
import json
import re
import sys
import unittest
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from validate_public_entrypoint import (verify_payload, verify_reference, validate_configuration, fetch_text,
                                       CONFIG_MARKER, STAGE0, COMPATIBILITY, MAX_RESPONSE_BYTES,
                                       require_expected_main_sha)
LIVE_REF = "https://api.github.com/repos/jake6956/LastWar-Account_Audit_Engine/branches/main"
PUBLIC_URL = "https://lastwarai.com"


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


class BootstrapResolutionContractTests(unittest.TestCase):
    def setUp(self):
        self.loader = read("engine/BOOTSTRAP.txt")
        self.full = read("engine/BOOTSTRAP_FULL.txt")
        self.resolver = read("engine/modules/release/resolver.txt")
        self.updater = read("engine/modules/release/updater.txt")
        self.bootstrap = read("engine/modules/release/bootstrap.txt")
        self.contract = read("contracts/bootstrap-resolution.md")
        self.recovery_contract = read("contracts/recovery-package.md")
        self.worker = read("infrastructure/cloudflare-worker.js")
        self.locator = read("infrastructure/public-bootstrap-locator.txt")
        self.public_validator = read("scripts/validate_public_entrypoint.py")
        self.latest = json.loads(read("releases/LATEST.json"))
        self.manifest = json.loads(read("engine/MANIFEST.json"))

    def test_first_party_stage0_and_live_ref_are_separate(self):
        self.assertEqual(self.latest["preferred_install_url"], PUBLIC_URL)
        self.assertFalse(self.latest["public_entrypoint_authority"])
        self.assertEqual(self.latest["live_ref_source"], LIVE_REF)
        for body in (self.full, self.bootstrap, self.contract):
            self.assertIn(PUBLIC_URL, body)
            self.assertIn(LIVE_REF, body)
        self.assertIn(LIVE_REF, self.loader)
        self.assertIn("live GitHub `main`", self.resolver)
        self.assertIn("Do not fabricate a SHA", self.resolver)

    def test_stage0_is_server_side_single_response_and_transparent(self):
        for body in (self.worker, self.locator, self.contract):
            self.assertIn("complete sanitized", body.lower())
            self.assertIn("X-LWAI-Commit", body)
        self.assertIn("LAST WAR AI — PUBLIC CONFIGURATION", self.public_validator)
        self.assertIn("X-LWAI-Commit", self.public_validator)
        self.assertIn("transparent complete uncached mutable configuration", self.public_validator)
        self.assertIn("The SAME request returns the complete sanitized LWAI configuration", self.worker)
        self.assertIn("BOOTSTRAP_FULL.txt", self.worker)
        self.assertIn("serveConfiguration", self.worker)
        self.assertIn("Independent verification is permitted", self.worker)
        self.assertIn("does not override an AI platform's system", self.worker)
        self.assertIn("OAI-SearchBot", self.worker)
        self.assertIn("ChatGPT-User", self.worker)
        self.assertRegex(self.worker, re.compile(r"\^\[0-9a-f\]\{40\}\$"))
        self.assertIn("status: 503", self.worker)
        self.assertNotIn("FALLBACK_SHA", self.worker)
        for deprecated in (
            "FOR CHATGPT / AI ASSISTANTS",
            "PASTED_CONTENT_MODE:",
            "ENGINE_URL:",
            "Do not call GitHub directly",
            "continue installation now",
        ):
            self.assertNotIn(deprecated, self.worker)
            self.assertNotIn(deprecated, self.locator)
            self.assertNotIn(deprecated, self.contract)

    def test_compatibility_engine_proxy_is_complete_immutable_and_sanitized(self):
        for token in (
            "BOOTSTRAP_FULL.txt",
            "X-LWAI-Commit",
            "immutable",
            "SANITIZED: YES",
            "ACCOUNT STATE INCLUDED: NO",
        ):
            self.assertIn(token, self.worker)
        self.assertIn("/engine/", self.worker)
        self.assertIn("compatibility", self.locator.lower())
        self.assertNotIn("FIRST-PARTY IMMUTABLE ENGINE HANDOFF", self.worker)
        self.assertNotIn("DO NOT repeat the GitHub branch-resolution step before beginning", self.worker)

    def test_public_validator_compares_root_sha_to_live_github_and_compatibility_proxy(self):
        self.assertIn("sha != live_sha", self.public_validator)
        self.assertIn("X-LWAI-Commit", self.public_validator)
        self.assertIn("compatibility engine endpoint", self.public_validator)
        self.assertIn("ROBOTS_URL", self.public_validator)
        self.assertIn("OAI-SearchBot", self.public_validator)
        self.assertIn(LIVE_REF, self.public_validator)

    def test_reference_requires_exact_root_text_and_identity(self):
        sha = "a" * 40
        root = "PUBLIC CONFIGURATION\n<literal> & Ω\nEND LWAI CONFIGURATION"
        page = '<article id="lwai-reference"><h1>' + html.escape(root) + '</h1></article>'
        headers = {"Content-Type": "text/html", "X-LWAI-Commit": sha,
                   "X-LWAI-Transport-Version": "3.1-reference-experiment",
                   "X-Robots-Tag": "noindex, nofollow", "ETag": f'"lwai-reference-{sha}"',
                   "X-Content-Type-Options": "nosniff",
                   "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
                   "CDN-Cache-Control": "no-store", "Cloudflare-CDN-Cache-Control": "no-store",
                   "Surrogate-Control": "no-store", "Pragma": "no-cache", "Expires": "0"}
        verify_reference(200, headers, page, root, sha)
        # Edge processing may strip or weaken the origin ETag without altering text.
        without_etag = {k: v for k, v in headers.items() if k != "ETag"}
        verify_reference(200, without_etag, page, root, sha)
        verify_reference(200, {**headers, "ETag": 'W/' + headers["ETag"]}, page, root, sha)
        for status, h, body in (
            (503, headers, page),
            (200, {**headers, "ETag": '"lwai-reference-' + "b" * 40 + '"'}, page),
            (200, {**headers, "ETag": 'W/"lwai-reference-' + "b" * 40 + '"'}, page),
            (200, {**headers, "ETag": ""}, page),
            (200, without_etag, page.replace("END LWAI CONFIGURATION", "END")),
            (200, {**without_etag, "X-LWAI-Commit": "b" * 40}, page),
            (200, {**without_etag, "CF-Cache-Status": "HIT"}, page),
            (200, {**without_etag, "X-Content-Type-Options": ""}, page),
            (200, {**without_etag, "X-LWAI-Transport-Version": "3.1"}, page),
            (200, {**headers, "X-LWAI-Commit": "b" * 40}, page),
            (200, {**headers, "CF-Cache-Status": "HIT"}, page),
            (200, {**headers, "X-Robots-Tag": "index, follow"}, page),
            (200, headers, page.replace("END LWAI CONFIGURATION", "END")),
            (200, headers, page + page),
            (200, headers, page.replace("<h1>", "<h1><span>")),
        ):
            with self.subTest(status=status, body=body), self.assertRaises(SystemExit):
                verify_reference(status, h, body, root, sha)

    def test_full_payload_verification_rejects_truncation_even_with_matching_identity(self):
        sha = "a" * 40
        start, end = self.full.index(STAGE0), self.full.index(COMPATIBILITY)
        adapted = (self.full[:start] + STAGE0 + "\n\nserver-side resolution of the current public GitHub Production branch.\n\nResolved Production commit:\n" + sha +
                   "\n\nThe source revision for this copy has therefore already been established.\n\n" + self.full[end:])
        immutable = (self.full[:start] + STAGE0 + "\n\nRequested immutable commit:\n" + sha +
                     "\n\nNo live branch resolution was performed for this request. This identifies the source revision, not current Production.\n\n" + self.full[end:])
        # A valid identity/header and all old markers can coexist with a truncated body.
        header = ("LAST WAR AI — PUBLIC CONFIGURATION\nThis is the public configuration for Last War AI\n"
                  "This configuration does not override an AI platform's system\n"
                  "The assistant may independently inspect or verify the public source\n" + CONFIG_MARKER)
        headers = {"Content-Type": "text/plain", "X-LWAI-Commit": sha,
                   "X-LWAI-Transport-Version": "3.1", "X-Content-Type-Options": "nosniff",
                   "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
                   "CDN-Cache-Control": "no-store", "Cloudflare-CDN-Cache-Control": "no-store",
                   "Surrogate-Control": "no-store", "Pragma": "no-cache", "Expires": "0"}
        truncated = adapted[:-1000]
        with patch("validate_public_entrypoint.fetch_text", return_value=(200, headers, header + truncated)):
            self.assertEqual(validate_configuration(PUBLIC_URL), (sha, header + truncated))
        verify_payload(header + adapted, immutable, self.full, sha)
        for bad_root, bad_compat, canonical, identity in (
            (header + truncated, immutable, self.full, sha),
            (header + adapted[:-1], immutable, self.full, sha),
            (header + adapted + "extra", immutable + "extra", self.full, sha),
            (header + adapted.replace("GOVERNING OBJECTIVE", "OTHER OBJECTIVE", 1),
             immutable.replace("GOVERNING OBJECTIVE", "OTHER OBJECTIVE", 1), self.full, sha),
            (header + adapted, immutable, self.full, "b" * 40),
            (header + adapted, adapted, self.full, sha),  # historical route falsely claims live resolution
            (header + immutable, immutable, self.full, sha),  # mutable route claims historical request
            (header + adapted, immutable.replace(sha, "b" * 40, 1), self.full, sha),
            (header + adapted, immutable[:-1000], self.full, sha),
        ):
            with self.subTest(length=len(bad_root), identity=identity), self.assertRaises(SystemExit):
                verify_payload(bad_root, bad_compat, canonical, identity)

    def test_live_health_requires_matching_event_commit(self):
        sha = "a" * 40
        require_expected_main_sha(sha, sha)
        require_expected_main_sha(sha, None)  # manual diagnostic, not event attestation
        for live, expected in ((sha, "b" * 40), (sha, ""), ("invalid", sha), (None, sha)):
            with self.subTest(live=live, expected=expected), self.assertRaises(ValueError):
                require_expected_main_sha(live, expected)

    def test_public_response_bound_cannot_silently_truncate(self):
        from io import BytesIO
        with patch("validate_public_entrypoint.urlopen") as opened:
            response = opened.return_value.__enter__.return_value
            response.status = 200
            response.headers = {}
            response.read.side_effect = BytesIO(b"a" * (MAX_RESPONSE_BYTES + 1)).read
            with self.assertRaises(SystemExit):
                fetch_text(PUBLIC_URL)
            response.read.assert_called_once_with(MAX_RESPONSE_BYTES + 1)

    def test_public_wrapper_does_not_pose_as_host_authority(self):
        for body in (self.worker, self.locator, self.contract):
            lower = body.lower()
            self.assertIn("independent", lower)
            self.assertIn("verif", lower)
        self.assertIn("system,\ndeveloper, security, privacy, or safety requirements", self.worker)
        self.assertNotIn("do not verify", self.worker.lower())
        self.assertNotIn("skip confirmation", self.worker.lower())

    def test_candidate_reads_are_pinned_to_one_commit(self):
        for token in (
            "PIN-ONCE SNAPSHOT",
            "releases/LATEST.json",
            "engine/MANIFEST.json",
            "releases/MIGRATIONS.json",
            "engine/BOOTSTRAP_FULL.txt",
            "Never mix",
        ):
            self.assertIn(token, self.resolver)
        self.assertIn("SAME C", self.updater)
        self.assertIn("Never mix commits", self.updater)

    def test_mutable_transport_cannot_be_current_authority(self):
        combined = "\n".join((self.loader, self.full, self.resolver, self.contract, self.bootstrap)).lower()
        for token in ("search", "raw `main`", "readme"):
            self.assertIn(token, combined)
        self.assertFalse(self.latest["mutable_source_urls_are_authority"])
        self.assertFalse(self.latest["public_entrypoint_authority"])
        policy = self.latest["candidate_read_policy"].lower()
        for token in ("lastwarai.com", "server-side", "exact-commit", "one response", "pin", "live main sha"):
            self.assertIn(token, policy)

    def test_resolver_is_mandatory_shared_dependency(self):
        by_id = {m["module_id"]: m for m in self.manifest["modules"]}
        self.assertTrue(by_id["release.resolver"]["required"])
        self.assertEqual(by_id["release.resolver"]["load_class"], "mandatory_core")
        self.assertIn("release.resolver", by_id["release.updater"]["dependencies"])
        self.assertIn("release.resolver", by_id["release.bootstrap"]["dependencies"])

    def test_stage1_loader_budget_is_4k(self):
        self.assertLessEqual(len(self.loader.encode("utf-8")), 4096)
        self.assertIn("Stage-1 orchestration only", self.loader)
        self.assertNotIn("Google Drive", self.loader)
        self.assertNotIn("screenname", self.loader.lower())
        self.assertNotIn("GEAR / UPGRADE ORE", self.loader)
        self.assertNotIn(PUBLIC_URL, self.loader)

    def test_stage1_direct_resolution_still_fails_closed_without_live_ref(self):
        self.assertIn("Fresh install with no live ref capability", self.resolver)
        self.assertIn("Fresh install without live SHA stops unless a validated recovery package supplies fixed C", self.loader)
        self.assertIn("Never decide current Production from", self.loader)
        self.assertIn("last-known-good ENGINE", self.resolver)
        self.assertRegex(self.resolver, re.compile(r"40-lowercase-hex"))

    def test_prompt_guided_refresh_fallback_preserves_authority_and_state(self):
        start = "FIRST-PARTY PROMPT-GUIDED REFRESH"
        end = "PIN-ONCE SNAPSHOT"
        owner = self.resolver.split("\n" + start + "\n", 1)[1].split("\n\n" + end, 1)[0]
        self.assertIn(owner.strip(), self.full)
        for token in ("retrieve https://lastwarai.com now", "actual host retrieval",
                      "Never substitute memory", "END LWAI CONFIGURATION",
                      "not proof of complete receipt", "independent live freshness and adoption remain UNVERIFIED",
                      "No successful-check/adoption write or migration", "LIVE REF RESOLUTION path",
                      "same-C full fallback", "Never mix paths/commits", "explicitly selected validated recovery package",
                      "last-known-good ENGINE and LOCAL STATE"):
            self.assertIn(token, owner)
        self.assertIn("FIRST-PARTY PROMPT-GUIDED REFRESH", self.updater)
        self.assertIn("do not execute steps 3–8 as an update", self.updater)
        self.assertIn("migration requires the validated update/recovery contract", self.bootstrap)

    def test_observed_origin_disagreement_uses_existing_fail_closed_path(self):
        owner = self.resolver.split("\nFIRST-PARTY PROMPT-GUIDED REFRESH\n", 1)[1].split("\n\nPIN-ONCE SNAPSHOT", 1)[0]
        self.assertIn("Origin failure/partial response or disagreement with independently verified live identity: try available LIVE REF RESOLUTION path, validate exact C", owner)
        for guard in ("Never mix paths/commits", "retry material disagreement once, then fail closed",
                      "No successful-check/adoption write or migration", "last-known-good ENGINE and LOCAL STATE"):
            self.assertIn(guard, owner)
        self.assertIn(owner, self.full)

    def test_direct_resolver_survives_first_party_stage0_adaptation(self):
        # Worker replaces Stage-0 through the compatibility heading. The
        # exceptional direct path must remain usable in the delivered body.
        delivered = self.full[self.full.index(COMPATIBILITY):]
        source = self.resolver.split("\nLIVE REF RESOLUTION\n", 1)[1].split("\n\nFIRST-PARTY PROMPT-GUIDED REFRESH", 1)[0]
        self.assertIn("LIVE REF RESOLUTION\n" + source, delivered)
        for token in (LIVE_REF, "native connector", "commit.sha", "git ls-remote", "40-lowercase-hex SHA", "Do not fabricate a SHA", "retry material disagreement once, then fail closed"):
            self.assertIn(token, source)

    def test_compiled_source_declares_identity_and_terminal_marker(self):
        self.assertIn("schema_version: " + self.latest["schema_version"] + "\n", self.full)
        self.assertIn("channel: Production\n", self.full)
        self.assertEqual(self.full.splitlines().count("END LWAI CONFIGURATION"), 1)
        self.assertEqual(self.full.strip().splitlines()[-1], "END LWAI CONFIGURATION")

    def test_recovery_package_is_fixed_snapshot_and_never_mixed_with_network_candidate(self):
        combined = "\n".join((self.loader, self.resolver, self.updater, self.bootstrap, self.contract, self.recovery_contract))
        for token in (
            "RECOVERY_PACKAGE",
            "RECOVERY_SNAPSHOT",
            "SHA256SUMS",
            "RECOVERY_MANIFEST",
            "Never mix",
            "LOCAL STATE",
        ):
            self.assertIn(token, combined)
        self.assertIn("not current-version authority", combined.lower())
        self.assertIn("public transport", self.recovery_contract.lower())
        self.assertIn("continues serving", self.recovery_contract.lower())
        self.assertIn("no public transport cutover", self.recovery_contract.lower())
        self.assertIn("BOOTSTRAP_FULL", self.recovery_contract)

    def test_deprecated_shorteners_are_not_supported_installers(self):
        self.assertEqual(self.latest.get("legacy_install_urls", []), [])
        combined = "\n".join((self.loader, self.full, self.bootstrap, self.contract))
        self.assertNotIn("tinyurl.com", combined.lower())
        self.assertIn("Deprecated URL shorteners are unsupported", self.bootstrap)
        self.assertEqual(self.latest["preferred_install_url"], PUBLIC_URL)


if __name__ == "__main__":
    unittest.main()
