"""Measure where the saved URL model makes mistakes on the held-aside test set."""

import argparse
import json
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

import joblib

from check_url import DEFAULT_MODEL
from prepare_data import DATA_FILE, load_unique_urls, split_examples
from train_model import scores


def summarize(test_rows, predictions):
    """Report aggregate errors without printing or visiting any dataset URLs."""
    if len(test_rows) != len(predictions):
        raise ValueError("One prediction is required for every test URL")

    groups = {}
    for (url, label), prediction in zip(test_rows, predictions):
        scheme = urlsplit(url).scheme.lower() or "no scheme"
        group = groups.setdefault(scheme, {"actual": [], "predicted": []})
        group["actual"].append(label)
        group["predicted"].append(prediction)

    return {
        "test_urls": len(test_rows),
        "overall": scores([label for _, label in test_rows], predictions),
        "by_scheme": {
            scheme: {
                "test_urls": len(group["actual"]),
                "actual_label_counts": dict(sorted(Counter(group["actual"]).items())),
                "model": scores(group["actual"], group["predicted"]),
            }
            for scheme, group in sorted(groups.items())
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DATA_FILE)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    args = parser.parse_args()
    if not args.data.is_file():
        parser.error(f"CSV not found at {args.data}")
    if not args.model.is_file():
        parser.error(f"Model not found at {args.model}")
    _, test_rows = split_examples(load_unique_urls(args.data))
    model = joblib.load(args.model)  # Only load this project's trusted model file.
    predictions = model.predict([url for url, _ in test_rows])
    print(json.dumps(summarize(test_rows, predictions), indent=2))


if __name__ == "__main__":
    main()
