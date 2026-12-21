"""End-to-end check of every feature in the built page."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
fails = []


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        fails.append(name)


with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(accept_downloads=True, viewport={"width": 1200, "height": 900})
    ctx.grant_permissions(["clipboard-read", "clipboard-write"])
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: m.type == "error" and "ERR_" not in m.text and errors.append(m.text))
    pg.goto(sys.argv[1] if len(sys.argv) > 1 else (ROOT / "docs" / "index.html").as_uri())
    t = lambda s: pg.locator(s).inner_text()
    clip = lambda: pg.evaluate("navigator.clipboard.readText()")

    plain_click = pg.click

    def click(selector):  # give the Flask version time to answer
        plain_click(selector)
        pg.wait_for_timeout(350)

    pg.click = click
    pg.click("#analyze")
    check("empty input rejected", "at least 5" in t("#msg") and pg.is_hidden("#out"))
    pg.click("#ex-real")
    check("real example verdict", t("#stamp").lower() == "likely real")
    pg.click("#ex-fake")
    check("fake example verdict", t("#stamp").lower() == "likely fake")
    check("word bars", pg.locator(".bar").count() == 12)
    check("style signals", pg.locator("#signals dt").count() == 8)
    check("highlighting", pg.locator("#marked mark").count() > 5)
    check("three verify links", pg.locator("#links a").count() == 3)
    pg.wait_for_timeout(700)
    at = pg.evaluate("(document.getElementById('needle').offsetLeft+2)/document.querySelector('.meter').clientWidth")
    check("needle matches score", abs(at * 100 - float(t("#pct").rstrip("%"))) < 1)
    pg.screenshot(path=str(ROOT / "tests" / "desktop.png"))
    pg.click("#copyrep")
    check("copy report", "Likely fake" in clip())
    with pg.expect_download() as d:
        pg.click("#dlrep")
    check("download report", "REPORT" in Path(d.value.path()).read_text())
    pg.fill("#text", "The minister opened a new bridge today in town.")
    pg.click("#analyze")
    check("short text is unsure", t("#stamp").lower() == "unsure")
    pg.fill("#text", "<img src=x onerror=window.hacked=1> " * 3 + "one two three four five six")
    pg.click("#analyze")
    check("HTML in input is not executed", pg.evaluate("!window.hacked"))
    pg.click("#clear")
    check("clear", pg.input_value("#text") == "" and pg.is_hidden("#out"))
    pg.check("#live")
    pg.type("#text", "The senator said on the record that lawmakers will vote")
    pg.wait_for_timeout(700)
    check("check while typing", pg.is_visible("#out"))
    pg.uncheck("#live")
    pg.set_input_files("#txtfile", files=[{"name": "a.txt", "mimeType": "text/plain", "buffer": b"Officials said the committee will meet next week to review the budget."}])
    pg.wait_for_timeout(300)
    check("txt upload", pg.input_value("#text").startswith("Officials"))

    pg.click('[data-tab="batch"]')
    pg.click("#run")
    check("batch rejects empty", "text column" in t("#batchmsg"))
    pg.fill("#csv", 'text\n"never closed')
    pg.click("#run")
    check("batch rejects broken CSV", "never closed" in t("#batchmsg"))
    pg.click("#sample")
    pg.click("#run")
    check("batch rows", pg.locator("#rows tr").count() == 3)
    check("batch summary", "1 real, 1 fake, 1 unsure" in t("#summary") and "2 of 2" in t("#summary"))
    pg.click("#copycsv")
    check("copy results", clip().startswith("title,verdict"))
    with pg.expect_download() as d:
        pg.click("#dlcsv")
    check("download CSV", len(Path(d.value.path()).read_text().splitlines()) == 4)
    pg.set_input_files("#csvfile", files=[{"name": "a.csv", "mimeType": "text/csv", "buffer": b'\xef\xbb\xbftitle,text\n"=1+1","Hello, ""world"""\n'}])
    pg.wait_for_timeout(300)
    check("CSV upload with quotes and BOM", pg.locator("#rows tr").count() == 1)
    pg.click("#copycsv")
    check("formula injection blocked", "\"'=1+1\"" in clip())

    pg.click('[data-tab="history"]')
    n = pg.locator("#hist li").count()
    check("history saved", n >= 3)
    pg.reload()
    pg.click('[data-tab="history"]')
    check("history survives reload", pg.locator("#hist li").count() == n)
    pg.locator("#hist button").first.click()
    pg.wait_for_timeout(350)
    check("history reopens article", pg.is_visible("#check") and pg.is_visible("#out"))
    pg.click('[data-tab="history"]')
    pg.click("#wipe")
    check("delete history", pg.locator("#hist li").count() == 0)
    pg.click('[data-tab="report"]')
    check("model table", pg.locator("#models tr").count() == 3)
    check("confusion matrix", pg.locator("#cm tr").count() == 2)
    pg.click('[data-tab="about"]')
    check("how it works", pg.is_visible("#about"))
    before = pg.evaluate("getComputedStyle(document.body).backgroundColor")
    pg.click("#theme")
    check("theme switch", before != pg.evaluate("getComputedStyle(document.body).backgroundColor"))

    pg.set_viewport_size({"width": 390, "height": 800})
    for tab in ["check", "batch", "history", "report", "about"]:
        pg.click(f'[data-tab="{tab}"]')
        if tab == "check":
            pg.click("#ex-fake")
            pg.screenshot(path=str(ROOT / "tests" / "phone.png"))
        check(f"no sideways scroll on phone: {tab}", pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
    check("no JavaScript errors", not errors)
    if errors:
        print(errors)
    b.close()

print(f"\n{len(fails)} failures")
raise SystemExit(bool(fails))
