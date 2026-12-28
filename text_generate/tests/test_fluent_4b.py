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

    def test_rewrite_diff_keeps_matching_edits_and_reverts_others(self):
        # bản LLM viết lại có 3 chỗ khác; chỉ 2 ô → chỗ thứ ba (đổi "relaxing" → "relax") không được áp
        version = "I like read books and watching movies at home. He like music because it is relax."
        cands = F.diff_candidates(F.Draft(GEC).sents, version)
        self.assertEqual(len(cands), 3)
        d, rej = run(["R:VERB:FORM", "R:VERB:SVA"], cands)
        self.assertEqual(sorted(x["type"] for x in d.accepted), ["R:VERB:FORM", "R:VERB:SVA"])
        self.assertIn("relaxing", d.sents[1])                  # đã hoàn nguyên
        self.assertTrue(d.sents[0].endswith("at home."))       # giữ dấu câu gốc

    def test_rewrite_diff_insert_and_delete(self):
        cands = F.diff_candidates(GEC, "I like reading the books and watching movies at home. He likes music it is relaxing.")
        d, _ = run(["U:DET", "M:CONJ"], cands)
        self.assertEqual(sorted(x["type"] for x in d.accepted), ["M:CONJ", "U:DET"])
        self.assertFalse(any("  " in s for s in d.sents))

    def test_unnatural_edits_rejected(self):
        d, rej = run(["U:OTHER", "U:PRON"],
                     [{"type": "U:OTHER", "correct": "at home", "wrong": "at home home"},
                      {"type": "U:PRON", "correct": "is relaxing", "wrong": "is relaxing it"}])
        self.assertEqual(d.accepted, [])
        self.assertEqual(len(rej), 2)

    def test_irregular_past_table(self):
        self.assertEqual(F.IRREG["got"], "get")
        self.assertEqual(F.PAST2BASE["found"], "find")

    def test_swap_keeps_capital(self):
        d = F.Draft(["On weekends I relax."])
        c = F.rule_candidates(d, "R:PREP", random.Random(0))
        self.assertEqual(c[0]["wrong"], "In weekends")

    def test_rules_produce_requested_type(self):
        for t in ("M:DET", "R:DET", "U:DET", "R:PREP", "R:VERB:SVA", "M:VERB", "M:CONJ", "R:NOUN:NUM"):
            d = F.Draft(GEC + ["Last week we went to the park with my friends."])
            slots = C.Counter([t])
            F.fill_slots(d, slots, F.rule_candidates(d, t, random.Random(0)), EQUIV, "rule", [])
            self.assertEqual(sum(slots.values()), 0, t)


if __name__ == "__main__":
    unittest.main()
