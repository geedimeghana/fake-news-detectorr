"""Assemble the single-file prototype from web/ and the trained model."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
read = lambda p: (ROOT / p).read_text(encoding="utf-8")


def script(code):
    return "<script>\n" + code + "\n</script>\n"




def build_page(server=False):
    """Return the page. server=True leaves the model weights on the Python side."""
    ref = json.loads(read("tests/reference.json"))
    usable = [r for r in ref if 1200 < len(r["text"]) < 3500]
    real = min((r for r in usable if r["label"] == 0), key=lambda r: r["p"])
    fake = max((r for r in usable if r["label"] == 1), key=lambda r: r["p"])


    def csv_row(r, label):
        return '"' + r["text"][:1500].replace('"', '""') + '",' + label


    examples = {"real": real["text"], "fake": fake["text"],
                "csv": "\n".join(["text,label", csv_row(real, "REAL"), csv_row(fake, "FAKE"),
                                  '"Scientists say water is wet.",REAL'])}
    embed = lambda obj: json.dumps(obj, separators=(",", ":")).replace("</", "<\\/")

    model = json.loads(read("model/model.json"))
    model_data = {"server": True, "metrics": model["metrics"]} if server else model
    engine = "" if server else script(read("web/engine.js"))
    page = (
        "<title>Fake News Detector</title>\n"
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600&family=Space+Grotesk:wght@600;700&display=swap">\n'
        "<style>\n" + read("web/style.css") + "</style>\n" + read("web/body.html")
        + script(f"const MODEL={embed(model_data)};\nconst EXAMPLES={embed(examples)};")
        + engine + script(read("web/app.js"))
    )
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1"></head><body>\n'
            + page + "</body></html>\n")


if __name__ == "__main__":
    # Stand-alone copy for GitHub Pages or double-clicking: no server needed.
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "index.html").write_text(build_page(), encoding="utf-8")
    print("Wrote docs/index.html")
