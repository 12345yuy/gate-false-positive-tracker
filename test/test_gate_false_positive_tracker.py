import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

import gate_false_positive_tracker as g


def blk(**kw):
    base = {"keyword_found_in": "quoted", "intent_matches": False}
    base.update(kw)
    return base


class ClassifyTests(unittest.TestCase):
    def test_quoted_history(self):
        self.assertEqual(g.classify_trigger(blk()), "quoted-history")

    def test_real_intent_current(self):
        self.assertEqual(g.classify_trigger(blk(keyword_found_in="current", intent_matches=True)), "real-intent")

    def test_real_intent_both(self):
        self.assertEqual(g.classify_trigger(blk(keyword_found_in="both", intent_matches=True)), "real-intent")

    def test_unknown_missing_fields(self):
        self.assertEqual(g.classify_trigger({}), "unknown")

    def test_unknown_mismatch(self):
        self.assertEqual(g.classify_trigger(blk(keyword_found_in="current", intent_matches=False)), "unknown")


class RecordTests(unittest.TestCase):
    def test_sequential_ids(self):
        blocks = g.record_block([], blk())
        blocks = g.record_block(blocks, blk())
        self.assertEqual([b["id"] for b in blocks], ["blk-001", "blk-002"])

    def test_no_mutation(self):
        original = []
        result = g.record_block(original, blk())
        self.assertEqual(original, [])
        self.assertEqual(len(result), 1)


class DecideTests(unittest.TestCase):
    def test_sets_decision(self):
        blocks = g.record_block([], blk())
        out = g.decide(blocks, "blk-001", "whitelisted")
        self.assertEqual(out[0]["decision"], "whitelisted")

    def test_unknown_id(self):
        blocks = g.record_block([], blk())
        out = g.decide(blocks, "blk-999", "whitelisted")
        self.assertNotIn("decision", out[0])

    def test_bad_decision(self):
        blocks = g.record_block([], blk())
        out = g.decide(blocks, "blk-001", "nonsense")
        self.assertNotIn("decision", out[0])


class PendingTests(unittest.TestCase):
    def test_only_quoted_pending(self):
        blocks = g.record_block([], blk())
        blocks = g.record_block(blocks, blk(keyword_found_in="current", intent_matches=True))
        pending = g.pending_whitelist(blocks)
        self.assertEqual(len(pending), 1)
        self.assertEqual(pending[0]["id"], "blk-001")

    def test_decided_excluded(self):
        blocks = g.record_block([], blk())
        blocks = g.decide(blocks, "blk-001", "confirmed-block")
        self.assertEqual(g.pending_whitelist(blocks), [])


class RateTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(g.false_positive_rate([]), 0.0)

    def test_undecided(self):
        blocks = g.record_block([], blk())
        self.assertEqual(g.false_positive_rate(blocks), 0.0)

    def test_decided(self):
        blocks = g.record_block([], blk())
        blocks = g.record_block(blocks, blk())
        blocks = g.decide(blocks, "blk-001", "whitelisted")
        blocks = g.decide(blocks, "blk-002", "confirmed-block")
        self.assertEqual(g.false_positive_rate(blocks), 0.5)


class SummaryTests(unittest.TestCase):
    def test_counts(self):
        blocks = g.record_block([], blk())
        blocks = g.record_block(blocks, blk(keyword_found_in="current", intent_matches=True))
        blocks = g.decide(blocks, "blk-001", "whitelisted")
        s = g.summarize(blocks)
        self.assertEqual(s["total"], 2)
        self.assertEqual(s["by_trigger"]["quoted-history"], 1)
        self.assertEqual(s["by_trigger"]["real-intent"], 1)
        self.assertEqual(s["decided"], 1)
        self.assertEqual(s["whitelisted"], 1)
        self.assertEqual(s["pending"], 0)


if __name__ == "__main__":
    unittest.main()
