"""Identify URL character patterns supporting a linear model's prediction."""


def supporting_patterns(model, url, prediction, limit=4):
    """Return the strongest present character patterns pointing toward the predicted class.

    The logistic regression coefficient is positive for class 1 (legitimate)
    and negative for class 0 (phishing). Each contribution is the URL's
    TF-IDF value times the coefficient. The intercept and other patterns
    still contribute to the final prediction; these are only selected signals.
    """
    vectorizer = model.named_steps["tfidfvectorizer"]
    classifier = model.named_steps["logisticregression"]
    if tuple(classifier.classes_) != ("0", "1"):
        raise ValueError("Expected model labels 0 (phishing) and 1 (legitimate)")
    direction = -1 if prediction == "0" else 1
    vector = vectorizer.transform([url]).tocsr()
    features = vectorizer.get_feature_names_out()
    contributions = [
        (float(tfidf * classifier.coef_[0, index] * direction), features[index])
        for index, tfidf in zip(vector.indices, vector.data)
    ]
    return [pattern for score, pattern in sorted(contributions, reverse=True) if score > 0][:limit]
