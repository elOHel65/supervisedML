# First URL-only model

The model uses the UCI PhiUSIIL CSV. It keeps one copy of each exact URL, shuffles with seed 42, trains on 188,296 URLs, and tests on 47,074 URLs. `src/train_model.py` fits a character-pattern TF-IDF converter on training URLs only, then trains balanced logistic regression. Phishing (`0`) is the positive class for precision, recall, and F1.

| Method on held-aside test URLs | Accuracy | Phishing recall | Phishing F1 |
| --- | ---: | ---: | ---: |
| Always predict legitimate | 57.21% | 0% | 0% |
| Predict phishing if URL uses HTTP | 79.43% | 51.92% | 68.36% |
| TF-IDF + logistic regression | 99.65% | 99.19% | 99.59% |

The model flagged 19,977 of 20,141 phishing URLs and missed 164. It predicted all 26,933 legitimate URLs as legitimate in this test. The exact counts and both baselines are in `artifacts/metrics.json`.

## Error analysis by URL scheme

I ran `src/analyze_errors.py` on the same held-aside 47,074 URLs with the saved model. This script groups results by the `http://` or `https://` prefix and reports only aggregate counts.

| Test URL group | Links | Phishing links | Phishing caught | Phishing missed | Phishing recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| HTTP | 10,458 | 10,458 | 10,458 | 0 | 100% |
| HTTPS | 36,616 | 9,683 | 9,519 | 164 | 98.31% |

All 26,933 legitimate test URLs used HTTPS. The HTTP-only rule catches only 51.92% of all phishing links, while the learned model also catches most HTTPS phishing links in this dataset. All 164 missed phishing links used HTTPS. These are results from one dataset, not evidence that HTTPS makes a link safe or that the model will achieve the same recall elsewhere.

**Interpretation:** This unusually high score is not proof of real-world performance. All 134,850 legitimate URLs in this dataset use HTTPS, while 51,635 of the 100,520 unique phishing URLs use HTTP. The HTTP-only rule already scores 79.43% accuracy. Although the exact URL strings do not overlap between training and test groups, both groups come from the same dataset and collection process. A later independent dataset is needed to test generalization. The tool does not open pages or guarantee safety.

To reproduce: install `requirements.txt`, place the CSV in `data/` per `data/README.md`, and run `python src/train_model.py` from the repository root. The code generates `artifacts/metrics.json` and `artifacts/url_model.joblib`.
