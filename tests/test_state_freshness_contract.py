import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")

class StateFreshnessContractTests(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads(read("engine/MANIFEST.json"))
        self.fresh = read("engine/modules/core/state-freshness.txt")
        self.research = read("engine/modules/domains/research-drone-progression.txt")
        self.full = read("engine/BOOTSTRAP_FULL.txt")

    def test_freshness_module_is_mandatory(self):
        by_id = {m["module_id"]: m for m in self.manifest["modules"]}
        self.assertIn("core.state-freshness", by_id)
        self.assertTrue(by_id["core.state-freshness"]["required"])
        self.assertEqual(by_id["core.state-freshness"]["load_class"], "mandatory_core")

    def test_state_classes_are_distinct(self):
        for token in ("INVARIANT / CORRECTION", "MONOTONIC", "VOLATILE"):
            self.assertIn(token, self.fresh)
        self.assertIn("minimum-known state", self.fresh)

    def test_state_class_and_metadata_have_one_exact_projection(self):
        section = "STATE CLASSES\n" + self.fresh.split("\nSTATE CLASSES\n", 1)[1].split("\nOBSERVATION ADMISSION\n", 1)[0].strip()
        self.assertEqual(self.full.count(section), 1)
        self.assertNotIn("\nSTATE FRESHNESS / MINIMUM-EVIDENCE REFRESH\n", self.full)
        for clause in ("INVARIANT / CORRECTION", "MONOTONIC", "VOLATILE", "minimum-known state", "task relevance never filters durable ingestion", "observed_at or last_confirmed_at", "directly calculable from supported inputs"):
            self.assertIn(clause, section)
        self.assertIn("core.state-freshness STATE CLASSES, OBSERVATION METADATA", read("engine/modules/core/persistence.txt"))

    def test_queue_identity_and_timer_are_separate(self):
        section = "QUEUE / TIMER RULE\n" + self.fresh.split("\nQUEUE / TIMER RULE\n", 1)[1].split("\nSTORE / EVENT RULE\n", 1)[0].strip()
        self.assertEqual(self.full.count(section), 1)
        self.assertIn("apply core.state-freshness QUEUE / TIMER RULE", self.research)
        for token in ("queue_identity and timer separately", "remaining_at_observation", "timer_freshness", "refresh only stale countdown/ETA", "refresh identity, not countdown", "Never invent an exact timestamp or ETA", "exact ETA unknown"):
            self.assertIn(token, section)

    def test_request_transparency_is_exact_owner_projection(self):
        section = "NO-REDUNDANT-CAPTURE UX\n" + self.fresh.split("\nNO-REDUNDANT-CAPTURE UX\n", 1)[1].split("\nPRIVACY / ACCOUNT ISOLATION\n", 1)[0].strip()
        self.assertEqual(self.full.count(section), 1)
        self.assertNotIn("\nMINIMUM-EVIDENCE REFRESH\n", self.fresh)
        self.assertNotIn("\nMINIMUM-EVIDENCE REFRESH\n", self.full)
        guidance = read("engine/modules/core/guidance.txt")
        self.assertIn("apply core.state-freshness NO-REDUNDANT-CAPTURE UX", guidance)
        self.assertIn("Apply NO-REDUNDANT-CAPTURE UX before capture", guidance)
        for text in ("freshness/completeness/scope/confidence", "reasonably confirmable identity/state", "do not manufacture a new countdown", "Do not ask for a new screenshot merely because time passed", "Attempt the scoped canonical read", "reuse sufficient verified facts", "missing, stale, contradictory or transaction-level unverified", "last observed date if known", "why it can change this decision", "smallest resolving evidence", "actual access limitation", "DURABILITY-FIRST DIRECT EVIDENCE"):
            self.assertIn(text, section)

    def test_no_redundant_refresh_and_no_fake_eta(self):
        lower = (self.fresh + "\n" + self.research + "\n" + self.full).lower()
        self.assertIn("do not ask for a new screenshot merely because time passed", lower)
        self.assertIn("smallest useful refresh", lower)
        self.assertIn("never invent an exact timestamp or eta", lower)
        self.assertIn("do not manufacture a new countdown", lower)

if __name__ == "__main__":
    unittest.main()
