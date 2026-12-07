"""Protect label reversal, invalid-row handling, and training overlap removal."""

import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from evaluate_external import evaluate_external, load_phishstorm


class FakeModel:
    def predict(self, urls):
        return ["0" if "bad" in url else "1" for url in urls]


class ExternalTests(unittest.TestCase):
    def test_label_mapping_invalid_rows_and_overlap(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "example.csv"
            with path.open("w", newline="", encoding="latin-1") as file:
                writer = csv.DictWriter(file, fieldnames=["domain", "label"])
                writer.writeheader()
                writer.writerows([
                    {"domain": "good.example", "label": "0.0"},
                    {"domain": "bad.example", "label": "1.0"},
                    {"domain": "bad.example", "label": "1.0"},
                    {"domain": "training.example", "label": "1.0"},
                    {"domain": "broken.example", "label": "broken"},
                    {"domain": "", "label": "0.0"},
                    {"domain": "conflict.example", "label": "0.0"},
                    {"domain": "conflict.example", "label": "1.0"},
                ])
            rows, audit = load_phishstorm(path)
        self.assertEqual(audit["missing_or_invalid"], 2)
        self.assertEqual(audit["duplicate_rows"], 1)
        self.assertEqual(audit["conflicting_url_groups"], 1)
        report = evaluate_external(rows, ["https://training.example/"], FakeModel())
        self.assertEqual(report["excluded_training_overlap"], 1)
        self.assertEqual(report["external_label_counts"], {"0": 1, "1": 1})
        self.assertEqual(report["as_published_raw_text"]["accuracy"], 1.0)
        self.assertEqual(report["source_url_scheme_counts"]["no_http_scheme"], 2)


if __name__ == "__main__":
    unittest.main()
