import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from prompt_lab import correct_generated_sentences, sample_metrics


class FakeCorrector:
    def correct(self, sentence):
        return {
            "I has a dog.": "I have a dog.",
            "It is friendly!": "It is friendly!",
        }[sentence]


class CoeditCorrectionTests(unittest.TestCase):
    def test_corrects_sentences_and_records_only_changed_sentences(self):
        corrected, changes = correct_generated_sentences(
            ["I has a dog. It is friendly!"], FakeCorrector())

        self.assertEqual(corrected, ["I have a dog.", "It is friendly!"])
        self.assertEqual(changes, [{
            "sentence_index": 1,
            "original": "I has a dog.",
            "corrected": "I have a dog.",
        }])

    def test_metrics_use_corrected_sentences(self):
        corrected, _ = correct_generated_sentences(["I has a dog."], FakeCorrector())
        metrics = sample_metrics({"sentences": corrected, "n_words_target": 4}, [])

        self.assertEqual(metrics["n_words"], 4)
        self.assertEqual(metrics["n_sent"], 1)


if __name__ == "__main__":
    unittest.main()
