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

**Interpretation:** This unusually high score is not proof of real-world performance. All 134,850 legitimate URLs in this dataset use HTTPS, while 51,635 of the 100,520 unique phishing URLs use HTTP. The HTTP-only rule already scores 79.43% accuracy. Although the exact URL strings do not overlap between training and test groups, both groups come from the same dataset and collection process. The separate-source format check below probes this limitation. The tool does not open pages or guarantee safety.

## Separate-source format stress test

I evaluated the **saved, unchanged model** on Aalto University's [PhishStorm URL dataset](https://research.aalto.fi/en/datasets/phishstorm-phishing-legitimate-url-dataset/) using `src/evaluate_external.py`. PhishStorm's `0.0` means legitimate and `1.0` means phishing, so the script maps them to this project's opposite label convention. The script does not visit URLs. The CSV reader found 96,007 records; 94 had missing or unusual labels and 669 were repeated, leaving 95,244 unique labeled strings. None overlapped with the training URLs after comparing text without a URL scheme. The source page describes 96,018 URLs, so I report the actual number parsed from this downloaded CSV.

Every evaluated PhishStorm string lacked `http://` or `https://`, unlike the complete URLs the browser tool accepts. I therefore report two **format conditions**, neither a fair estimate of real-world performance:

| Input to the unchanged model | Accuracy | Phishing recall | Legitimate strings incorrectly flagged |
| --- | ---: | ---: | ---: |
| Raw PhishStorm text | 49.68% | 99.99% | 47,924 of 48,009 |
| Same text with an **assumed** `https://` prefix | 61.64% | 95.89% | 34,588 of 48,009 |

The raw-text condition called almost every entry phishing. Assuming HTTPS reduced false alarms but still flagged many legitimate entries. The prefix is an experiment, **not** evidence that these websites actually used HTTPS. This sharp change shows that model performance depends heavily on source and input format. The source labels are from an older collection and do not verify present-day website status. A future evaluation needs independently labeled, complete URLs comparable to the tool's inputs.

To reproduce: install `requirements.txt`, place the CSV in `data/` per `data/README.md`, and run `python src/train_model.py` from the repository root. The code generates `artifacts/metrics.json` and `artifacts/url_model.joblib`.
