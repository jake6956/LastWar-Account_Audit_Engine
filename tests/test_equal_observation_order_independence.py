"""Order/replay independence of equal-instant observation confidence (synthetic, enumerated).

Complements test_equal_observation_confidence: instead of hand-picked orders, enumerate short
ingestion sequences for one volatile field and compare the durable end state with a small,
independently written specification. Invented values only; not a live host or game test.

Spec (bounded semantics):
  * only supported observations have any effect
  * one call: same-field observations with different values -> that field is quarantined
  * state s = (value, instant, has_high); older instant ignored, newer instant replaces,
    equal instant + equal value keeps has_high if either side is HIGH (never downgrades),
    equal instant + different value is quarantined (no change)
"""
import unittest

from reference_runtime import RuntimeModel

KEY = "synthetic.upgrade_ore"
NOW = "2026-01-01T12:00:00+00:00"
# rank by instant; the middle two spellings are the same instant
INSTANTS = {
    "2026-01-01T10:00:00+00:00": 0,
    "2026-01-01T11:00:00+00:00": 1,
    "2026-01-01T05:00:00-06:00": 1,
    "2026-01-01T11:20:00+00:00": 2,
}
ATOMS = [(value, confidence, supported)
         for value in (90, 120) for confidence in ("LOW", "HIGH") for supported in (True, False)]


def observation(atom):
    value, confidence, supported = atom
    return {"key": KEY, "value": value, "state_class": "VOLATILE",
            "confidence": confidence, "supported": supported}


def spec(calls):
    state = None
    for instant, atoms in calls:
        clear = [a for a in atoms if a[2]]
        if not clear or len({a[0] for a in clear}) > 1:
            continue
        rank, value, high = INSTANTS[instant], clear[0][0], any(a[1] == "HIGH" for a in clear)
        if state is None or rank > state[1]:
            state = (value, rank, high)
        elif rank == state[1] and value == state[0]:
            state = (state[0], state[1], state[2] or high)
    return state


def run(calls):
    model = RuntimeModel()
    model.create_account("synthetic-test-A")
    model.persistence_mode = "DURABLE"
    for instant, atoms in calls:
        model.ingest_direct_evidence([observation(a) for a in atoms], observed_at=instant,
                                     source="direct", now=NOW)
    account = model.accounts["synthetic-test-A"]
    meta = account.fact_metadata.get(KEY)
    if meta is None:
        return None
    return (account.facts[KEY], INSTANTS[meta["observed_at"]], meta["confidence"] == "HIGH")


class EqualObservationOrderIndependenceTests(unittest.TestCase):
    def test_durable_state_matches_spec_for_all_short_sequences(self):
        singles = [(t, (a,)) for t in INSTANTS for a in ATOMS]
        doubles = [(t, (a, b)) for t in INSTANTS for a in ATOMS for b in ATOMS]
        sequences = ([(c,) for c in singles + doubles]
                     + [(c1, c2) for c1 in doubles for c2 in singles]
                     + [(c1, c2, c3) for c1 in singles for c2 in singles for c3 in singles])
        failures = [(seq, run(seq), spec(seq)) for seq in sequences if run(seq) != spec(seq)]
        self.assertEqual(failures[:3], [], f"{len(failures)} of {len(sequences)} sequences differ from spec")

    def test_equivalent_duplicates_of_a_quarantined_decrease_are_reported_once(self):
        model = RuntimeModel()
        model.create_account("synthetic-test-A")
        model.persistence_mode = "DURABLE"
        key = "synthetic.drone_level"
        base = {"key": key, "state_class": "MONOTONIC"}
        model.ingest_direct_evidence([{**base, "value": 10, "confidence": "HIGH"}],
                                     observed_at="2026-01-01T10:00:00+00:00", source="direct", now=NOW)
        receipt = model.ingest_direct_evidence(
            [{**base, "value": 5, "confidence": "LOW"}, {**base, "value": 5, "confidence": "HIGH"}],
            observed_at="2026-01-01T11:00:00+00:00", source="direct", now=NOW)
        self.assertEqual(receipt["quarantined_keys"], [key])
        self.assertEqual(model.accounts["synthetic-test-A"].facts[key], 10)


if __name__ == "__main__":
    unittest.main()
