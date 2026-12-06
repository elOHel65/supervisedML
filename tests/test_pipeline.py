import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from check_url import validate_url
from prepare_data import load_unique_urls, split_examples


class DataPreparationTests(unittest.TestCase):
    def write_csv(self, rows):
        folder = tempfile.TemporaryDirectory()
        filename = Path(folder.name) / "urls.csv"
        with filename.open("w", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(file, fieldnames=["URL", "label"])
            writer.writeheader()
            writer.writerows(rows)
        self.addCleanup(folder.cleanup)
        return filename

    def test_duplicates_removed_before_repeatable_disjoint_split(self):
        rows = [{"URL": f"https://example{i}.org", "label": str(i % 2)} for i in range(10)]
        rows.append(rows[0].copy())
        examples = load_unique_urls(self.write_csv(rows))
        first = split_examples(examples)
        self.assertEqual(len(examples), 10)
        self.assertEqual(first, split_examples(examples))
        self.assertEqual((len(first[0]), len(first[1])), (8, 2))
        self.assertFalse({url for url, _ in first[0]} & {url for url, _ in first[1]})

    def test_conflicting_labels_fail_loudly(self):
        filename = self.write_csv([
            {"URL": "https://example.org", "label": "0"},
            {"URL": "https://example.org", "label": "1"},
        ])
        with self.assertRaisesRegex(ValueError, "Conflicting labels"):
            load_unique_urls(filename)

    def test_incomplete_urls_rejected_by_checker(self):
        for url in ("example.org", "ftp://example.org", "https://"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                validate_url(url)
        self.assertEqual(validate_url("https://example.org/login"), "https://example.org/login")


if __name__ == "__main__":
    unittest.main()
