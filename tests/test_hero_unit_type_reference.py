"""Source/compiled reference and routing checks; not observed model behavior."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OWNER = "domain.gear-heroes-skills-ew"
COMBAT = "domain.combat-meta-battlefield"
START = "HERO UNIT TYPE REFERENCE"
END = "GEAR / UPGRADE ORE"

# Observed publisher index (2026-12-22), including the five separately listed
# UR promotions. This is an independent ordered fixture, not runtime policy.
# Name, rarity, troop type. No assertion of availability on any account.
WIKI = (
    ("Murphy", "UR", "Tank"), ("Williams", "UR", "Tank"),
    ("Marshall", "UR", "Tank"), ("Kimberly", "UR", "Tank"),
    ("Stetmann", "UR", "Tank"), ("McGregor", "UR", "Missile"),
    ("Fiona", "UR", "Missile"), ("Swift", "UR", "Missile"),
    ("Tesla", "UR", "Missile"), ("DVA", "UR", "Aircraft"),
    ("Schuyler", "UR", "Aircraft"), ("Carlie", "UR", "Aircraft"),
    ("Morrison", "UR", "Aircraft"), ("Lucius", "UR", "Aircraft"),
    ("Adam", "UR", "Missile"), ("Mason", "UR", "Tank"),
    ("Violet", "UR", "Tank"), ("Scarlett", "UR", "Tank"),
    ("Sarah", "UR", "Aircraft"), ("Venom", "UR", "Missile"),
    ("Scarlett", "SSR", "Tank"), ("Elsa", "SSR", "Missile"),
    ("Farhad", "SSR", "Tank"), ("Richard", "SSR", "Tank"),
    ("Mason", "SSR", "Tank"), ("Violet", "SSR", "Tank"),
    ("Braz", "SSR", "Missile"), ("Cage", "SSR", "Aircraft"),
    ("Maxwell", "SSR", "Aircraft"), ("Venom", "SSR", "Missile"),
    ("Sarah", "SSR", "Aircraft"), ("Monica", "SSR", "Tank"),
    ("Loki", "SR", "Tank"), ("Kane", "SR", "Missile"),
    ("Ambolt", "SR", "Aircraft"), ("Gump", "SR", "Tank"),
)


def section(body):
    return body.split("\n" + START + "\n", 1)[1].split("\n" + END + "\n", 1)[0].strip()


def parse_reference(body):
    """Parse only the three labeled rows; reject ambiguous duplicate identities."""
    rows = re.findall(r"^(Tank|Aircraft|Missile): (.+)\.$", body, re.M)
    if len(rows) != 3 or len({kind for kind, _ in rows}) != 3:
        raise ValueError("expected one row for each troop type")
    result = {}
    for kind, names in rows:
        for name in names.split(", "):
            key = name.casefold()
            if key in result:
                raise ValueError("duplicate hero identity")
            result[key] = kind
    return result


class HeroUnitTypeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (ROOT / "engine/modules/domains/gear-heroes-skills-ew.txt").read_text()
        cls.full = (ROOT / "engine/BOOTSTRAP_FULL.txt").read_text()
        cls.combat = (ROOT / "engine/modules/domains/combat-meta-battlefield.txt").read_text()
        cls.ref = section(cls.source)
        cls.roster = parse_reference(cls.ref)
        cls.manifest = json.loads((ROOT / "engine/MANIFEST.json").read_text())

    def test_hero_type_roster_and_promotions(self):
        self.assertEqual(len(WIKI), 36)
        self.assertEqual(len({(h, r) for h, r, _ in WIKI}), 36)
        expected = {}
        for hero, rarity, kind in WIKI:
            self.assertEqual(expected.setdefault(hero.casefold(), kind), kind)
            with self.subTest(hero=hero, rarity=rarity):
                self.assertEqual(self.roster.get(hero.casefold()), kind)
        self.assertEqual(self.roster, expected)
        self.assertEqual(len(expected), 31)
        self.assertEqual({k: list(expected.values()).count(k) for k in ("Tank", "Aircraft", "Missile")},
                         {"Tank": 13, "Aircraft": 9, "Missile": 9})

    def test_defense_role_and_mixed_lineup_do_not_define_type(self):
        self.assertEqual([self.roster[h.casefold()] for h in ("Murphy", "Adam", "Carlie")],
                         ["Tank", "Missile", "Aircraft"])
        hybrid = ("Murphy", "Adam", "Kimberly", "Marshall", "Stetmann")
        self.assertEqual(sum(self.roster[h.casefold()] == "Tank" for h in hybrid), 4)
        self.assertEqual(sum(self.roster[h.casefold()] == "Missile" for h in hybrid), 1)
        self.assertIsNone(self.roster.get("unknown hero"))
        self.assertIn("independent of role", self.ref)
        self.assertIn("mixed squad never changes a hero’s type", self.combat)
        self.assertIn("rather than guessing", self.ref)
        self.assertIn("never silently rewrite LOCAL STATE", self.ref)

    def test_wrong_assignment_and_duplicates_are_detectable(self):
        wrong = self.ref.replace("Tank: Farhad", "Tank: Adam, Farhad").replace("Missile: Adam, ", "Missile: ")
        self.assertNotEqual(parse_reference(wrong), self.roster)
        duplicate = self.ref.replace("Tank: Farhad", "Tank: Adam, Farhad")
        with self.assertRaises(ValueError):
            parse_reference(duplicate)

    def test_reviewed_skill_and_timing_scope_survives_compaction(self):
        for body in (self.source,self.full):
            skill=body.split("\nSKILL MEDALS\n",1)[1].split("\n\n",1)[0]
            timing=body.split("\nEVENT-TIMING HANDOFF\n",1)[1].split("\n\n",1)[0]
            self.assertIn("Give one target, stop point and next target",skill)
            inventory=body.split("\nPHYSICAL GEAR INVENTORY / CARDINALITY\n",1)[1].split("\n\n",1)[0]
            self.assertIn("Count assignments before multi-hero/preset plans", inventory)
            self.assertIn("never allocate more copies than verified available", inventory)
            for item in ("Ore","Skill Medals","Hero Shards/stars","Hero EXP","recruitment tickets","eligible EW shards","other timing","RESOURCE TIMING DEFAULTS","URGENCY OVERRIDE"):
                self.assertIn(item,timing)

    def test_owner_compiled_projection_and_activation(self):
        self.assertEqual(self.source.count("\n" + START + "\n"), 1)
        self.assertEqual(self.full.count("\n" + START + "\n"), 1)
        self.assertEqual(section(self.full), self.ref)
        self.assertIn("Resolve named heroes via HERO UNIT TYPE REFERENCE", self.full)
        entries = {m["module_id"]: m for m in self.manifest["modules"]}
        self.assertTrue({"hero type", "hero roster"} <= set(entries[OWNER]["activation"]["intents"]))
        self.assertIn(OWNER, entries[COMBAT]["dependencies"])
        self.assertIn("https://wiki.lastwar.com/en/directory?catalog=-2", self.ref)


if __name__ == "__main__":
    unittest.main()
