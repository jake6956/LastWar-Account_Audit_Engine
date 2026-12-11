import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


class FormationSourceInterpretationTests(unittest.TestCase):
    def test_exact_owner_projection_and_evidence_boundary(self):
        owner = (ROOT / "engine/modules/domains/combat-meta-battlefield.txt").read_text()
        full = (ROOT / "engine/BOOTSTRAP_FULL.txt").read_text()
        section = owner.split("\nFORMATIONS\n", 1)[1].split("\nEMPIRICAL BATTLE LOOP\n", 1)[0].rstrip()
        self.assertEqual(full.count("FORMATIONS\n" + section), 1)
        for clause in ("back-center landmarks", "independently in each row", "mirrored screen-left/right", "Cross-check each visible identity/slot", "all five for a complete lineup", "Quarantine unresolved positions", "retain eligible nonpositional facts", "invalidate dependent advice"):
            self.assertIn(clause, section)
        admission = full.split("\nOBSERVATION ADMISSION\n", 1)[1].split("\nCANONICAL READ PREFLIGHT", 1)[0]
        for clause in ("Resolve field meaning, units and coordinates", "manifest dispatch for relevant domains even for incidental facts", "Readback verifies persistence, not extraction accuracy", "retain other eligible facts"):
            self.assertIn(clause, admission)

    def test_paired_fixture_geometry_preserves_identity_while_mirroring(self):
        # Fixture integrity, not a vision-model test.
        ns = {"s": "http://www.w3.org/2000/svg"}
        def positions(name):
            root = ET.parse(ROOT / "tests/fixtures" / name).getroot()
            return {t.text: (int(t.get("x")), int(t.get("y"))) for t in root.findall(".//s:text", ns) if t.text in "ABCDE" and len(t.text) == 1}
        normal = positions("formation-normal.svg")
        mirror = positions("formation-mirrored.svg")
        self.assertEqual(set(normal), set("ABCDE"))
        self.assertEqual(set(mirror), set(normal))
        self.assertEqual(mirror, {key: (440-x, y) for key, (x, y) in normal.items()})
        self.assertLess(max(normal[k][1] for k in "AB"), min(normal[k][1] for k in "CDE"))
        self.assertLess(normal["C"][0], normal["D"][0]); self.assertLess(normal["D"][0], normal["E"][0])
        self.assertGreater(mirror["C"][0], mirror["D"][0]); self.assertGreater(mirror["D"][0], mirror["E"][0])


if __name__ == "__main__":
    unittest.main()
