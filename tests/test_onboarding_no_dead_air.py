import unittest
from pathlib import Path

from onboarding_flow import (
    INFRASTRUCTURE_ONLY_TERMINALS,
    resume_user_action,
    storage_authorization_return_steps,
    terminal_is_user_visible_action,
)
from reference_runtime import ProviderCapabilities

ROOT = Path(__file__).resolve().parents[1]


class OnboardingNoDeadAirTests(unittest.TestCase):
    def test_connected_success_rechecks_verifies_and_reaches_identity(self):
        caps = ProviderCapabilities(read=True, list=True, write=True, create=True)
        steps = storage_authorization_return_steps(caps, workspace_verified=True, discovery="VERIFIED_NEW")
        self.assertEqual(
            steps,
            [
                "recheck_storage_capabilities",
                "locate_or_create_private_workspace",
                "verify_private_workspace",
                "persist_identity_pending",
                "new_account_guidance",
            ],
        )
        self.assertTrue(terminal_is_user_visible_action(steps))

    def test_connected_failure_offers_choices_instead_of_dead_air(self):
        caps = ProviderCapabilities(read=True, list=True, write=False, create=False)
        steps = storage_authorization_return_steps(caps)
        self.assertEqual(
            steps,
            [
                "recheck_storage_capabilities",
                "storage_verification_failed_offer_retry_other_provider_or_session_only",
            ],
        )
        self.assertTrue(terminal_is_user_visible_action(steps))

    def test_existing_user_storage_return_lands_on_resume_or_question(self):
        caps = ProviderCapabilities(read=True, list=True, write=True, create=True)
        steps = storage_authorization_return_steps(caps, workspace_verified=True, discovery="EXISTING")
        self.assertEqual(steps[-1], "user_facing_account_selection_or_resume")
        self.assertTrue(terminal_is_user_visible_action(steps))

    def test_later_persistence_upgrade_resumes_original_action(self):
        caps = ProviderCapabilities(read=True, list=True, write=True, create=True)
        steps = storage_authorization_return_steps(caps, workspace_verified=True, discovery="VERIFIED_NEW", later_persistence_upgrade=True)
        self.assertEqual(steps[-1], "resume_original_user_action")
        self.assertTrue(terminal_is_user_visible_action(steps))

    def test_writable_capabilities_do_not_certify_workspace_or_new_account(self):
        caps = ProviderCapabilities(read=True, list=True, write=True, create=True)
        for verified in (False, None, "true", 1):
            with self.subTest(verified=verified):
                steps = storage_authorization_return_steps(caps, workspace_verified=verified, discovery="VERIFIED_NEW")
                self.assertEqual(steps[-1], "storage_verification_failed_offer_retry_other_provider_or_session_only")
                self.assertNotIn("persist_identity_pending", steps)
        for discovery in (None, "UNAVAILABLE", "AMBIGUOUS", "PARTIAL", False):
            for upgrade in (False, True):
                with self.subTest(discovery=discovery, upgrade=upgrade):
                    steps = storage_authorization_return_steps(caps, workspace_verified=True, discovery=discovery, later_persistence_upgrade=upgrade)
                    self.assertEqual(steps[-1], "discovery_recovery_required_offer_safe_choice")
                    self.assertNotIn("persist_identity_pending", steps)
                    self.assertNotIn("bind_session_state_nondestructively", steps)

    def test_existing_workspace_requires_identity_resolution_before_upgrade_binding(self):
        caps = ProviderCapabilities(read=True, list=True, write=True, create=True)
        steps = storage_authorization_return_steps(caps, workspace_verified=True, discovery="EXISTING", later_persistence_upgrade=True)
        self.assertEqual(steps[-1], "resolve_existing_account_before_session_binding")
        self.assertNotIn("bind_session_state_nondestructively", steps)
        self.assertTrue(terminal_is_user_visible_action(steps))

    def test_every_durable_onboarding_phase_has_a_visible_resume_action(self):
        expected = {
            "PERSISTENCE_DECISION": "ask_cloud_yes_or_no",
            "PROVIDER_SELECTION": "ask_provider_choice",
            "AUTHORIZATION_WAIT": "finish_connection_then_reply_connected",
            "IDENTITY_PENDING": "ask_identity_block",
            "BASELINE_PENDING": "ask_strategic_baseline",
            "FIRST_EVIDENCE_PENDING": "request_first_account_evidence",
            "RUNNING": "resume_pending_objective_or_ask_what_to_work_on",
        }
        for stage, action in expected.items():
            self.assertEqual(resume_user_action(stage), action)

    def test_waiting_user_requires_and_preserves_exact_pending_instruction(self):
        self.assertEqual(
            resume_user_action("WAITING_USER", pending_user_input="reply done after the requested screenshots"),
            "reply done after the requested screenshots",
        )
        with self.assertRaises(ValueError):
            resume_user_action("WAITING_USER")

    def test_infrastructure_only_states_are_never_accepted_as_terminal(self):
        for terminal in INFRASTRUCTURE_ONLY_TERMINALS:
            self.assertFalse(terminal_is_user_visible_action([terminal]), terminal)

    def test_only_recognized_user_actions_are_valid_terminals(self):
        from onboarding_flow import ONBOARDING_STAGE_ACTIONS
        for terminal in (None, False, 0, [], {}, "", " ", "READY", "unknown_action",
                         "persist_identity_pending", "existing_account_discovery",
                         "bind_session_state_nondestructively"):
            with self.subTest(terminal=terminal):
                self.assertFalse(terminal_is_user_visible_action([terminal]))
        self.assertFalse(terminal_is_user_visible_action([]))
        for terminal in ONBOARDING_STAGE_ACTIONS.values():
            self.assertTrue(terminal_is_user_visible_action([terminal]))

    def test_all_storage_paths_require_complete_user_handoff(self):
        writable = ProviderCapabilities(read=True, list=True, write=True, create=True)
        unavailable = ProviderCapabilities(read=True, list=True, write=False, create=False)
        for capabilities, verified, discovery, upgrade in (
            (unavailable, False, None, False),
            (writable, False, "VERIFIED_NEW", False),
            (writable, True, None, False),
            (writable, True, "VERIFIED_NEW", False),
            (writable, True, "EXISTING", False),
            (writable, True, "VERIFIED_NEW", True),
            (writable, True, "EXISTING", True),
        ):
            with self.subTest(verified=verified, discovery=discovery, upgrade=upgrade):
                steps = storage_authorization_return_steps(
                    capabilities, workspace_verified=verified, discovery=discovery,
                    later_persistence_upgrade=upgrade)
                self.assertTrue(terminal_is_user_visible_action(steps))
                for end in range(len(steps)):
                    self.assertFalse(terminal_is_user_visible_action(steps[:end]), steps[:end])

    def test_waiting_user_rejects_blank_or_nontext_input(self):
        for invalid in (None, "", " \t\n", True, 42, ["reply done"]):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                resume_user_action("WAITING_USER", pending_user_input=invalid)
        instruction = "  reply done after the requested screenshots  "
        self.assertEqual(resume_user_action("WAITING_USER", pending_user_input=instruction), instruction)

    def test_production_continuity_and_onboarding_modules_split_without_losing_guards(self):
        continuity = (ROOT / "engine/modules/core/flow-continuity.txt").read_text(encoding="utf-8")
        onboarding = (ROOT / "engine/modules/flows/onboarding.txt").read_text(encoding="utf-8")
        for token in (
            "NO-DEAD-AIR INVARIANT",
            "INTERRUPTION / RELOAD HANDOFF",
            "EXISTING USER CONTINUITY",
            "FAILURE CONTINUITY",
            "WAITING_USER",
        ):
            self.assertIn(token, continuity)
        for token in (
            "STORAGE AUTHORIZATION RETURN",
            "DURABLE ONBOARDING STAGES / RECOVERY",
            "IDENTITY_PENDING",
            "BASELINE_PENDING",
            "FIRST_EVIDENCE_PENDING",
            "WAITING_USER",
            "Never return only `recheck_storage_capabilities`",
        ):
            self.assertIn(token, onboarding)

    def test_durable_stage_actions_have_one_phase_owner(self):
        continuity = (ROOT / "engine/modules/core/flow-continuity.txt").read_text(encoding="utf-8")
        onboarding = (ROOT / "engine/modules/flows/onboarding.txt").read_text(encoding="utf-8")
        full = (ROOT / "engine/BOOTSTRAP_FULL.txt").read_text(encoding="utf-8")
        handoff = continuity.split("\nINTERRUPTION / RELOAD HANDOFF\n", 1)[1].split("\nEXISTING USER CONTINUITY\n", 1)[0]
        self.assertIn("onboarding_resume", handoff)
        self.assertIn("flow.onboarding DURABLE ONBOARDING STAGES / RECOVERY", handoff)
        stage = "DURABLE ONBOARDING STAGES / RECOVERY\n" + onboarding.split("\nDURABLE ONBOARDING STAGES / RECOVERY\n", 1)[1].split("\nEXISTING USER LANDING\n", 1)[0].strip()
        self.assertEqual(full.count(stage), 1)
        self.assertNotIn("GUIDED NEW-USER FLOW", full)
        for state, action in (
            ("IDENTITY_PENDING", "(verified new after explicit persistence choice/verification): screenname/commander name, server, alliance, optional nickname/private UID"),
            ("BASELINE_PENDING", "(verified registration): HQ, primary/default squad or squad of interest, goals"),
            ("FIRST_EVIDENCE_PENDING", "(verified baseline): main squad overview or highest-value first evidence"),
            ("WAITING_USER", ": restate exact pending input"),
            ("RUNNING", "(validated first evidence): resume objective or recognizable account landing + next question"),
        ):
            with self.subTest(state=state):
                self.assertNotIn(state, handoff)
                separator = "" if action.startswith(":") else " "
                self.assertIn("- " + state + separator + action, stage)
        for clause in ("Persist/verify durable stages", "Reload: verify artifacts; resume first incomplete", "Validate identity", "immutable account_id", "isolated namespace", "active_account_id", "DURABILITY-FIRST DIRECT EVIDENCE", "WAITING_USER / DONE BOUNDARY", "Checkpoint before authorization wait/interruptible capture", "never replay verified creation/writes or close a batch on context loss"):
            self.assertIn(clause, stage)

    def test_persistence_choices_and_reoffer_are_exact_unique_projections(self):
        owner = (ROOT / "engine/modules/flows/onboarding.txt").read_text(encoding="utf-8")
        full = (ROOT / "engine/BOOTSTRAP_FULL.txt").read_text(encoding="utf-8")
        for heading, end in (
            ("FIRST-RUN PERSISTENCE GATE", "POST-PERSISTENCE / SESSION-ONLY HANDOFF"),
            ("BENEFIT-TRIGGERED PERSISTENCE UPGRADE", "FAILURE / SAFETY"),
        ):
            with self.subTest(section=heading):
                exact = owner.split("\n" + heading + "\n", 1)[1].split("\n" + end + "\n", 1)[0].rstrip()
                section = heading + "\n" + exact
                self.assertEqual(owner.splitlines().count(heading), 1)
                self.assertEqual(full.splitlines().count(heading), 1)
                self.assertEqual(full.count(section), 1)

    def test_each_runtime_mode_preserves_persistence_choice_and_reminder_controls(self):
        owner = (ROOT / "engine/modules/flows/onboarding.txt").read_text(encoding="utf-8")
        full = (ROOT / "engine/BOOTSTRAP_FULL.txt").read_text(encoding="utf-8")
        for mode, body in (("modular", owner), ("standalone", full)):
            with self.subTest(mode=mode):
                gate = body.split("\nFIRST-RUN PERSISTENCE GATE\n", 1)[1].split("\n\n", 1)[0]
                for token in ("SESSION_ONLY", "continue immediately to identity", "Explicit selection even if only one provider (versus session-only)", "never silently choose Google Drive", "After selection reassure, authorize and verify writable LWAI workspace before identity"):
                    self.assertIn(token, gate)
                reminder = body.split("\nBENEFIT-TRIGGERED PERSISTENCE UPGRADE\n", 1)[1].split("\n\n", 1)[0]
                for token in ("concrete durability benefit", "not startup/timer nags or trivial updates", "continued session-only", "Once per runtime maximum", "at least 7 days", "reliable cross-session metadata and clock", "no claim of preserved cooldown", "`not now` suppresses this runtime", "`don't ask again` or equivalent suppresses future reminders until explicit reopening", "re-detect capabilities", "explicit provider choice", "nondestructive session-state binding"):
                    self.assertIn(token, reminder)


    def test_consumer_first_run_language_and_exact_compiled_projection(self):
        guidance = (ROOT / "engine/modules/core/guidance.txt").read_text(encoding="utf-8")
        onboarding = (ROOT / "engine/modules/flows/onboarding.txt").read_text(encoding="utf-8")
        full = (ROOT / "engine/BOOTSTRAP_FULL.txt").read_text(encoding="utf-8")
        for owner, heading, end, tokens in (
            (guidance, "USER-FACING LANGUAGE", "OMEGA RECOMMENDATION SUMMARY", (
                "one next-step question", "No setup report", "assumed objective",
                "No success claim on failed retrieval", "Ask `New to Last War AI?` (not game)",
                "Verified new -> FIRST-RUN PERSISTENCE GATE before identity/HQ",
                "verified existing -> resume", "Disclose material retrieval",
            )),
            (onboarding, "FIRST-RUN PERSISTENCE GATE", "POST-PERSISTENCE / SESSION-ONLY HANDOFF", (
                "if available", "Reply yes or no", "No unsupported provider promises",
                "available/installable plausibly writable candidates", "explicit session-only", "never invent one",
                "After selection reassure, authorize and verify writable LWAI workspace before identity",
            )),
        ):
            with self.subTest(section=heading):
                section = heading + "\n" + owner.split("\n" + heading + "\n", 1)[1].split("\n" + end + "\n", 1)[0].rstrip()
                self.assertEqual(full.count(section), 1)
                for token in tokens:
                    self.assertIn(token, section)


if __name__ == "__main__":
    unittest.main()
