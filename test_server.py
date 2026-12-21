"""Check the Python model and API.  Run: python -m tests.test_server"""
import json
from pathlib import Path

from app import app
from model.predict import predict

HERE = Path(__file__).parent

ref = json.loads((HERE / "reference.json").read_text(encoding="utf-8"))
worst = max(abs(predict(r["text"])["pFake"] - r["p"]) for r in ref)
assert worst < 1e-3, worst
print(f"Python scoring matches scikit-learn on {len(ref)} articles (max difference {worst:.1e})")

client = app.test_client()
assert client.get("/").status_code == 200
assert client.get("/health").get_json() == {"status": "ok"}
for bad in (None, {}, [], {"texts": []}, {"texts": "x"}, {"texts": [1]}, {"texts": ["a"] * 501}):
    assert client.post("/api/predict", json=bad).status_code == 400, bad
res = client.post("/api/predict", json={"texts": ["hello", ref[0]["text"]]}).get_json()["results"]
assert res[0]["verdict"] == "UNSURE" and len(res) == 2
print("API tests passed")
