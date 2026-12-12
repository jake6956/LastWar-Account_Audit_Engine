import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")

class EventStoreValueContractTests(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads(read("engine/MANIFEST.json"))
        self.stores = read("engine/modules/domains/season-stores-paid.txt")
        self.full = read("engine/BOOTSTRAP_FULL.txt")

    def test_store_module_remains_reachable(self):
        by_id = {m["module_id"]: m for m in self.manifest["modules"]}
        self.assertIn("domain.season-stores-paid", by_id)
        mod = by_id["domain.season-stores-paid"]
        for intent in ("store", "black market", "event store"):
            self.assertIn(intent, mod["activation"]["intents"])

    def test_live_offer_and_price_tier_are_authoritative(self):
        lower = (self.stores + "\n" + self.full).lower()
        self.assertIn("current in-game screenshot", lower)
        self.assertIn("good item can still be a bad offer", lower)
        self.assertIn("unit price", lower)
        self.assertIn("buy", lower)
        self.assertIn("conditional", lower)
        self.assertIn("skip", lower)

    def test_reserve_and_carryover_are_evidence_based(self):
        lower = (self.stores + "\n" + self.full).lower()
        self.assertIn("reserve", lower)
        self.assertIn("carry-over", lower)
        self.assertIn("do not invent a reserve amount", lower)
        self.assertIn("cannot be validated", lower)

    def test_account_bottleneck_does_not_excuse_bad_rate(self):
        lower = self.stores.lower()
        self.assertIn("current bottlenecks", lower)
        self.assertIn("poor exchange rate", lower)
        self.assertIn("breakpoint", lower)

    def test_bounty_hunter_counters_are_not_conflated(self):
        lower = self.stores.lower()
        self.assertIn("voucher/ticket balance", lower)
        self.assertIn("bullet inventory", lower)
        self.assertIn("300/1000/1800/3000/5000", lower)
        self.assertIn("not voucher-spend progress", lower)
        self.assertIn("actual displayed voucher/ticket balance", lower)

    def test_optional_spend_respects_user_preference(self):
        for body in (self.stores, self.full):
            lower = body.lower()
            for token in ("optional spend recommendation", "with explicit spending openness", "only relevant live offers clearing the evidence/value bar", "if the user says not to recommend purchases", "if the user directly asks what to buy", "rank verified offers", "recommend spending nothing", "consequential preference boundary"):
                self.assertIn(token, lower)

    def test_buy_labels_describe_one_jointly_affordable_plan(self):
        for body in (self.stores, self.full):
            self.assertIn("BUY decisions must form one jointly affordable plan", body)
            self.assertIn("verified reserve", body)
        from test_decision_comparison import compare
        # Synthetic same-currency roll; both offers independently affordable, not jointly.
        plans = {"a": (6, 3), "b": (6, 2), "both": (12, 5), "hold": (0, 1)}
        for budget, winner in ((10, "a"), (5, "hold")):
            ranks = {name: benefit if cost <= budget else None for name, (cost, benefit) in plans.items()}
            self.assertEqual(compare(tuple(plans), [ranks], coverage_verified=True, objective_resolved=True),
                             ("WINNER", (winner,), False))

    def test_bounty_counter_semantics_survive_standalone_projection(self):
        for body in (self.stores, self.full):
            for token in ("voucher/ticket balance", "bullet inventory", "300/1000/1800/3000/5000",
                          "not voucher-spend progress"):
                self.assertIn(token, body.lower())

if __name__ == "__main__":
    unittest.main()
