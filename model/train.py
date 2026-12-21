"""Train, compare and export the fake news classifier.  Run: python model/train.py"""
import json
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_score, recall_score)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline
from sklearn.svm import LinearSVC

from preprocess import STOP_WORDS, tokenize

ROOT = Path(__file__).resolve().parent.parent
SEED = 42


def vectorizer():
    return TfidfVectorizer(analyzer=tokenize, max_features=20000, min_df=3,
                           max_df=0.7, sublinear_tf=True)


def load_data():
    df = pd.read_csv(ROOT / "data" / "news.csv.gz")
    return df["text"], (df["label"] == "FAKE").astype(int), df["source"]  # 1 = fake


def balance(y, source):
    """Weight rows so that no source or class drowns out the others."""
    cell = pd.Series(list(zip(source, y)), index=y.index)
    weight = cell.map(1 / cell.value_counts() ** 0.5)
    for label in (0, 1):  # equal total weight for real and fake
        weight[y == label] *= 1 / weight[y == label].sum()
    return weight * len(y) / weight.sum()


def by_source(pipe, X, y, source):
    ok = pd.Series(pipe.predict(X) == y, index=y.index)
    table = ok.groupby([source, y]).mean()
    return {f"{s} ({'fake' if l else 'real'})": round(float(v), 4) for (s, l), v in table.items()}


def main():
    X, y, source = load_data()
    X_train, X_test, y_train, y_test, s_train, s_test = train_test_split(
        X, y, source, test_size=0.2, stratify=source + y.astype(str), random_state=SEED)
    weight = balance(y_train, s_train)
    candidates = {
        "Logistic Regression": LogisticRegression(C=10, max_iter=2000),
        "Linear SVM": LinearSVC(C=1),
        "Naive Bayes": MultinomialNB(alpha=0.1),
    }
    folds = StratifiedKFold(5, shuffle=True, random_state=SEED)
    results, fitted = [], {}
    for name, clf in candidates.items():
        key = clf.__class__.__name__.lower() + "__sample_weight"
        cv = cross_val_score(make_pipeline(vectorizer(), clf), X_train, y_train,
                             cv=folds, params={key: weight})
        pipe = make_pipeline(vectorizer(), clf).fit(X_train, y_train, **{key: weight})
        pred = pipe.predict(X_test)
        results.append({
            "name": name, "cv_accuracy": cv.mean(), "cv_std": cv.std(),
            "accuracy": accuracy_score(y_test, pred),
            "precision": precision_score(y_test, pred),
            "recall": recall_score(y_test, pred),
            "f1": f1_score(y_test, pred),
            "confusion": confusion_matrix(y_test, pred).tolist(),
        })
        fitted[name] = pipe
        print(f"{name:20s} cv={cv.mean():.4f} test={results[-1]['accuracy']:.4f}")

    # Logistic Regression is served: it gives probabilities and per-word explanations.
    pipe = fitted["Logistic Regression"]
    vec, clf = pipe[0], pipe[-1]
    terms = vec.get_feature_names_out()
    export = {
        "terms": terms.tolist(),
        "idf": [round(float(v), 5) for v in vec.idf_],
        "coef": [round(float(v), 5) for v in clf.coef_[0]],
        "intercept": float(clf.intercept_[0]),
        "stopwords": sorted(STOP_WORDS),
        "metrics": {"models": results, "train_size": len(X_train),
                    "test_size": len(X_test), "fake": int(y.sum()),
                    "real": int((1 - y).sum()), "served": "Logistic Regression",
                    "by_source": by_source(pipe, X_test, y_test, s_test)},
    }
    (ROOT / "model" / "model.json").write_text(json.dumps(export, separators=(",", ":")))
    # Reference predictions on unseen articles, used to check the browser engine.
    sample = X_test.iloc[:200]
    ref = [{"text": t, "p": float(p), "label": int(l)} for t, p, l in
           zip(sample, pipe.predict_proba(sample)[:, 1], y_test.iloc[:200])]
    (ROOT / "tests" / "reference.json").write_text(json.dumps(ref))

    for name, acc in export["metrics"]["by_source"].items():
        print(f"  {name:32s} {acc:.3f}")
    probes = json.loads((ROOT / "tests" / "probes.json").read_text())
    scores = pipe.predict_proba([t for _, t in probes])[:, 1]
    for (label, text), p in zip(probes, scores):
        print(f"  probe {label} {p:.3f} {text[:50]}")


if __name__ == "__main__":
    main()
