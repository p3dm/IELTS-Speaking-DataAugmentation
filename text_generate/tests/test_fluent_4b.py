"""4b: kiểm bước kiểm-từng-edit và luật dự phòng (không gọi model)."""
import collections as C
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "si_prep"))
import fluent_4b as F          # noqa: E402
from edits import extract      # noqa: E402

GEC = ["I like reading books and watching movies at home.", "He likes music because it is relaxing."]
EQUIV = {frozenset(("R:VERB:SVA", "R:NOUN:NUM"))}


def run(slots, cands):
    d, rej = F.Draft(GEC), []
    F.fill_slots(d, C.Counter(slots), cands, EQUIV, "llm0", rej)
    return d, rej


class FillSlotsTests(unittest.TestCase):
    def test_measured_type_decides_slot(self):
        # LLM khai R:OTHER nhưng thực ra là lỗi dạng động từ → không được lấp ô R:OTHER
        d, rej = run(["R:OTHER"], [{"type": "R:OTHER", "correct": "like reading", "wrong": "like read"}])
        self.assertEqual(d.accepted, [])
        self.assertIn("R:VERB:FORM", rej[0]["reason"])

    def test_declared_type_wins_inside_equivalence_group(self):
        d, _ = run(["R:VERB:SVA"], [{"type": "R:VERB:SVA", "correct": "music because", "wrong": "musics because"}])
        self.assertEqual([x["type"] for x in d.accepted], ["R:VERB:SVA"])

    def test_missing_substring_and_noop_rejected(self):
        d, rej = run(["M:DET"], [{"type": "M:DET", "correct": "go to the park", "wrong": "go to park"},
                                 {"type": "M:DET", "correct": "at home", "wrong": "at home"}])
        self.assertEqual(d.accepted, [])
        self.assertEqual(len(rej), 2)

    def test_adjacent_edit_rejected_and_count_preserved(self):
        d, rej = run(["R:VERB:SVA", "M:CONJ", "M:DET"],
                     [{"type": "R:VERB:SVA", "correct": "He likes music", "wrong": "He like music"},
                      {"type": "R:NOUN:NUM", "correct": "like music", "wrong": "like musics"},   # kề lỗi trước
                      {"type": "M:CONJ", "correct": "books and watching", "wrong": "books watching"}])
        self.assertEqual(len(d.accepted), 2)
        meas = extract(F.words_of(d.sents), F.words_of(GEC))
        self.assertEqual(len(meas), 2)
        self.assertFalse(any("  " in s for s in d.sents))

    def test_rules_produce_requested_type(self):
        for t in ("M:DET", "R:DET", "U:DET", "R:PREP", "R:VERB:SVA", "M:VERB", "M:CONJ", "R:NOUN:NUM"):
            d = F.Draft(GEC + ["Last week we went to the park."])
            slots = C.Counter([t])
            F.fill_slots(d, slots, F.rule_candidates(d, t, random.Random(0)), EQUIV, "rule", [])
            self.assertEqual(sum(slots.values()), 0, t)


if __name__ == "__main__":
    unittest.main()
