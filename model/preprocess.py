"""Text cleaning shared by training and prediction (mirrored in web/engine.js)."""
import re

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

# Publisher names, web-page leftovers and calendar words. They reflect where and
# when the training articles were collected, not whether a story is true.
LEAKAGE = re.compile(
    r"\b(reuters|new york times|nytimes|breitbart|getty images|getty|share this|"
    r"featured image|image credit|read more|pic\.twitter\.com|advertisement|"
    r"january|february|march|april|june|july|august|september|october|november|"
    r"december|monday|tuesday|wednesday|thursday|friday|saturday|sunday|"
    r"share|print|email|posted|oct|nov|sept|snip)\b",
    re.ASCII,  # same word boundaries as the JavaScript engine
)
URL = re.compile(r"(https?://\S+|www\.\S+)")
TOKEN = re.compile(r"[a-z]{2,}")
STOP_WORDS = frozenset(ENGLISH_STOP_WORDS)


def tokenize(text):
    """Return unigrams and bigrams of the cleaned text."""
    text = LEAKAGE.sub(" ", URL.sub(" ", text.lower()))
    words = [w for w in TOKEN.findall(text) if w not in STOP_WORDS]
    return words + [f"{a} {b}" for a, b in zip(words, words[1:])]
