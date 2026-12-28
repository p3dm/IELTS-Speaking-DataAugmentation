import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "si_prep"))
from si_reader import fluent_check


class FluentCheckTests(unittest.TestCase):
    def test_partial_stm_is_reported_but_not_counted_as_match_or_mismatch(self):
        rows = [
            {"file_id": "match", "fluent_units": [("statement", ["T-V"])]},
            {"file_id": "partial", "fluent_units": [("statement", ["HELLO", "WORLD"])]},
            {"file_id": "mismatch", "fluent_units": [("statement", ["GOODBYE"])]},
            {"file_id": "missing", "fluent_units": [("statement", ["UNKNOWN"])]},
        ]
        stm = {
            "match": {"text": "t v"},
            "partial": {"text": "hello ignore time segment in scoring"},
            "mismatch": {"text": "hello"},
        }

        with tempfile.TemporaryDirectory() as temp_dir:
            report = Path(temp_dir) / "s0_fluent_check.md"
            stats = fluent_check(rows, stm, report)
            contents = report.read_text(encoding="utf-8")

        self.assertEqual(stats["total"], 4)
        self.assertEqual(stats["with_stm"], 3)
        self.assertEqual(stats["partial"], 1)
        self.assertEqual(stats["eligible"], 2)
        self.assertEqual(stats["missing"], 1)
        self.assertEqual(stats["same"], 1)
        self.assertEqual(stats["rate"], 0.5)
        self.assertEqual(stats["coverage_stm"], 2 / 3)
        self.assertEqual(stats["coverage_all"], 2 / 4)
        self.assertIn("STM một phần", contents)
        self.assertIn("không tính vào tỷ lệ khớp", contents)


if __name__ == "__main__":
    unittest.main()
