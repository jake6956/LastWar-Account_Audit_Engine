"""Exact shared storage boundaries and progression evidence in both runtime modes."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


class StorageProgressionProjectionTests(unittest.TestCase):
    def test_storage_and_progression_sections_are_exact_unique_projections(self):
        full = read("engine/BOOTSTRAP_FULL.txt")
        owners = {
            "engine/modules/core/operating.txt": (
                ("MARGINAL ROI", "SCREENSHOTS"),
            ),
            "engine/modules/domains/gear-heroes-skills-ew.txt": (
                ("GEAR / UPGRADE ORE", "GEAR TRANSACTION-STEP EVIDENCE GATE"),
                ("SKILL MEDALS", "PRESETS"),
                ("GEAR TRANSACTION-STEP EVIDENCE GATE", "PHYSICAL PIECE IDENTITY / HOLDER ATTRIBUTION"),
                ("PHYSICAL PIECE IDENTITY / HOLDER ATTRIBUTION", "SKILL MEDALS"),
            ),
            "engine/modules/domains/season-stores-paid.txt": (
                ("EVENT STORES / BLACK MARKET / BOUNTY", "EXTERNAL KNOWLEDGE"),
            ),
            "engine/modules/domains/building-progression.txt": (
                ("BUILDING PROGRESSION", "END BUILDING PROGRESSION"),
            ),
            "engine/modules/domains/events-vs-arms-race.txt": (
                ("VS / ALLIANCE DUEL & ARMS RACE TIMING", "RESOURCE TIMING DEFAULTS"),
                ("URGENCY OVERRIDE", "SOURCE BASIS"),
            ),
            "engine/modules/adapters/storage.txt": (
                ("CLOUD WORKSPACE SECURITY — ABSOLUTE BOUNDARY", "CAPABILITY API"),
                ("AUTHORIZATION COACHING", "CONNECTION VERIFICATION"),
                ("CONNECTION VERIFICATION", "POST-VERIFICATION HANDOFF"),
            ),
            "engine/modules/domains/research-drone-progression.txt": (
                ("RESEARCH", "TECH-TREE TOPOLOGY EVIDENCE"),
                ("TECH-TREE TOPOLOGY EVIDENCE", "SQUAD-SLOT TECH"),
                ("SQUAD-SLOT TECH", "DRONE / COMPONENTS / CHIPS"),
                ("DRONE / COMPONENTS / CHIPS", "DRONE MULTI-STAGE LEVEL SEMANTICS"),
                ("DECORATIONS", "END RESEARCH / DRONE / PROGRESSION"),
                ("DRONE MULTI-STAGE LEVEL SEMANTICS", "DECORATIONS"),
            ),
        }
        for path, sections in owners.items():
            body = read(path)
            for start, end in sections:
                with self.subTest(owner=path, heading=start):
                    self.assertEqual(body.splitlines().count(start), 1)
                    self.assertEqual(full.splitlines().count(start), 1)
                    section = start + "\n" + body.split("\n" + start + "\n", 1)[1].split("\n" + end + "\n", 1)[0].rstrip()
                    self.assertEqual(full.count(section), 1)

    def test_storage_scope_and_connection_claim_are_independently_present(self):
        for path in ("engine/modules/adapters/storage.txt", "engine/BOOTSTRAP_FULL.txt"):
            with self.subTest(mode=path):
                body = read(path)
                boundary = body.split("\nCLOUD WORKSPACE SECURITY — ABSOLUTE BOUNDARY\n", 1)[1].split("\n\n", 1)[0]
                for token in ("NEVER read, list, search, inspect, summarize, modify, move, rename, delete, index", "outside that workspace", "broader connector access; this is not application permission", "Do not perform provider-wide discovery", "minimum operation", "Root all subsequent operations there", "not permission to browse its parent or alter it in place"):
                    self.assertIn(token, boundary)
                verification = body.split("\nCONNECTION VERIFICATION\n", 1)[1].split("\n\n", 1)[0]
                for token in ("triggers capability re-check, not proof", "verify read/create/write inside it", "Only then report `Cloud storage connected and verified.`", "Read-only/failed verification -> retry, another writable provider or session-only"):
                    self.assertIn(token, verification)


if __name__ == "__main__":
    unittest.main()
