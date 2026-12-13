import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


class RecommendationPreflightContractTests(unittest.TestCase):
    def test_confirmed_defects_are_auto_captured_without_second_user_instruction(self):
        governance = read("engine/modules/core/recommendation-governance.txt")
        operating = read("engine/modules/core/operating.txt")
        for token in [
            "AUTO DEFECT CAPTURE",
            "without waiting for another instruction",
            "Account-specific corrections belong in LOCAL account state/Corrections",
            "reusable/generalizable failures belong in the public engine",
        ]:
            self.assertIn(token, governance)
        for token in [
            "Apply core.recommendation-governance AUTO DEFECT CAPTURE for confirmed correctness failures.",
            "add recurring regression traps to Corrections",
        ]:
            self.assertIn(token, operating)

    def test_tech_tree_terminal_topology_is_direct_evidence(self):
        research = read("engine/modules/domains/research-drone-progression.txt")
        for token in [
            "TECH-TREE TOPOLOGY EVIDENCE",
            "visible connector lines",
            "no outgoing connector",
            "terminal/bottom boundary",
            "Never invent downstream unlocks beyond a visibly terminal node",
            "cropped or structural continuation is ambiguous",
        ]:
            self.assertIn(token, research)

    def test_standalone_fallback_has_auto_defect_and_topology_parity(self):
        full = read("engine/BOOTSTRAP_FULL.txt")
        for token in [
            "AUTO DEFECT CAPTURE",
            "without waiting for another instruction",
            "TECH-TREE TOPOLOGY EVIDENCE",
            "Never invent downstream unlocks beyond a visibly terminal node",
        ]:
            self.assertIn(token, full)

    def test_core_requires_proactive_consequential_recommendation_preflight(self):
        core = read("engine/modules/core/operating.txt")
        for token in [
            "CONSEQUENTIAL RECOMMENDATION PREFLIGHT",
            "Apply core.recommendation-governance CANONICAL DECISION PIPELINE, PROACTIVE CERTAINTY, NO FALSE WINNER and CHALLENGE SEMANTICS",
            "core.state-freshness CANONICAL READ PREFLIGHT and RECOMMENDATION PREFLIGHT / CONFLICT QUARANTINE",
        ]:
            self.assertIn(token, core)
        state = read("engine/modules/core/state-freshness.txt")
        for token in ("Only newer valid high-confidence direct evidence", "quarantine the affected recommendation", "invalidate recommendations derived from the superseded value"):
            self.assertIn(token, state)
        owner = read("engine/modules/core/recommendation-governance.txt")
        for token in ("Preflight is proactive", "The user is never required to ask `are you sure?`", "The prior answer is never evidence for itself", "active-account identity", "costs/resources"):
            self.assertIn(token, owner)

    def test_goal_first_contract_controls_every_recommendation(self):
        core = read("engine/modules/core/recommendation-governance.txt")
        for token in [
            "GOVERNING OBJECTIVE",
            "Every recommendation MUST be ranked against the user's governing explicit objective",
            "Never silently replace the user's objective",
            "ask the smallest goal/priority question required before ranking",
            "present that bounded selection",
            "best-supported action for this account, at this time, for the user's stated objective",
        ]:
            self.assertIn(token, core)

    def test_material_unknown_blocks_false_single_winner(self):
        core = read("engine/modules/core/recommendation-governance.txt")
        self.assertIn("requesting only the smallest current fact or screen capable of resolving it", core)
        self.assertIn("Never use a low-confidence single recommendation where a material unknown could reasonably reverse it", core)
        self.assertIn("The user is never required to ask `are you sure?`", core)

    def test_state_freshness_is_proactive_and_goal_relative(self):
        state = read("engine/modules/core/state-freshness.txt")
        for token in [
            "Recommendation preflight is mandatory before the recommendation is emitted",
            "proactively rather than waiting for the user to challenge the answer",
            "apply PROACTIVE CERTAINTY, NO FALSE WINNER and CHALLENGE SEMANTICS",
            "GOAL RELEVANCE",
            "Do not silently optimize for displayed power, generic progression, event score, PvP, PvE",
        ]:
            self.assertIn(token, state)

    def test_gear_spend_preflight_blocks_stale_breakpoint_advice(self):
        gear = read("engine/modules/domains/gear-heroes-skills-ew.txt")
        for token in [
            "GEAR SPEND / ASSIGNMENT PREFLIGHT",
            "current spendable resource balance",
            "OBSERVATION ADMISSION",
            "Verified canonical current-holder data outranks inferred ownership from preset context",
            "Never recommend upgrading a piece already at or beyond the proposed breakpoint",
            "Upgrade Ore and other spendable balances are VOLATILE",
        ]:
            self.assertIn(token, gear)
        state = read("engine/modules/core/state-freshness.txt")
        operating = read("engine/modules/core/operating.txt")
        self.assertIn("SOURCE ADVICE FUSION — ACCOUNT EVIDENCE FIREWALL", state)
        self.assertIn("supported unambiguous direct user/game provenance", state)
        self.assertIn("Recommendations and calculations are not account evidence", operating)

    def test_irreversible_transaction_requires_exact_next_step_evidence(self):
        governance = read("engine/modules/core/recommendation-governance.txt")
        for token in [
            "IRREVERSIBLE TRANSACTION-EVIDENCE GATE",
            "summary-state evidence is not automatically sufficient to authorize the next click",
            "actual executable transaction",
            "exact next-step resource requirements",
            "opening choice chests",
            "smallest resolving transaction/confirmation screen",
            "planning rather than permission to execute an unverified step",
        ]:
            self.assertIn(token, governance)

    def test_gear_summary_icon_cannot_authorize_hidden_promotion_step(self):
        gear = read("engine/modules/domains/gear-heroes-skills-ew.txt")
        for token in [
            "GEAR TRANSACTION-STEP EVIDENCE GATE",
            "do not prove the internal promotion segment or exact next-step cost",
            "current Promote/Upgrade screen",
            "current promotion sub-stage/segment",
            "exact Upgrade Ore cost",
            "regular blueprint requirement",
            "Mythic blueprint requirement",
            "Do not infer that a visible 4-star item is one click from Mythic",
            "exact current-step shortfall and chest/conversion value are verified",
        ]:
            self.assertIn(token, gear)

    def test_standalone_fallback_has_transaction_evidence_parity(self):
        full = read("engine/BOOTSTRAP_FULL.txt")
        for token in [
            "IRREVERSIBLE TRANSACTION-EVIDENCE GATE",
            "GEAR TRANSACTION-STEP EVIDENCE GATE",
            "current Promote/Upgrade screen",
            "Do not infer that a visible 4-star item is one click from Mythic",
        ]:
            self.assertIn(token, full)

    def test_gear_spend_preflight_reconciles_current_preset_and_shared_pool(self):
        for path in ("engine/modules/domains/gear-heroes-skills-ew.txt", "engine/BOOTSTRAP_FULL.txt"):
            gear = read(path)
            for token in ("PRESET / SHARED-POOL RECONCILIATION", "Reconcile objective-relevant presets against shared pool before consequential spend", "Keep default/specialist state separate", "specialist moves do not overwrite default", "Never merge into fictional hero-owned gear", "Material identity/holder/preset ambiguity -> NO FALSE WINNER", "smallest resolving evidence"):
                self.assertIn(token, gear)

    def test_transferable_piece_identity_is_distinct_from_current_holder_and_preset_use(self):
        for path in ("engine/modules/domains/gear-heroes-skills-ew.txt", "engine/BOOTSTRAP_FULL.txt"):
            gear = read(path)
            for token in ("PHYSICAL PIECE IDENTITY / HOLDER ATTRIBUTION", "Separate physical identity, verified holder, preset use and proposed move", "Name verified holder", "Never relabel from preset use", "proposed moves are future actions, not current assignments"):
                self.assertIn(token, gear)
        self.assertIn("Verified canonical current-holder data outranks inferred ownership from preset context", read("engine/modules/domains/gear-heroes-skills-ew.txt"))

    def test_current_holder_conflict_prefers_newer_verified_holder_without_erasing_preset_history(self):
        for path in ("engine/modules/domains/gear-heroes-skills-ew.txt", "engine/BOOTSTRAP_FULL.txt"):
            gear = read(path)
            self.assertIn("newer verified holder evidence controls current attribution", gear)
            self.assertIn("older preset observations remain historical", gear)
            self.assertIn("Material identity/holder/preset ambiguity -> NO FALSE WINNER", gear)

    def test_private_state_does_not_leak_into_contract(self):
        public = "\n".join([
            read("engine/modules/core/operating.txt"),
            read("engine/modules/core/state-freshness.txt"),
            read("engine/modules/domains/gear-heroes-skills-ew.txt"),
            read("engine/BOOTSTRAP_FULL.txt"),
        ])
        for forbidden in ["134.1k", "Stetmann Armor", "Kimberly Armor", "CP-20260909-GEAR01"]:
            self.assertNotIn(forbidden, public)


if __name__ == "__main__":
    unittest.main()
