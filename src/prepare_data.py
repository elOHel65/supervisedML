import csv
import random
from pathlib import Path


DATA_FILE = Path(__file__).resolve().parents[1] / "data/PhiUSIIL_Phishing_URL_Dataset.csv"


def load_unique_urls(filename=DATA_FILE):
    """Return one (URL, label) pair per exact URL in the CSV."""
    unique_urls = {}
    with open(filename, encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            url = row["URL"].strip()
            label = row["label"].strip()
            if not url or not label:
                continue
            if label not in {"0", "1"}:
                raise ValueError(f"Unexpected label {label!r} for URL: {url}")
            if url in unique_urls and unique_urls[url] != label:
                raise ValueError(f"Conflicting labels for URL: {url}")
            unique_urls[url] = label
    return list(unique_urls.items())


def split_examples(examples, seed=42, train_fraction=0.80):
    """Shuffle a copy so repeated runs use the same training/test division."""
    shuffled = list(examples)
    random.Random(seed).shuffle(shuffled)
    split_point = int(len(shuffled) * train_fraction)
    return shuffled[:split_point], shuffled[split_point:]


def main():
    examples = load_unique_urls()
    train, test = split_examples(examples)
    shared_urls = {url for url, _ in train} & {url for url, _ in test}
    print("Unique URLs:", len(examples))
    print("Training examples:", len(train))
    print("Test examples:", len(test))
    print("URLs in both groups:", len(shared_urls))


if __name__ == "__main__":
    main()
