"""Finite synthetic decision witnesses, not a game optimizer or host receipt.

The caller supplies an evidenced relevant candidate universe and exhaustive
*material* scenarios. Ranks are ordinal within each scenario, not comparable
across scenarios. None means proven infeasible in that scenario, not unknown.
An unknown rank or omitted plausible scenario cannot certify a winner.
"""
from itertools import permutations, product
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


def compare(candidates, scenarios, *, coverage_verified, objective_resolved):
    """Return disposition, possible winners, and possibility of no feasible action.

    This deliberately does not derive ranks, mechanics, scope, or coverage from
    user data. It exercises the comparison contract once evidence is supplied.
    """
    if objective_resolved is not True:
        return "GOAL_REQUIRED", (), False
    if (coverage_verified is not True or not candidates or not scenarios
            or any(not isinstance(c, str) or not c.strip() for c in candidates)
            or len(set(candidates)) != len(candidates)):
        return "EVIDENCE_REQUIRED", (), False
    possible = set()
    no_feasible = False
    for scenario in scenarios:
        if (set(scenario) != set(candidates)
                or any(v is not None and type(v) is not int for v in scenario.values())):
            return "EVIDENCE_REQUIRED", (), False
        feasible = {c: v for c, v in scenario.items() if v is not None}
        if not feasible:
            no_feasible = True
            continue
        best = max(feasible.values())
        possible.update(c for c, rank in feasible.items() if rank == best)
    winners = tuple(sorted(possible))
    if not winners:
        return "NO_FEASIBLE", (), True
    if len(winners) == 1 and not no_feasible:
        return "WINNER", winners, False
    return "ALTERNATIVES", winners, no_feasible


class DecisionComparisonTests(unittest.TestCase):
    def compare(self, candidates, scenarios, **overrides):
        flags = {"coverage_verified": True, "objective_resolved": True, **overrides}
        return compare(candidates, scenarios, **flags)

    def test_omitted_plausible_candidate_blocks_winner(self):
        self.assertEqual(self.compare(("upgrade", "hold"), [{"upgrade": 5}],),
                         ("EVIDENCE_REQUIRED", (), False))
        self.assertEqual(self.compare(("upgrade",), [{"upgrade": 5}], coverage_verified=False),
                         ("EVIDENCE_REQUIRED", (), False))

    def test_waiting_and_prerequisite_sequence_can_win(self):
        c = ("direct", "hold", "prerequisite_then_unlock")
        self.assertEqual(self.compare(c, [{"direct": 1, "hold": 2, "prerequisite_then_unlock": 3}]),
                         ("WINNER", ("prerequisite_then_unlock",), False))
        self.assertEqual(self.compare(c, [{"direct": 1, "hold": 3, "prerequisite_then_unlock": 2}]),
                         ("WINNER", ("hold",), False))

    def test_hard_constraint_excludes_high_value_unaffordable_bundle(self):
        # Illustrative synthetic costs; joint costs are evaluated before ranking.
        budget = 10
        plans = {"single": (6, 2), "bundle": (6 + 6, 5), "hold": (0, 1)}
        row = {c: benefit if cost <= budget else None for c, (cost, benefit) in plans.items()}
        self.assertEqual(self.compare(tuple(plans), [row]), ("WINNER", ("single",), False))

    def test_unknown_feasibility_remains_conditional(self):
        c = ("upgrade", "hold")
        self.assertEqual(self.compare(c, [{"upgrade": 2, "hold": 1}, {"upgrade": None, "hold": 1}]),
                         ("ALTERNATIVES", ("hold", "upgrade"), False))

    def test_no_feasible_scenario_prevents_unconditional_winner(self):
        self.assertEqual(self.compare(("upgrade",), [{"upgrade": 1}, {"upgrade": None}]),
                         ("ALTERNATIVES", ("upgrade",), True))
        self.assertEqual(self.compare(("upgrade",), [{"upgrade": None}]), ("NO_FEASIBLE", (), True))

    def test_ties_are_not_arbitrarily_broken(self):
        self.assertEqual(self.compare(("a", "b"), [{"a": 2, "b": 2}]),
                         ("ALTERNATIVES", ("a", "b"), False))

    def test_uncertainty_can_be_immaterial(self):
        self.assertEqual(self.compare(("a", "b"), [{"a": 3, "b": 1}, {"a": 3, "b": 2}]),
                         ("WINNER", ("a",), False))

    def test_comparison_is_goal_relative(self):
        # The same legal alternatives can rank differently under different goals.
        c = ("immediate", "long_term")
        self.assertEqual(self.compare(c, [{"immediate": 2, "long_term": 1}])[1], ("immediate",))
        self.assertEqual(self.compare(c, [{"immediate": 1, "long_term": 2}])[1], ("long_term",))
        self.assertEqual(self.compare(c, [{"immediate": 2, "long_term": 1}], objective_resolved=False)[0], "GOAL_REQUIRED")

    def test_invalid_or_missing_comparison_inputs_cannot_certify(self):
        for rows in ([], [{"a": True}], [{"a": float("nan")}], [{"a": "unknown"}], [{"a": 1, "extra": 2}]):
            with self.subTest(rows=rows):
                self.assertEqual(self.compare(("a",), rows)[0], "EVIDENCE_REQUIRED")
        for c in ((), ("a", "a"), ("",)):
            self.assertEqual(self.compare(c, [{"a": 1}])[0], "EVIDENCE_REQUIRED")
        self.assertEqual(self.compare(("a",), [{"a": 1}], coverage_verified=1)[0], "EVIDENCE_REQUIRED")

    def test_order_independent_and_all_supported_scenario_winners_retained(self):
        c = ("a", "b", "c")
        # Enumerate all feasible/infeasible three-candidate rankings in two worlds.
        worlds = [dict(zip(c, v)) for v in product((None, 0, 1), repeat=3)]
        for x, y in product(worlds, repeat=2):
            result = self.compare(c, [x, y])
            feasible_winners = {k for row in (x, y) for k in c if row[k] is not None
                                and not any(v is not None and v > row[k] for v in row.values())}
            self.assertEqual(set(result[1]), feasible_winners)
            self.assertEqual(result[2], any(all(v is None for v in r.values()) for r in (x, y)))
            self.assertEqual(result[0] == "WINNER", len(feasible_winners) == 1 and not result[2])
            for order in permutations(c):
                self.assertEqual(self.compare(order, [y, x]), result)

    def test_authoritative_candidate_and_comparison_contract(self):
        owner = (ROOT / "engine/modules/core/recommendation-governance.txt").read_text()
        full = (ROOT / "engine/BOOTSTRAP_FULL.txt").read_text()
        contract = (ROOT / "contracts/recommendation-governance.md").read_text()
        section = owner.split("\nCANDIDATE SUFFICIENCY\n", 1)[1].split("\nPROACTIVE CERTAINTY\n", 1)[0].strip()
        self.assertEqual(full.count("CANDIDATE SUFFICIENCY\n" + section), 1)
        for token in ("hard constraints", "hold/wait", "prerequisite paths", "joint costs", "same objective and horizon", "omitted plausible", "ties", "invented scores"):
            self.assertIn(token, section)
        self.assertIn("G-005 Decision procedure", contract)
        self.assertIn("candidate sufficiency", contract.lower())


if __name__ == "__main__":
    unittest.main()
