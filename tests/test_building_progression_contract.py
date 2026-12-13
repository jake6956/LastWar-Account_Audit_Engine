import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")

class BuildingProgressionContractTests(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads(read("engine/MANIFEST.json"))
        self.buildings = read("engine/modules/domains/building-progression.txt")
        self.full = read("engine/BOOTSTRAP_FULL.txt")

    def test_building_module_is_reachable(self):
        by_id = {m["module_id"]: m for m in self.manifest["modules"]}
        self.assertIn("domain.building-progression", by_id)
        mod = by_id["domain.building-progression"]
        self.assertFalse(mod["required"])
        for intent in ("building", "headquarters", "hq upgrade", "barracks", "wall", "tech center"):
            self.assertIn(intent, mod["activation"]["intents"])

    def test_prerequisite_value_beats_lowest_level_cleanup(self):
        lower = (self.buildings + "\n" + self.full).lower()
        self.assertIn("prerequisite", lower)
        self.assertIn("do not recommend equalizing buildings", lower)
        self.assertIn("do not consume weeks of builder time", lower)
        self.assertIn("immediate hq", lower)

    def test_building_levels_and_timers_use_different_freshness(self):
        combined = self.buildings + "\n" + self.full
        self.assertIn("MONOTONIC", combined)
        self.assertIn("VOLATILE", combined)
        self.assertIn("expected_completion", combined)

    def test_mixed_barracks_and_event_timing_are_guarded(self):
        lower = (self.buildings + "\n" + self.full).lower()
        self.assertIn("mixed barracks levels", lower)
        self.assertIn("day 2", lower)
        self.assertIn("day 5", lower)
        self.assertIn("do not idle builders", lower)

    def test_builder_hold_and_runway_are_explicit_in_both_paths(self):
        module_section = self.buildings.split("\nPRIORITY ORDER\n", 1)[1].split("\nFUTURE-CHAIN PLANNING\n", 1)[0]
        compiled_section = self.full.split("\nBUILDING PROGRESSION\n", 1)[1].split("\nDRONE / COMPONENTS / CHIPS\n", 1)[0]
        for body in (module_section, compiled_section):
            for token in ("not a fixed ranking", "governing objective", "reserv", "near-term hq gate"):
                self.assertIn(token, body.lower())
        self.assertIn("does not delay the current hq unlock", module_section.lower())
        self.assertIn("does not delay the current hq unlock", compiled_section.lower())
        self.assertEqual("BUILDING PROGRESSION\n" + compiled_section.rstrip(),
                         "BUILDING PROGRESSION\n" + self.buildings.split("\nBUILDING PROGRESSION\n", 1)[1].split("\nEND BUILDING PROGRESSION", 1)[0].rstrip())

    def test_builder_timing_can_change_comparison(self):
        from test_decision_comparison import compare
        candidates = ("build_now", "reserve")
        # One free builder; no speedups; earliest current HQ start is the objective.
        def ranks(gate_hours, optional_hours):
            return {"build_now": -max(gate_hours, optional_hours), "reserve": -gate_hours}
        flags = dict(coverage_verified=True, objective_resolved=True)
        self.assertEqual(compare(candidates, [ranks(1, 48)], **flags), ("WINNER", ("reserve",), False))
        self.assertEqual(compare(candidates, [ranks(60, 48)], **flags), ("ALTERNATIVES", candidates, False))
        self.assertEqual(compare(candidates, [ranks(1, 48), ranks(60, 48)], **flags), ("ALTERNATIVES", candidates, False))
        self.assertEqual(compare(candidates, [ranks(1, 48)], coverage_verified=False,
                                 objective_resolved=True), ("EVIDENCE_REQUIRED", (), False))

if __name__ == "__main__":
    unittest.main()
