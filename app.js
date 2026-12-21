(function () {
  "use strict";
  const $ = id => document.getElementById(id);
  const local = MODEL.server ? null : createEngine(MODEL);
  let latest = 0; // lets a newer check overrule a slower, older one

  /* Flask version: ask the Python model. Single-file version: score in the browser. */
  async function score(texts) {
    if (local) return texts.map(t => { const r = local.predict(t); return { ...r, verdict: local.verdict(r) }; });
    const res = await fetch("api/predict", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ texts }) });
    if (!res.ok) throw new Error("Server error " + res.status);
    return (await res.json()).results;
  }
  const embedded = window.self !== window.top; // previews block file downloads
  if (embedded) document.querySelectorAll(".dl").forEach(b => (b.hidden = true));

  const store = {
    get() { try { return JSON.parse(localStorage.getItem("fnd-history")) || []; } catch (e) { return this.mem; } },
    set(v) { this.mem = v; try { localStorage.setItem("fnd-history", JSON.stringify(v)); } catch (e) { /* keep in memory */ } },
    mem: [],
  };
  let current = null;
  const NAMES = { FAKE: "Likely fake", REAL: "Likely real", UNSURE: "Unsure" };
  const pct = p => (p * 100).toFixed(1) + "%";
  const el = (tag, text, cls) => {
    const n = document.createElement(tag);
    if (text !== undefined) n.textContent = text;
    if (cls) n.className = cls;
    return n;
  };
  const wordList = t => t.match(/[A-Za-z']+/g) || [];

  function copy(text, button) {
    const done = ok => {
      const old = button.dataset.label || button.textContent;
      button.dataset.label = old;
      button.textContent = ok ? "Copied" : "Copy not allowed here";
      setTimeout(() => (button.textContent = old), 1500);
    };
    if (!navigator.clipboard) return done(false);
    navigator.clipboard.writeText(text).then(() => done(true), () => done(false));
  }
  function download(name, text, type) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text], { type }));
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }

  /* ---------- tabs and theme ---------- */
  const tabs = document.querySelectorAll("[data-tab]");
  tabs.forEach(t => t.addEventListener("click", () => {
    tabs.forEach(x => {
      x.setAttribute("aria-selected", String(x === t));
      $(x.dataset.tab).hidden = x !== t;
    });
    if (t.dataset.tab === "history") showHistory();
  }));
  $("theme").addEventListener("click", () => {
    const root = document.documentElement;
    const dark = root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
    root.dataset.theme = dark ? "light" : "dark";
  });

  /* ---------- single article ---------- */
  function signals(text) {
    const words = wordList(text);
    const n = words.length || 1;
    const sentences = text.split(/[.!?]+/).filter(s => s.trim()).length || 1;
    const syllables = words.reduce((s, w) => {
      const groups = w.toLowerCase().replace(/e$/, "").match(/[aeiouy]+/g);
      return s + Math.max(1, groups ? groups.length : 0);
    }, 0);
    const count = re => (text.match(re) || []).length;
    const ease = 206.835 - 1.015 * (n / sentences) - 84.6 * (syllables / n);
    return [
      ["Words", words.length],
      ["Average sentence length", (words.length / sentences).toFixed(1) + " words"],
      ["Reading ease (0 hard, 100 easy)", Math.round(Math.max(0, Math.min(100, ease)))],
      ["Exclamation marks", count(/!/g)],
      ["ALL CAPS words", words.filter(w => w.length > 3 && w === w.toUpperCase()).length],
      ["Clickbait phrases", count(/you won't believe|shocking|must see|must watch|exposed|bombshell|share before|what happens next|the truth about/gi)],
      ["Attribution phrases", count(/\b(said|says|according to|told|reported|stated)\b/gi)],
      ["Quoted passages", count(/"[^"\n]{3,}"|“[^”\n]{3,}”/g)],
    ];
  }

  function highlight(text, contributions) {
    const weight = new Map(contributions.filter(c => !c.term.includes(" ")).map(c => [c.term, c.value]));
    const strong = [...weight.values()].map(Math.abs).sort((a, b) => b - a)[29] || 0;
    const box = $("marked");
    box.textContent = "";
    text.split(/([A-Za-z]{2,})/).forEach(part => {
      const w = weight.get(part.toLowerCase());
      if (w !== undefined && Math.abs(w) >= Math.max(strong, 0.02)) box.append(el("mark", part, w > 0 ? "f" : "r"));
      else box.append(part);
    });
  }

  function report() {
    const c = current;
    return [
      "FAKE NEWS DETECTOR REPORT",
      "Date: " + new Date(c.time).toLocaleString(),
      "Verdict: " + NAMES[c.verdict],
      "Fake-style score: " + pct(c.p),
      "Strongest words: " + c.top.map(t => `${t.term} (${t.value > 0 ? "fake" : "real"})`).join(", "),
      "Note: this judges writing patterns, not facts. Verify with trusted sources.",
      "", "Article:", c.text,
    ].join("\n");
  }

  async function analyze(save) {
    const ticket = ++latest;
    const text = $("text").value.trim();
    $("msg").textContent = "";
    if (wordList(text).length < 5) {
      $("msg").textContent = "Enter at least 5 English words.";
      $("out").hidden = $("detail").hidden = true;
      $("empty").hidden = false;
      return;
    }
    let r;
    try { [r] = await score([text]); }
    catch (e) { if (ticket === latest) $("msg").textContent = "Could not reach the server. Try again."; return; }
    if (ticket !== latest) return;
    const v = r.verdict;
    const tooLittle = r.usefulWords < 15 || r.coverage < 0.5;
    current = { text, p: r.pFake, verdict: v, top: r.contributions.slice(0, 8), time: Date.now() };
    $("empty").hidden = true;
    $("out").hidden = $("detail").hidden = false;
    $("stamp").textContent = NAMES[v];
    $("stamp").className = "stamp " + v;
    $("explain").textContent = tooLittle
      ? "Too little recognisable text to judge. Paste more of the article."
      : v === "FAKE" ? "The writing resembles articles labelled fake."
      : v === "REAL" ? "The writing resembles articles labelled real."
      : "The signals are mixed. Check other sources.";
    $("needle").style.left = pct(r.pFake);
    $("pct").textContent = pct(r.pFake);

    const bars = $("bars");
    bars.textContent = "";
    const top = r.contributions.slice(0, 12);
    const max = top.length ? Math.abs(top[0].value) : 1;
    top.forEach(c => {
      const row = el("div", undefined, "bar");
      const bar = el("i", undefined, c.value > 0 ? "f" : "r");
      bar.style.width = (Math.abs(c.value) / max) * 100 + "%";
      bar.title = (c.value > 0 ? "toward fake " : "toward real ") + Math.abs(c.value).toFixed(3);
      row.append(el("span", c.term + (c.value > 0 ? " (fake)" : " (real)")), bar);
      bars.append(row);
    });
    const dl = $("signals");
    dl.textContent = "";
    signals(text).forEach(([k, val]) => dl.append(el("dt", k), el("dd", String(val))));
    highlight(text, r.contributions);

    const query = encodeURIComponent(text.split(/\n|(?<=[.!?])\s/)[0].slice(0, 120));
    const links = $("links");
    links.textContent = "";
    [["Google Fact Check", "https://toolbox.google.com/factcheck/explorer/search/" + query],
     ["Google News", "https://news.google.com/search?q=" + query],
     ["PIB Fact Check (India)", "https://www.pib.gov.in/factcheck.aspx"]].forEach(([name, url]) => {
      const a = el("a", name);
      a.href = url; a.target = "_blank"; a.rel = "noopener noreferrer";
      const li = el("li"); li.append(a); links.append(li);
    });
    if (save) store.set([current, ...store.get().filter(h => h.text !== text)].slice(0, 25));
  }

  function countWords() { $("count").textContent = wordList($("text").value).length + " words"; }
  function setText(t) { $("text").value = t; countWords(); }
  let timer;
  $("text").addEventListener("input", () => {
    countWords();
    clearTimeout(timer);
    if ($("live").checked) timer = setTimeout(() => analyze(false), 400);
  });
  $("analyze").addEventListener("click", () => analyze(true));
  $("ex-real").addEventListener("click", () => { setText(EXAMPLES.real); analyze(true); });
  $("ex-fake").addEventListener("click", () => { setText(EXAMPLES.fake); analyze(true); });
  $("clear").addEventListener("click", () => {
    clearTimeout(timer); latest++; setText(""); current = null;
    $("out").hidden = $("detail").hidden = true; $("empty").hidden = false; $("msg").textContent = "";
  });
  function readFile(input, then, msg) {
    input.addEventListener("change", () => {
      const f = input.files[0];
      input.value = "";
      if (!f) return;
      if (f.size > 2e6) { $(msg).textContent = "File is larger than 2 MB."; return; }
      f.text().then(then, () => ($(msg).textContent = "Could not read that file."));
    });
  }
  readFile($("txtfile"), t => { setText(t); analyze(true); }, "msg");
  $("copyrep").addEventListener("click", e => copy(report(), e.currentTarget));
  $("dlrep").addEventListener("click", () => download("news-report.txt", report(), "text/plain"));

  /* ---------- batch ---------- */
  function parseCSV(s) {
    const rows = [[]];
    let field = "", quoted = false;
    for (let i = 0; i < s.length; i++) {
      const c = s[i];
      if (quoted) {
        if (c === '"' && s[i + 1] === '"') { field += '"'; i++; }
        else if (c === '"') quoted = false;
        else field += c;
      } else if (c === '"' && field === "") quoted = true;
      else if (c === ",") { rows[rows.length - 1].push(field); field = ""; }
      else if (c === "\n") { rows[rows.length - 1].push(field); field = ""; rows.push([]); }
      else if (c !== "\r") field += c;
    }
    rows[rows.length - 1].push(field);
    if (quoted) throw new Error("A quoted field is never closed.");
    return rows.filter(r => r.some(x => x.trim()));
  }
  const cell = v => {
    let s = String(v);
    if (/^[=+\-@]/.test(s)) s = "'" + s; // stop spreadsheet formula injection
    return '"' + s.replace(/"/g, '""') + '"';
  };
  let results = "";
  async function runBatch() {
    $("batchmsg").textContent = "";
    $("batchout").hidden = true;
    let rows;
    try { rows = parseCSV($("csv").value.replace(/^\uFEFF/, "")); }
    catch (e) { $("batchmsg").textContent = e.message; return; }
    const head = (rows.shift() || []).map(h => h.trim().toLowerCase());
    const ti = head.indexOf("text"), hi = head.indexOf("title"), li = head.indexOf("label");
    if (ti < 0 || !rows.length) { $("batchmsg").textContent = "The CSV needs a header row with a text column, then at least one row."; return; }
    if (rows.length > 500) { $("batchmsg").textContent = "Limit is 500 rows per run."; return; }
    const texts = rows.map(r => ((hi >= 0 ? r[hi] || "" : "") + " " + (r[ti] || "")).trim());
    let scored_rows;
    try { scored_rows = await score(texts); }
    catch (e) { $("batchmsg").textContent = "Could not reach the server, or the file is too large."; return; }
    const body = $("rows");
    body.textContent = "";
    const tally = { FAKE: 0, REAL: 0, UNSURE: 0 };
    let right = 0, scored = 0;
    const out = [["title", "verdict", "fake_score", "label"].join(",")];
    rows.forEach((r, i) => {
      const title = (hi >= 0 && r[hi]) || (r[ti] || "").slice(0, 80);
      const res = scored_rows[i];
      const v = res.verdict;
      const label = li >= 0 ? (r[li] || "").trim().toUpperCase() : "";
      tally[v]++;
      if (v !== "UNSURE" && (label === "FAKE" || label === "REAL")) { scored++; if (label === v) right++; }
      const tr = el("tr");
      tr.append(el("td", i + 1), el("td", title, "title"), el("td", NAMES[v], v), el("td", pct(res.pFake)), el("td", label || "-"));
      body.append(tr);
      out.push([cell(title), v, res.pFake.toFixed(4), cell(label)].join(","));
    });
    results = out.join("\n");
    $("summary").textContent = `${rows.length} checked: ${tally.REAL} real, ${tally.FAKE} fake, ${tally.UNSURE} unsure.` +
      (scored ? ` ${right} of ${scored} decided rows match their label.` : "");
    $("batchout").hidden = false;
  }
  $("run").addEventListener("click", runBatch);
  $("sample").addEventListener("click", () => ($("csv").value = EXAMPLES.csv));
  readFile($("csvfile"), t => { $("csv").value = t; runBatch(); }, "batchmsg");
  $("copycsv").addEventListener("click", e => copy(results, e.currentTarget));
  $("dlcsv").addEventListener("click", () => download("results.csv", results, "text/csv"));

  /* ---------- history ---------- */
  function showHistory() {
    const items = store.get();
    const n = k => items.filter(h => h.verdict === k).length;
    $("stats").textContent = items.length ? `${n("REAL")} real, ${n("FAKE")} fake, ${n("UNSURE")} unsure` : "No checks yet.";
    const list = $("hist");
    list.textContent = "";
    items.forEach(h => {
      const b = el("button");
      b.type = "button";
      b.append(el("strong", `${NAMES[h.verdict]} ${pct(h.p)} `, h.verdict), h.text.slice(0, 110));
      b.addEventListener("click", () => { setText(h.text); analyze(false); tabs[0].click(); });
      const li = el("li"); li.append(b); list.append(li);
    });
  }
  $("wipe").addEventListener("click", () => { store.set([]); showHistory(); });

  /* ---------- model report ---------- */
  const m = MODEL.metrics;
  $("data").textContent = `${m.fake + m.real} articles (${m.real} real, ${m.fake} fake). ${m.train_size} used for training, ${m.test_size} held back for testing. "Fake" is the positive class.`;
  m.models.forEach(x => {
    const tr = el("tr");
    tr.append(el("td", x.name + (x.name === m.served ? " (used)" : "")), el("td", `${pct(x.cv_accuracy)} ± ${pct(x.cv_std)}`),
      ...["accuracy", "precision", "recall", "f1"].map(k => el("td", pct(x[k]))));
    $("models").append(tr);
  });
  const cm = m.models.find(x => x.name === m.served).confusion;
  ["Actually real", "Actually fake"].forEach((name, i) => {
    const tr = el("tr");
    tr.append(el("th", name), el("td", cm[i][0]), el("td", cm[i][1]));
    $("cm").append(tr);
  });
})();
