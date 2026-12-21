/* Browser copy of model/preprocess.py + the trained logistic regression. */
function createEngine(model) {
  const LEAK = /\b(reuters|new york times|nytimes|breitbart|getty images|getty|share this|featured image|image credit|read more|pic\.twitter\.com|advertisement|january|february|march|april|june|july|august|september|october|november|december|monday|tuesday|wednesday|thursday|friday|saturday|sunday|share|print|email|posted|oct|nov|sept|snip)\b/g;
  const URL_RE = /(https?:\/\/\S+|www\.\S+)/g;
  const stop = new Set(model.stopwords);
  const index = new Map(model.terms.map((t, i) => [t, i]));

  function words(text) {
    const clean = text.toLowerCase().replace(URL_RE, " ").replace(LEAK, " ");
    return (clean.match(/[a-z]{2,}/g) || []).filter(w => !stop.has(w));
  }

  function predict(text) {
    const uni = words(text);
    const grams = uni.concat(uni.slice(1).map((w, i) => uni[i] + " " + w));
    const counts = new Map();
    for (const g of grams) {
      const i = index.get(g);
      if (i !== undefined) counts.set(i, (counts.get(i) || 0) + 1);
    }
    let norm = 0;
    const vec = [];
    for (const [i, c] of counts) {
      const v = (1 + Math.log(c)) * model.idf[i];
      vec.push([i, v]);
      norm += v * v;
    }
    norm = Math.sqrt(norm) || 1;
    let z = model.intercept;
    const contributions = vec.map(([i, v]) => {
      const c = (v / norm) * model.coef[i];
      z += c;
      return { term: model.terms[i], value: c };
    });
    const known = uni.filter(w => index.has(w)).length;
    return {
      pFake: 1 / (1 + Math.exp(-z)),
      contributions: contributions.sort((a, b) => Math.abs(b.value) - Math.abs(a.value)),
      usefulWords: uni.length,
      coverage: uni.length ? known / uni.length : 0,
    };
  }

  /* A verdict is only given when there is enough recognised text to judge. */
  function verdict(r) {
    if (r.usefulWords < 15 || r.coverage < 0.5) return "UNSURE";
    if (r.pFake >= 0.65) return "FAKE";
    if (r.pFake <= 0.35) return "REAL";
    return "UNSURE";
  }

  return { predict, verdict };
}
if (typeof module !== "undefined") module.exports = { createEngine };
