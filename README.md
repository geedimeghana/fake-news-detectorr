# Fake News Detector

A website that scores how closely an English news article matches the writing of known fake or real news.
It explains the score, checks CSV files in bulk, keeps history and shows test results.

**Stack:** Python, scikit-learn (TF-IDF + Logistic Regression), Flask, HTML/CSS/JavaScript.

## Run in VS Code

1. Extract the zip. In VS Code choose **File > Open Folder** and pick `fake-news-detector`.
2. Open **Terminal > New Terminal** and run (Windows):

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

   On macOS/Linux use `python3` and `source .venv/bin/activate`.
   If Windows blocks activation, use a Command Prompt terminal instead of PowerShell.
3. Open http://127.0.0.1:5000

## Push to GitHub

Create an empty repository on github.com (no README), then run:

```
git init
git add .
git commit -m "Fake news detector"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/fake-news-detector.git
git push -u origin main
```

## Deploy publicly

**Option A, full app on Render (runs the Python model).**
Sign in at render.com with GitHub, choose **New > Blueprint**, select your repository and apply.
`render.yaml` holds the settings. A free service sleeps when idle, so open it a few minutes before a demo.

**Option B, GitHub Pages (no server).**
In the repository go to **Settings > Pages**, choose **Deploy from a branch**, branch `main`, folder `/docs`.
This version runs the same model in the browser.

## Retrain and test

```
pip install -r requirements-dev.txt
python model/train.py          # trains, compares 3 models, writes model/model.json
python web/build.py            # rebuilds docs/index.html
python -m tests.test_server    # Python model and API tests
node tests/parity.js           # browser model vs Python (needs Node.js)
playwright install chromium
python tests/ui_test.py        # every feature in a real browser
```

## Project layout

| Path | Purpose |
|---|---|
| `app.py` | Flask server and `/api/predict` |
| `model/` | Text cleaning, training, scoring, trained weights |
| `web/` | Page, styles and browser code |
| `docs/index.html` | Single-file version for GitHub Pages |
| `data/` | Training data and the script that built it |
| `tests/` | Automated tests |

## Results

Logistic Regression scored **88.7%** on a held-out 20% of the data. See the Model report tab for all metrics.

| Held-out group | Correct |
|---|---|
| BBC articles (real only) | 98.6% |
| Indian full articles (real only) | 96.1% |
| US politics (real / fake) | 89.5% / 88.0% |
| COVID-19 posts (real / fake) | 88.6% / 87.9% |
| Indian headlines (real / fake) | 86.7% / 60.7% |
| PolitiFact headlines (real / fake) | 80.5% / 79.7% |

"Correct" here uses a 50% cut-off. The website also answers Unsure between 35% and 65%.

## Limitations (mention these in your viva)

- It detects writing style. It does not check facts.
- Some real health and science stories are marked fake, and calmly written fake stories can pass.
- Indian fake headlines are the weakest group.
- BBC and Indian full articles are all real, so the model may favour that style.

## Data sources

Used for academic study. Check each source's terms before any other use.

- US politics: George McIntire's fake/real news set, via github.com/lutzhamel/fake-news
- IFND (Indian headlines): github.com/sonalgarg174/Dataset
- Indian articles: github.com/sunnysai12345/News_Summary
- BBC articles: github.com/susanli2016/PyCon-Canada-2019-NLP-Tutorial
- COVID-19 posts (Constraint 2021): github.com/diptamath/covid_fake_news
- PolitiFact headlines: github.com/KaiDMML/FakeNewsNet
