import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")

class VsTimingContractTests(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads(read("engine/MANIFEST.json"))
        self.events = read("engine/modules/domains/events-vs-arms-race.txt")
        self.gear = read("engine/modules/domains/gear-heroes-skills-ew.txt")
        self.full = read("engine/BOOTSTRAP_FULL.txt")
        self.buildings = read("engine/modules/domains/building-progression.txt")
        self.progression_capsule = read("engine/standalone/05-progression-economy.txt")

    def test_vs_timing_module_is_registered_and_reachable(self):
        by_id = {m["module_id"]: m for m in self.manifest["modules"]}
        self.assertIn("domain.events-vs-arms-race", by_id)
        event = by_id["domain.events-vs-arms-race"]
        self.assertFalse(event["required"])
        self.assertEqual(event["load_class"], "domain_on_demand")
        for intent in ("alliance duel", "hero day", "arms race", "skill medals", "upgrade ore"):
            self.assertIn(intent, event["activation"]["intents"])
        self.assertIn("domain.events-vs-arms-race", by_id["domain.gear-heroes-skills-ew"]["dependencies"])

    def test_default_vp_pattern_and_live_panel_override(self):
        import re
        for body in (self.events, self.full):
            table = re.findall(r"^- Day ([1-6]) .+ — (\d+) VP\.$", body, re.M)
            self.assertEqual(table, [(str(i), str(v)) for i, v in enumerate((1, 2, 2, 2, 2, 4), 1)])
            self.assertEqual(sum(int(v) for _, v in table), 13)
            self.assertEqual([v for _, v in table[1:5]], ["2"] * 4)
            for token in ("1/2/2/2/2/4 totals 13", "7 wins if all VP awarded", "1/1/1/2/3/4 (12)",
                          "Current in-game event panels and direct screenshots outrank public guides", "not an immutable game constant",
                          "never assume either schedule universally or invent tie rules"):
                self.assertIn(token, body)
            for stale in ("highest-value noncombat VS day at 3 VP", "earlier 1-VP days", "current weighting is only 1 VP", "newer 1/1/1/2/3/4 pattern"):
                self.assertNotIn(stale, body)

    def test_hero_resources_default_to_day4(self):
        line = next(line for line in self.events.splitlines() if line.startswith("- Skill Medals,"))
        for resource in ("Skill Medals", "Hero Shards/stars", "Hero EXP", "recruitment tickets", "eligible Exclusive Weapon shards"):
            self.assertIn(resource, line)
        for clause in ("default Day 4 / Train Heroes", "when eligible", "waiting does not materially harm", "Hero EXP may score on Day 1"):
            self.assertIn(clause, line)
        self.assertIn(line, self.full)
        self.assertIn("Verify current eligibility before quoting points", self.events)
        self.assertIn("Verify current eligibility before quoting points", self.full)

    def test_timing_defaults_have_one_owner_and_exact_projection(self):
        defaults = self.events.split("\nRESOURCE TIMING DEFAULTS\n", 1)[1].split("\nURGENCY OVERRIDE\n", 1)[0].rstrip("\n")
        section = "RESOURCE TIMING DEFAULTS\n" + defaults
        self.assertEqual(self.full.count(section), 1)
        self.assertNotIn("@source-section", self.full)
        self.assertIn("@source-section domain.events-vs-arms-race | RESOURCE TIMING DEFAULTS | URGENCY OVERRIDE", read("engine/standalone/04-season-events.txt"))
        for text in (self.gear, self.buildings):
            for token in ("RESOURCE TIMING DEFAULTS", "URGENCY OVERRIDE"):
                self.assertIn(token, text)
            for duplicate in ("default Day 4", "VS Day 4", "Day 2 or Day 5", "Do not hold Ore", "Do not bank Ore"):
                self.assertNotIn(duplicate, text)
        for item in ("Major discretionary construction / Construction Speedups: Day 2 or Day 5", "Research Speedups / Valor Badges: Day 3", "Training Speedups: default Day 5", "Healing Speedups: default Day 6", "current day-specific event panel"):
            self.assertIn(item, defaults)
        for text in (self.buildings, self.full):
            self.assertIn("do not idle builders or delay an important hq/system unlock solely for vs points", text.lower())
        self.assertIn("@source-section domain.building-progression | BUILDING PROGRESSION | END BUILDING PROGRESSION", self.progression_capsule)

    def test_resource_map_is_single_lookup_for_day_categories_and_default_timing(self):
        # The row is the unit of authority for both queries; do not reauthor daily categories.
        section = self.events.split("\nRESOURCE TIMING DEFAULTS\n", 1)[1].split("\nURGENCY OVERRIDE\n", 1)[0]
        rows = [line[2:] for line in section.splitlines() if line.startswith("- ")]
        self.assertEqual(len(rows), 11)
        self.assertEqual(len({row.split(":", 1)[0] for row in rows}), len(rows))
        for label, clauses in (
            ("Radar Tasks:", ("1, 3 in some versions", "Radar activity: 5", "stack radar rewards")),
            ("Stamina/gathering:", ("1;", "time gathers")),
            ("Drone Combat Data/Drone Parts/Drone Skill Chip", ("Data Chip chests", "(where unlocked): 1", "Drone Component chests: 3", "Distinct categories")),
            ("Skill Medals,", ("by rarity", "Hero EXP may score on Day 1", "default Day 4", "eligible Exclusive Weapon shards")),
            ("Major discretionary construction", ("Day 2 or Day 5", "building power", "already-secure margin")),
            ("Research Speedups / Valor Badges:", ("Day 3", "technology power", "also 5", "Arms Race Tech Research")),
            ("Training Speedups:", ("Day 5", "troop training/promotions", "validate barracks/troops/scoring", "eligible later-game systems", "general speedups")),
            ("Healing Speedups:", ("Day 6", "remaining eligible speedups")),
            ("Qualifying high-rarity trade trucks:", ("2;", "qualifying trucks: 6", "Legendary Secret Tasks: 2/6", "Survivor recruitment: 2")),
            ("PvP troop kills:", ("6;", "matched-rival multiplier", "empty targets no kill value", "coordinate/shield")),
            ("Upgrade Ore / ordinary gear leveling:", ("no current evidence of VS or Arms Race scoring", "Do not hold Ore", "Reverify")),
        ):
            row, = [row for row in rows if row.startswith(label)]
            for clause in clauses:
                self.assertIn(clause.lower(), row.lower(), (label, clause))
        for body in (self.events, self.full):
            self.assertNotIn("Current categories commonly include", body)
            self.assertNotRegex(body, r"(?m)^DAY [1-6] —")
            self.assertIn("common scoring candidates, not live eligibility", body)

    def test_required_timing_owner_reachable_from_dependents(self):
        modules = {m["module_id"]: m for m in self.manifest["modules"]}
        owner = "domain.events-vs-arms-race"
        for consumer in ("domain.gear-heroes-skills-ew", "domain.building-progression"):
            self.assertIn(owner, modules[consumer]["dependencies"])
        def closure(module_id):
            seen, pending = set(), [module_id]
            while pending:
                current = pending.pop()
                if current not in seen:
                    seen.add(current)
                    pending.extend(modules[current]["dependencies"])
            return seen
        self.assertIn(owner, closure("domain.combat-meta-battlefield"))
        self.assertNotIn(owner, closure("domain.research-drone-progression"))
        self.assertFalse(modules[owner]["required"])

    def test_upgrade_ore_is_not_held_for_current_vs_or_arms_race(self):
        lower = (self.events + "\n" + self.gear + "\n" + self.full).lower()
        self.assertIn("upgrade ore", lower)
        self.assertIn("do not hold ore", lower)
        self.assertIn("vs or arms race", lower)
        self.assertIn("reverify", lower)

    def test_exact_points_require_current_account_evidence(self):
        lower = self.events.lower()
        self.assertIn("never promise a universal point total", lower)
        self.assertIn("alliance duel research", lower)
        self.assertIn("current user screenshot", lower)
        self.assertIn("label assumptions", lower)

    def test_event_timing_is_not_more_important_than_account_value(self):
        combined = (self.events + "\n" + self.full).lower()
        self.assertIn("event timing is an optimization layer", combined)
        self.assertIn("urgency override", combined)
        self.assertIn("do not optimize a player's account solely for weekly vs score", combined)

    def test_arms_race_requires_live_phase_check(self):
        lower = self.events.lower()
        self.assertIn("arms race double-dip", lower)
        self.assertIn("current arms race phase", lower)
        self.assertIn("do not assume one universal arms race phase schedule", lower)

if __name__ == "__main__":
    unittest.main()
