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

## Local browser demo

With the same virtual environment installed above, run this in the project folder:

```bash
.venv/bin/python src/web_app.py
```

Open **http://127.0.0.1:8765** in Chrome or Edge. Paste a complete URL and click **Check URL**. The page calls the saved Python model on your computer; it does not open the website being checked. Leave the terminal open while presenting. Press Ctrl+C there to stop the server.

The page also shows up to four short character patterns that contributed toward its predicted label. Those are the model's weighted TF-IDF features for this particular URL, not an explanation of the site's actual safety. Other patterns and the model intercept also affect the answer.

In WSL, the same localhost address generally opens from your Windows browser. If port 8765 is in use, run `.venv/bin/python src/web_app.py --port 8766` and open `http://127.0.0.1:8766` instead.

For a live presentation, keep the site open, enter `https://www.wikipedia.org/`, and explain the three steps shown under the input. The model output is specific to its training data; a "legitimate" prediction is never proof that a link is safe.

To reproduce training, download the CSV using `data/README.md`, put it in `data/`, and run:

```bash
python src/inspect_urls.py
python src/prepare_data.py
python src/train_model.py
python -m unittest discover -s tests -v
```

## Inspect test-set mistakes

After downloading the CSV, run `.venv/bin/python src/analyze_errors.py` from the project folder. This loads the already trained model and recreates the same held-aside split. It reports how many phishing and legitimate URLs use HTTP or HTTPS, and how many predictions were correct or missed in each group. It prints aggregate counts only; no dataset link is opened. Compare HTTPS phishing recall to overall recall when explaining the model's limitations.

## Separate-source format check

The optional `src/evaluate_external.py` evaluates the saved model without retraining on the [Aalto PhishStorm dataset](https://research.aalto.fi/en/datasets/phishstorm-phishing-legitimate-url-dataset/). Download `urlset.csv.zip`, extract `urlset.csv` into `data/` (ignored by Git), then run `.venv/bin/python src/evaluate_external.py` from the project folder. PhishStorm uses `0.0` for legitimate and `1.0` for phishing, the reverse of PhiUSIIL. The evaluator skips missing or malformed labels, exact repeated URL text, conflicting labels, and entries overlapping the training URLs after stripping a scheme.

PhishStorm stores most URL strings without `http://` or `https://`. The report therefore gives **two format conditions**: the raw strings as published and strings with an assumed `https://` prefix. The latter is a sensitivity probe, not a claim that those URLs really used HTTPS. The former is also unlike the full URL required by the browser demo. Treat this as evidence of cross-source and format sensitivity, **not** a validated real-world performance estimate. No websites are opened.

## Current result and limitation

The model reached 99.65% accuracy and 99.19% phishing recall on 47,074 held-aside URLs. This result is specific to this dataset. Every legitimate URL in the dataset uses HTTPS, so dataset collection patterns may make classification easier than it would be on new links. A separate external test is still needed.
