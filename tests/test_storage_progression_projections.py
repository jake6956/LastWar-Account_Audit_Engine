"""Exact shared storage boundaries and progression evidence in both runtime modes."""
import unittest
import json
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
            "engine/modules/core/persistence.txt": (
                ("PUBLIC / PRIVATE DATA PLACEMENT", "WORKSPACE / ACCOUNT SEPARATION"),
                ("PROVIDER FALLBACKS", "DERIVED-VIEW RECONCILIATION — ACCOUNT-SCOPED"),
            ),
            "engine/modules/adapters/storage.txt": (
                ("COMPACT USER-VISIBLE SECURITY REASSURANCE", "STORAGE ADAPTER API"),
                ("STORAGE ADAPTER API", "PROVIDER DISCOVERY / SELECTION"),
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

    def test_degraded_provider_does_not_reclassify_canonical_state(self):
        adapter = read("engine/modules/adapters/storage.txt")
        core = read("engine/modules/core/persistence.txt")
        full = read("engine/BOOTSTRAP_FULL.txt")
        for mode in (adapter, full):
            for clause in ("verified read AND write AND create", "not permission to initialize or commit",
                           "Apply core.persistence PROVIDER FALLBACKS on degradation",
                           "An append primitive without verified readback is not authoritative recovery",
                           "recheck on degraded capabilities before dependent writes"):
                self.assertIn(clause, mode)
        for mode in (core, full):
            for clause in ("Selected persistent state stays canonical even when unavailable/read-only",
                           "never substitute session cache or silently rebind/recreate", "explicit choice before switching provider or session-only",
                           "Disclose pending/unverified work; retry",
                           "immutable event files or CAS-controlled append", "do not claim full multi-account persistence",
                           "No automation: reconcile checkpoints on reload/preflight only"):
                self.assertIn(clause, mode)
        self.assertIn("Apply core.persistence PROVIDER FALLBACKS", adapter)


    def test_absolute_workspace_scope_is_mandatory_and_has_one_owner(self):
        manifest = json.loads(read("engine/MANIFEST.json"))
        modules = {m["module_id"]: m for m in manifest["modules"]}
        owner = modules["core.persistence"]
        self.assertTrue(owner["required"])
        self.assertEqual(owner["load_class"], "mandatory_core")
        for heading in ("PUBLIC / PRIVATE DATA PLACEMENT", "CLOUD WORKSPACE SECURITY — ABSOLUTE BOUNDARY"):
            authored = [m["module_id"] for m in modules.values() if heading in read(m["path"]).splitlines()]
            self.assertEqual(authored, ["core.persistence"])
            self.assertEqual(read("engine/BOOTSTRAP_FULL.txt").splitlines().count(heading), 1)
        for consumer in ("core.flow-continuity", "adapters.storage"):
            module = modules[consumer]
            self.assertIn("core.persistence", module["dependencies"])
            self.assertIn("core.persistence PUBLIC / PRIVATE DATA PLACEMENT and CLOUD WORKSPACE SECURITY", read(module["path"]))
        body = read(owner["path"])
        self.assertNotIn("never modify unrelated user files without explicit authorization", body)
        self.assertIn("never public GitHub, maintainer storage, shared LWAI services or another user's workspace", body)
        self.assertIn("not permission to browse its parent or alter it in place", body)

    def test_storage_scope_and_connection_claim_are_independently_present(self):
        for path in ("engine/modules/core/persistence.txt", "engine/BOOTSTRAP_FULL.txt"):
            with self.subTest(mode=path):
                body = read(path)
                boundary = body.split("\nCLOUD WORKSPACE SECURITY — ABSOLUTE BOUNDARY\n", 1)[1].split("\n\n", 1)[0]
                for token in ("NEVER read, list, search, inspect, summarize, modify, move, rename, delete, index", "outside that workspace", "broader connector access; this is not application permission", "Do not perform provider-wide discovery", "minimum operation", "create only after verified absence, never after failed or ambiguous lookup", "Root all subsequent operations there", "not permission to browse its parent or alter it in place", "bound provider/account/workspace IDs", "marker/name candidates", "Bind uniquely by verified connected-account ownership", "explicit user adoption with verified owner/scope", "verify ancestry by ID, not aliases/shortcuts"):
                    self.assertIn(token, boundary)
                body = read("engine/modules/adapters/storage.txt") if path.endswith("persistence.txt") else body
                verification = body.split("\nCONNECTION VERIFICATION\n", 1)[1].split("\n\n", 1)[0]
                for token in ("triggers capability re-check, not proof", "verify read/create/write inside the dedicated workspace", "Only then report `Cloud storage connected and verified.`", "Read-only/failed verification -> retry, another writable provider or session-only"):
                    self.assertIn(token, verification)


if __name__ == "__main__":
    unittest.main()
