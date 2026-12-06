"""Train and evaluate a URL-text phishing baseline on the held-aside split."""

import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit

import joblib
import sklearn
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support
from sklearn.pipeline import make_pipeline

from prepare_data import DATA_FILE, load_unique_urls, split_examples


def scores(y_true, y_pred):
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_true, y_pred, labels=["0"], zero_division=0
    )
    matrix = confusion_matrix(y_true, y_pred, labels=["0", "1"])
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "phishing_precision": float(precision[0]),
        "phishing_recall": float(recall[0]),
        "phishing_f1": float(f1[0]),
        "confusion_matrix": {
            "actual_phishing_predicted_phishing": int(matrix[0, 0]),
            "actual_phishing_predicted_legitimate": int(matrix[0, 1]),
            "actual_legitimate_predicted_phishing": int(matrix[1, 0]),
            "actual_legitimate_predicted_legitimate": int(matrix[1, 1]),
        },
    }


def train(data_file=DATA_FILE, output_dir=Path("artifacts")):
    examples = load_unique_urls(data_file)
    train_rows, test_rows = split_examples(examples)
    train_urls, train_labels = zip(*train_rows)
    test_urls, test_labels = zip(*test_rows)

    # The vectorizer learns its vocabulary from training URLs only. No page is opened.
    model = make_pipeline(
        TfidfVectorizer(
            analyzer="char", ngram_range=(3, 5), min_df=2,
            max_features=50000, sublinear_tf=True,
        ),
        LogisticRegression(
            solver="liblinear", max_iter=300, class_weight="balanced", random_state=42,
        ),
    )
    model.fit(train_urls, train_labels)
    predictions = model.predict(test_urls)

    # A majority-class classifier shows what happens without learning URL patterns.
    baseline = DummyClassifier(strategy="most_frequent")
    baseline.fit([[0]] * len(train_labels), train_labels)
    baseline_predictions = baseline.predict([[0]] * len(test_labels))
    scheme_predictions = ["0" if url.lower().startswith("http://") else "1" for url in test_urls]
    train_hosts = {(urlsplit(url).hostname or "").lower() for url in train_urls}
    unseen_host_indices = [
        index for index, url in enumerate(test_urls)
        if (urlsplit(url).hostname or "").lower() not in train_hosts
    ]
    unseen_host_labels = [test_labels[index] for index in unseen_host_indices]
    unseen_host_predictions = [predictions[index] for index in unseen_host_indices]

    report = {
        "method": "URL characters (3 to 5 character TF-IDF) + balanced logistic regression",
        "split": "Exact URL deduplication, seed 42, 80% training / 20% test",
        "label_meaning": {"0": "phishing", "1": "legitimate"},
        "unique_urls": len(examples),
        "training_urls": len(train_rows),
        "test_urls": len(test_rows),
        "exact_url_overlap": len({url for url, _ in train_rows} & {url for url, _ in test_rows}),
        "test_urls_on_unseen_hostnames": len(unseen_host_indices),
        "dataset_scheme_counts": {
            label: {
                "http": sum(url.lower().startswith("http://") for url, item_label in examples if item_label == label),
                "https": sum(url.lower().startswith("https://") for url, item_label in examples if item_label == label),
            }
            for label in ("0", "1")
        },
        "sklearn_version": sklearn.__version__,
        "majority_baseline": scores(test_labels, baseline_predictions),
        "http_only_rule_baseline": scores(test_labels, scheme_predictions),
        "model": scores(test_labels, predictions),
        "model_on_unseen_hostnames": scores(unseen_host_labels, unseen_host_predictions),
    }
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, output_dir / "url_model.joblib", compress=3)
    (output_dir / "metrics.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DATA_FILE)
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts"))
    args = parser.parse_args()
    report = train(args.data, args.output_dir)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
