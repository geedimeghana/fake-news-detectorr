"""Score text with the trained model (the same maths as web/engine.js)."""
import json
import math
from collections import Counter
from pathlib import Path

from .preprocess import tokenize

MODEL = json.loads((Path(__file__).parent / "model.json").read_text(encoding="utf-8"))
INDEX = {term: i for i, term in enumerate(MODEL["terms"])}


def predict(text):
    grams = tokenize(text)
    words = [g for g in grams if " " not in g]
    counts = Counter(INDEX[g] for g in grams if g in INDEX)
    vec = {i: (1 + math.log(c)) * MODEL["idf"][i] for i, c in counts.items()}
    norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
    contributions = [{"term": MODEL["terms"][i], "value": v / norm * MODEL["coef"][i]}
                     for i, v in vec.items()]
    z = MODEL["intercept"] + sum(c["value"] for c in contributions)
    p_fake = 1 / (1 + math.exp(-z))
    coverage = sum(w in INDEX for w in words) / len(words) if words else 0.0
    if len(words) < 15 or coverage < 0.5:
        verdict = "UNSURE"
    elif p_fake >= 0.65:
        verdict = "FAKE"
    elif p_fake <= 0.35:
        verdict = "REAL"
    else:
        verdict = "UNSURE"
    contributions.sort(key=lambda c: -abs(c["value"]))
    return {"pFake": p_fake, "verdict": verdict, "usefulWords": len(words),
            "coverage": coverage, "contributions": contributions}
