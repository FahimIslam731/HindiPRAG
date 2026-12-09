"""Synthetic tests for the aggregate-only human transfer evaluation."""
import csv
import tempfile
import unittest
from pathlib import Path

from scripts.evaluate_human_transfer import evaluate, exact_mcnemar


class HumanTransferTest(unittest.TestCase):
    def test_ambiguous_and_c_winners_are_not_strict_pairs(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            varun = root / "varun.csv"
            dev = root / "dev.csv"
            predictions = root / "predictions.csv"
            columns = [
                "family_id", "audience", "phrasing", "preferred_candidate_id",
                "decision_rationale", "tied_candidate_ids",
            ]
            with varun.open("w", newline="") as f:
                csv.DictWriter(f, fieldnames=columns).writeheader()
            examples = [
                ("familiar", "scenario", "A", "Better meaning"),
                ("familiar", "paraphrase", "C", "More natural"),
                ("respectful", "scenario", "B", "Equally preferred"),
                ("respectful", "paraphrase", "B", "Better tone"),
            ]
            with dev.open("w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=columns)
                writer.writeheader()
                for audience, phrasing, winner, reason in examples:
                    writer.writerow({
                        "family_id": "F999",
                        "audience": audience,
                        "phrasing": phrasing,
                        "preferred_candidate_id": winner,
                        "decision_rationale": reason,
                        "tied_candidate_ids": "",
                    })
            pc = [
                "family_id", "audience", "phrasing", "model", "left_id",
                "right_id", "prediction",
            ]
            with predictions.open("w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=pc)
                writer.writeheader()
                for audience, phrasing, _, _ in examples:
                    for model in ("B1", "B2", "M1", "M2"):
                        writer.writerow({
                            "family_id": "F999",
                            "audience": audience,
                            "phrasing": phrasing,
                            "model": model,
                            "left_id": "A",
                            "right_id": "B",
                            "prediction": "left",
                        })
            result = evaluate(varun, dev, predictions)
            test = result["test_evaluation"]
            self.assertEqual(test["human_test_contexts"], 4)
            self.assertEqual(test["strict_ab_eligible"], 2)
            self.assertEqual(test["ambiguous_excluded"], 1)
            self.assertEqual(test["unordered_or_non_strict_excluded"], 1)
            for model in ("B1", "B2", "M1", "M2"):
                self.assertEqual(test["models"][model]["correct"], 1)
                self.assertEqual(test["models"][model]["eligible"], 2)
            self.assertEqual(test["m1_vs_m2"]["mcnemar_exact_p"], 1.0)

    def test_exact_mcnemar(self):
        self.assertEqual(exact_mcnemar(0, 0), 1.0)
        self.assertEqual(exact_mcnemar(3, 0), 0.25)


if __name__ == "__main__":
    unittest.main()
