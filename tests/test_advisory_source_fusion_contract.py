"""Public advisory sources improve LWAI recommendations; never mutate user observations."""
import json
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
def read(p):return (ROOT/p).read_text(encoding="utf-8")
def obj(p):return json.loads(read(p))
class AdvisoryFusionTests(unittest.TestCase):
    def test_public_registry_is_advisory_not_account_database(self):
        reg=obj("gold-assets/sources/registry.json");a=reg["advisory_policy"]
        self.assertIs(a["external_sources_may_update_account_state"],False)
        self.assertIs(reg["default_policy"]["no_external_account_write"],True)
        self.assertTrue(reg["default_policy"]["recommendation_requires_material_source_synthesis"])
        self.assertIn("No player inventory",a["publication"])
        self.assertFalse(reg["account_state_included"])
    def test_official_and_anecdotal_evidence_have_distinct_roles(self):
        a=obj("gold-assets/sources/registry.json")["advisory_policy"]
        self.assertIn("highest weight",a["official_mechanics"])
        self.assertIn("tactical hypotheses",a["community_strategy"])
        self.assertIn("referee and interpreter",a["synthesis"])
        self.assertIn("without silent account mutation",a["conflict_policy"])
    def test_mandatory_core_and_compiled_share_two_lane_contract(self):
        core=read("engine/modules/core/operating.txt")
        gov=read("engine/modules/core/recommendation-governance.txt")
        compact=read("engine/standalone/02-governance-preferences.txt")
        full=read("engine/BOOTSTRAP_FULL.txt")
        self.assertIn("SOURCE ADVICE FUSION — ACCOUNT EVIDENCE FIREWALL",core)
        section=gov.split("\nDISCOVERY / ADAPTIVE COMPARISON\n",1)[1].split("\nPROACTIVE CERTAINTY\n",1)[0].rstrip()
        self.assertNotIn("SYNTHESIZE ALL RELEVANT AVAILABLE EVIDENCE",core)
        self.assertEqual(full.count("DISCOVERY / ADAPTIVE COMPARISON\n"+section),1)
        self.assertEqual(full.count("SYNTHESIZE ALL RELEVANT AVAILABLE EVIDENCE"),1)
        for clause in ("SYNTHESIZE ALL RELEVANT AVAILABLE EVIDENCE before every material strategic recommendation",
                       "governing goal, verified account, official mechanics, maintained research",
                       "community tests/anecdotes, account outcomes, costs/opportunity costs and confounders",
                       "EVIDENCE HIERARCHY and admission", "Seek contrary evidence",
                       "arbitrate quality/applicability/outcomes, not votes", "review material categories, not every page",
                       "Anecdotes suggest hypotheses/tests", "single outcome does not establish causation (including arena)",
                       "dispatch newly relevant capabilities", "mechanics, evidence, constraints or outcomes change premises",
                       "existing private state when authorized", "never universalize local results", "NO FALSE WINNER"):
            self.assertIn(clause,section)
        self.assertIn("Apply DISCOVERY / ADAPTIVE COMPARISON for synthesis",gov)
        self.assertIn("Apply core.operating EVIDENCE JURISDICTION, SOURCE ADVICE FUSION and VALIDATION DUTY",gov)
        self.assertIn("@source-section core.operating | GLOBAL EPISTEMIC INTEGRITY CONTRACT | STATE TRANSACTION",compact)
        self.assertIn("can NEVER write, overwrite, fill in as observed, silently correct or replace player facts",core)
        self.assertIn("can NEVER write, overwrite, fill in as observed, silently correct or replace player facts",full)
    def test_release_preserves_account_data(self):
        self.assertIn("G-013 Advisory research cannot overwrite account evidence",read("contracts/recommendation-governance.md"))
        self.assertIn("G-014 Synthesize sources before recommendations",read("contracts/recommendation-governance.md"))
        self.assertIn("Absolute data firewall",read("contracts/approved-public-sources.md"))
        # Preserve historic governance release evidence without pinning the
        # mutable latest Production migration type to the old .56 release.
        historical=obj("releases/2026-12-09.56.json")
        self.assertEqual(historical["migration"]["type"],"engine_only_governance_integrity_ci_hardening_v1")
        self.assertEqual(historical["migration"]["from"],"2026-12-09.55")
        latest=obj("releases/LATEST.json")
        policy_history=obj("releases/2026-12-09.57.json")
        self.assertEqual(policy_history["migration"]["from"], "2026-12-09.56")
        status_history=obj("releases/2026-12-09.58.json")
        self.assertEqual(status_history["migration"]["from"], "2026-12-09.57")
        matching=[edge for edge in obj("releases/MIGRATIONS.json")["edges"]
                  if edge["from"] == latest["migration"]["from"] and edge["to"] == latest["engine_version"]]
        self.assertEqual(len(matching), 1)
        self.assertEqual(matching[0]["local_state_action"], "preserve")
        self.assertEqual(latest["migration"]["local_state_action"],"preserve")
        self.assertFalse(latest["migration"]["requires_account_rewrite"])
        self.assertFalse(latest["migration"]["requires_user_reonboarding"])
if __name__=="__main__":unittest.main()
