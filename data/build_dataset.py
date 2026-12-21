"""Combine the public source files into data/news.csv.gz (columns: text, label, source).

Only needed to rebuild the data; the finished news.csv.gz ships with the project.
Usage: python data/build_dataset.py <folder containing the downloaded repositories>
"""
import re
import sys
from pathlib import Path

import pandas as pd

SEED = 42
# Fact-checkers describe a rumour ("Fact check: ... photo shared as ..."). Keeping that
# wording would teach the model to spot fact-checks instead of fake news.
FACT_CHECK = re.compile(
    r"fact[\s-]?check|\bfake\b|\bfalse\b|\bhoax|\bviral\b|\bmorph|\bdoctored|\bdebunk|"
    r"\bclaim|\bshared\b|\bphoto|\bvideo|\bimage|\bpic\b|misleading|\bmislead|"
    r"\btruth\b|\brumou?r|^no\b|did not|didn.t|\bis not\b|satir|parody|\bedited\b",
    re.I)


def frame(texts, label, source):
    return pd.DataFrame({"text": texts, "label": label, "source": source})


def main(raw):
    raw = Path(raw)
    parts = []

    d = pd.read_csv(raw / "fake_or_real_news.csv")
    d = d[d["text"].fillna("").str.len() >= 100]
    parts.append(frame(d["title"] + " " + d["text"], d["label"], "us_politics"))

    d = pd.read_csv(raw / "IFND.csv", encoding="latin-1")
    real = d[d["Label"] == "TRUE"].sample(9000, random_state=SEED)
    parts.append(frame(real["Statement"], "REAL", "india_headlines"))
    fake = d[(d["Label"] == "Fake") & (d["Web"] != "AUGMENT")]
    fake = fake[~fake["Statement"].str.contains(FACT_CHECK)]
    parts.append(frame(fake["Statement"], "FAKE", "india_headlines"))

    d = pd.read_csv(raw / "news_summary.csv", encoding="latin-1")
    parts.append(frame(d["ctext"], "REAL", "india_articles"))

    d = pd.read_csv(raw / "bbc-text.csv")
    parts.append(frame(d["text"], "REAL", "bbc_articles"))

    d = pd.concat(pd.read_csv(raw / f"Constraint_{n}.csv") for n in ("Train", "Val"))
    parts.append(frame(d["tweet"], d["label"].str.upper(), "covid_posts"))

    for kind in ("fake", "real"):
        for site in ("politifact",):
            d = pd.read_csv(raw / f"{site}_{kind}.csv")
            d = d.sample(min(len(d), 2500), random_state=SEED)
            parts.append(frame(d["title"], kind.upper(), site + "_headlines"))

    out = pd.concat(parts, ignore_index=True).dropna()
    out = out[out["text"].str.split().str.len() >= 6].drop_duplicates("text")
    out.to_csv(Path(__file__).parent / "news.csv.gz", index=False)
    print(out.groupby(["source", "label"]).size())


if __name__ == "__main__":
    main(sys.argv[1])
