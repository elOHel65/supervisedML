# supervisedML

# Phishing URL Detection

## Research question
How accurately can machine learning models identify phishing URLs?

## How it works

The project trains a URL-only classifier on the UCI PhiUSIIL dataset. It removes exact duplicate links, uses a reproducible 80/20 train/test split, turns URL text into numeric 3–5 character patterns with TF-IDF, and trains logistic regression. The held-aside test results are in `artifacts/metrics.json`. The detector never opens a website, and its output is a prediction rather than a safety guarantee.

## Run the checker

Use Python 3.10 or newer. From the project folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python src/check_url.py 'https://www.wikipedia.org/'
```

The saved model is included for a quick demo. Only load model files from a trusted source; `joblib` files can execute code when loaded.

To reproduce training, download the CSV using `data/README.md`, put it in `data/`, and run:

```bash
python src/inspect_urls.py
python src/prepare_data.py
python src/train_model.py
python -m unittest discover -s tests -v
```

## Current result and limitation

The model reached 99.65% accuracy and 99.19% phishing recall on 47,074 held-aside URLs. This result is specific to this dataset. Every legitimate URL in the dataset uses HTTPS, so dataset collection patterns may make classification easier than it would be on new links. A separate external test is still needed.
