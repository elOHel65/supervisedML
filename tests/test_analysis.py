"""Check the interpretation of HTTP and HTTPS error counts on a small example."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from analyze_errors import summarize


class AnalysisTests(unittest.TestCase):
    def test_https_phishing_miss_is_reported_separately(self):
        rows = [
            ("https://safe.example/", "1"),
            ("https://phish.example/", "0"),
            ("http://other.example/", "0"),
        ]
        report = summarize(rows, ["1", "1", "0"])
        https = report["by_scheme"]["https"]
        self.assertEqual(https["actual_label_counts"], {"0": 1, "1": 1})
        self.assertEqual(https["model"]["confusion_matrix"]["actual_phishing_predicted_legitimate"], 1)
        self.assertEqual(report["by_scheme"]["http"]["test_urls"], 1)


if __name__ == "__main__":
    unittest.main()
