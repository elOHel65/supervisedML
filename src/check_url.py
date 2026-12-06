"""Classify one URL using the locally trained model without visiting the website."""

import argparse
from pathlib import Path
from urllib.parse import urlsplit

import joblib


DEFAULT_MODEL = Path(__file__).resolve().parents[1] / "artifacts/url_model.joblib"


def validate_url(url):
    """Require a complete HTTP(S) link with a hostname."""
    parsed = urlsplit(url)
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.hostname:
        raise ValueError("Enter a complete http:// or https:// URL with a hostname")
    return url


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="Complete URL to check, in quotes")
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    args = parser.parse_args()
    try:
        url = validate_url(args.url)
    except ValueError as error:
        parser.error(str(error))
    if not args.model.is_file():
        parser.error(f"Model not found at {args.model}. Run python3 src/train_model.py first.")
    # Only load a model file created by this project; joblib files can run code on load.
    model = joblib.load(args.model)
    label = model.predict([url])[0]
    print("Prediction:", "phishing" if label == "0" else "legitimate")
    print("This is a URL-text prediction, not proof that a website is safe.")


if __name__ == "__main__":
    main()
