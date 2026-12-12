import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


class PreferenceContractTests(unittest.TestCase):
    def setUp(self):
        self.module = read("engine/modules/core/preferences.txt")
        self.learning = read("engine/modules/core/preference-learning.txt")
        self.contract = read("contracts/preferences.md")
        self.fallback = read("engine/BOOTSTRAP_FULL.txt")
        self.manifest = json.loads(read("engine/MANIFEST.json"))
        self.schema = json.loads(read("schemas/preferences.schema.json"))
        self.latest = json.loads(read("releases/LATEST.json"))
        self.migrations = json.loads(read("releases/MIGRATIONS.json"))

    def test_preference_resolution_shell_is_mandatory_and_learning_is_on_demand(self):
        modules = {m["module_id"]: m for m in self.manifest["modules"]}
        pref = modules["core.preferences"]
        learning = modules["core.preference-learning"]
        self.assertTrue(pref["required"])
        self.assertEqual(pref["load_class"], "mandatory_core")
        self.assertIn("core.preferences", modules["release.bootstrap"]["dependencies"])
        self.assertFalse(learning["required"])
        self.assertEqual(learning["load_class"], "capability_on_demand")
        self.assertIn("core.preferences", learning["dependencies"])
        self.assertIn("preference_capture_candidate", learning["activation"]["system_events"])
        self.assertIn("preference_management_requested", learning["activation"]["system_events"])
        self.assertIn("preferences", learning["activation"]["intents"])
        self.assertIn("WORKSPACE", self.module)
        self.assertIn("ACCOUNT", self.module)
        self.assertIn("SESSION", self.module)

    def test_explicit_preferences_beat_tentative_and_defaults(self):
        for body in (self.module, self.contract, self.bounded(self.fallback, "PREFERENCES / PERSONALIZED UX", "PREFERENCE NOTEBOOK")):
            self.assertRegex(body, r"(?i)current explicit")
            self.assertRegex(body, r"(?i)tentative")
            self.assertRegex(body, r"(?i)(LWAI default|defaults)")
        self.assertIn("User correction wins immediately", self.module)

    def test_account_preferences_are_isolated(self):
        for body in (self.module, self.contract, self.fallback):
            self.assertIn("account_id", body)
            self.assertRegex(body, r"(?i)account.*override.*workspace|workspace.*account")
        for body in (self.module, self.fallback):
            self.assertIn("ACCOUNT is isolated to one immutable account_id", body)
            self.assertIn("ACCOUNT overrides WORKSPACE only for that account", body)
        self.assertIn("active account", self.contract.lower())

    def test_session_only_preferences_are_ephemeral(self):
        for body in (self.module, self.contract, self.fallback):
            self.assertRegex(body, r"(?i)session")
            self.assertRegex(body, r"(?i)ephemeral")
            self.assertRegex(body, r"(?i)(must not|without).*claim|false promise")

    def test_preferences_cannot_override_evidence_privacy_or_safety(self):
        for body in (self.module, self.contract, self.fallback):
            lower = body.lower()
            normalized = lower.replace("-", " ")
            for token in ("evidence", "privacy", "account isolation", "safety"):
                self.assertIn(token, normalized)
            self.assertRegex(lower, r"may not|never override|never:")

    def bounded(self, body, start, end):
        lines = body.splitlines()
        self.assertEqual(lines.count(start), 1, start)
        self.assertEqual(lines.count(end), 1, end)
        self.assertLess(lines.index(start), lines.index(end))
        return "\n".join(lines[lines.index(start)+1:lines.index(end)]).strip()

    def test_preference_user_controls_exist(self):
        # Never join modes: a missing control in one must fail independently.
        for mode, body in (("modular", self.learning), ("standalone", self.fallback)):
            controls = self.bounded(body, "USER CONTROL", "CORRECTION / REVOCATION")
            for token in (
                "show/list", "remember", "forget", "change", "re-scope account/workspace",
                "reset UX or active account preferences", "export", "WORKSPACE and active ACCOUNT",
                "don't save preferences", "stop learning preferences", "resume saving preferences",
                "without disabling ordinary account persistence", "Current instructions still apply",
            ):
                with self.subTest(mode=mode, control=token):
                    self.assertIn(token, controls)
        for token in ("viewing", "remembering", "changing", "re-scoping", "forgetting",
                      "resetting UX or active-account preferences", "exporting preferences",
                      "stop learning preferences", "resume saving preferences",
                      "without disabling ordinary account persistence"):
            self.assertIn(token, self.contract)
        learning = next(m for m in self.manifest["modules"] if m["module_id"] == "core.preference-learning")
        for intent in ("stop learning preferences", "resume saving preferences"):
            self.assertIn(intent, learning["activation"]["intents"])
        self.assertIn("preference_persistence_required", learning["activation"]["system_events"])

    def test_preference_shared_sections_are_exact_unique_projections(self):
        for body, start, end in (
            (self.module, "PREFERENCES / PERSONALIZED UX", "CAPTURE / MANAGEMENT ROUTING"),
            (self.learning, "PREFERENCE NOTEBOOK", "PREFERENCE LEARNING HANDOFF"),
        ):
            section = start + "\n" + self.bounded(body, start, end)
            self.assertEqual(self.fallback.count(section), 1, start)
            self.assertEqual(self.fallback.splitlines().count(start), 1)
        # Lifecycle obligations must exist in each projected execution mode, not just the source.
        for mode, body in (("modular", self.learning), ("standalone", self.fallback)):
            for start, end, clauses in (
                ("PREFERENCE NOTEBOOK", "MINIMUM ENTRY MODEL", ("no re-onboarding", "capture enabled and writable", "write/verify smallest affected notebook")),
                ("CORRECTION / REVOCATION", "ATOMICITY / RECOVERY", ("Stop applying challenged tentative entries", "superseded/revoked", "persist until changed/revoked")),
                ("ATOMICITY / RECOVERY", "PREFERENCE LEARNING HANDOFF" if mode == "modular" else "GOVERNING OBJECTIVE", ("verify durable content before retrying", "retain current-session behavior", "never claim success", "must not block/corrupt account facts")),
            ):
                for clause in clauses:
                    with self.subTest(mode=mode, section=start, clause=clause):
                        self.assertIn(clause, self.bounded(body, start, end))

    def test_private_feedback_is_not_auto_published(self):
        for body in (self.module, self.contract, self.fallback):
            lower = body.lower()
            self.assertIn("feedback", lower)
            self.assertRegex(lower, r"never (automatically |auto-)?(publish|transmit)|never automatically published")
            self.assertIn("github", lower)

    def test_consequential_preferences_require_explicit_user_direction(self):
        for body in (self.module, self.contract, self.fallback):
            lower = body.lower()
            self.assertIn("spending", lower)
            self.assertIn("privacy", lower)
            self.assertRegex(lower, r"require explicit|must not be inferred|never infer")

    def test_preference_schema_has_self_correcting_metadata(self):
        pref = self.schema["$defs"]["preference"]
        required = set(pref["required"])
        for key in ("key", "scope", "category", "value", "source_type", "confidence", "status"):
            self.assertIn(key, required)
        props = pref["properties"]
        for key in ("first_seen", "last_seen", "last_confirmed", "notes"):
            self.assertIn(key, props)

    def test_preferences_release_edge_remains_preserved_in_current_release(self):
        self.assertEqual(self.latest["schema_version"], "2.3")
        self.assertFalse(self.latest["migration"]["requires_user_reonboarding"])
        self.assertFalse(self.latest["migration"]["requires_account_rewrite"])
        edge = next(
            e for e in self.migrations["edges"]
            if e["from"] == "2026-08-30.31" and e["to"] == "2026-08-31.32"
        )
        self.assertEqual(edge["schema_from"], "2.3")
        self.assertEqual(edge["schema_to"], "2.3")
        self.assertIn("core.preferences", {m["module_id"] for m in self.manifest["modules"]})

    def test_standalone_fallback_has_preferences_parity(self):
        self.assertIn(f"engine_version: {self.latest['engine_version']}", self.fallback)
        self.assertIn("PREFERENCES / PERSONALIZED UX", self.fallback)
        self.assertIn("Preferences.md", self.fallback)
        self.assertIn("WORKSPACE", self.fallback)
        self.assertIn("ACCOUNT", self.fallback)
        self.assertIn("SESSION", self.fallback)


if __name__ == "__main__":
    unittest.main()
