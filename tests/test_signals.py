"""Check feature contributions for a small, known linear text model."""

import sys
import unittest
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from model_signals import supporting_patterns


class SignalTests(unittest.TestCase):
    def test_returned_patterns_exist_and_support_prediction(self):
        model = make_pipeline(
            TfidfVectorizer(analyzer="char", ngram_range=(3, 5)),
            LogisticRegression(solver="liblinear"),
        )
        urls = ["http://bad.example/login", "http://bad.example/verify",
                "https://good.example/home", "https://good.example/about"]
        model.fit(urls, ["0", "0", "1", "1"])
        url = "https://good.example/home"
        label = model.predict([url])[0]
        patterns = supporting_patterns(model, url, label)
        self.assertEqual(label, "1")
        self.assertTrue(patterns)
        self.assertLessEqual(len(patterns), 4)
        self.assertTrue(all(pattern in url for pattern in patterns))


if __name__ == "__main__":
    unittest.main()
