"""Flask server: serves the website and runs the model.  Run: python app.py"""
import os

from flask import Flask, jsonify, request

from model.predict import predict
from web.build import build_page

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 4 * 1024 * 1024
PAGE = build_page(server=True)


@app.get("/")
def home():
    return PAGE


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.post("/api/predict")
def api_predict():
    data = request.get_json(silent=True)
    texts = data.get("texts") if isinstance(data, dict) else None
    if (not isinstance(texts, list) or not 1 <= len(texts) <= 500
            or not all(isinstance(t, str) for t in texts)):
        return jsonify(error="Send JSON like {\"texts\": [\"article\"]} with 1 to 500 strings."), 400
    return jsonify(results=[predict(t) for t in texts])


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
