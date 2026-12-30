# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright"]
# ///
"""通信しない版を4人分の画面で遊びきり、勝敗が4人とも一致するか確かめる。"""
import json
from collections import Counter
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PAGE = next(p for p in (ROOT / "offline.html", ROOT / "index.html") if p.exists())
READ = {t["word"]: (t["readings"] or [t["word"]])[0]
        for pair in json.loads((ROOT / "data/topics.json").read_text(encoding="utf-8")) for t in pair}
NAMES = ["さくら", "<b>けん", "みお", "ゆう"]


def play(browser, votes, revotes=None, guess=None):
    """votes は 'wolf' / 'citizen' / 'tie'。guess は 'right' / 'wrong'。"""
    pages, errors = [], []
    for i in range(4):
        q = browser.new_context(viewport={"width": 360, "height": 800}).new_page()
        q.on("pageerror", lambda e: errors.append(str(e)))
        q.goto(PAGE.as_uri())
        q.fill("#code", "よるのもり")
        for j, n in enumerate(NAMES):
            q.fill(f"#name{j}", n)
        q.click(f"#n{i}")
        q.click("#start")
        q.click("#card")
        pages.append(q)
    words = [q.inner_text("#word") for q in pages]
    citizen, wolf_word = [w for w, _ in Counter(words).most_common()]
    wolf = words.index(wolf_word)
    assert Counter(words)[citizen] == 3
    assert len({q.inner_text("#check") for q in pages}) == 1

    def cast(kind):
        target = {"wolf": wolf, "citizen": (wolf + 1) % 4}.get(kind)
        codes = []
        for i, q in enumerate(pages):
            to = [1, 0, 1, 0][i] if target is None else target
            if to == i:
                to = next(x for x in range(4) if x not in (i, wolf))
            q.click(f"#p{to}")
            q.click("#cast")
            codes.append(q.inner_text(".mine strong"))
        for i, q in enumerate(pages):
            for j, x in enumerate(x for x in range(4) if x != i):
                q.fill(f"#c{j}", codes[x])
            q.click("#count")

    cast(votes)
    if revotes:
        for q in pages:
            q.click("#again")
        cast(revotes)
    if guess:
        for q in pages:
            q.fill("#guess", READ[citizen] if guess == "right" else "ちがう")
            q.click("#gf button")
            q.click("#bye", timeout=15000)
    results = {q.inner_text("#ballot") for q in pages}
    assert len(results) == 1, results
    assert not errors, errors
    assert all(q.evaluate("document.documentElement.scrollWidth") <= 360 for q in pages)
    return results.pop()


with sync_playwright() as p:
    b = p.chromium.launch()
    for label, args, expect in [
        ("ウルフ指名・正解", ("wolf", None, "right"), "大当たり"),
        ("ウルフ指名・不正解", ("wolf", None, "wrong"), "市民3人の勝ち"),
        ("市民を指名", ("citizen",), "ウルフの勝ち"),
        ("同数が2回", ("tie", "tie"), "2回続けて"),
        ("同数のあと指名・正解", ("tie", "wolf", "right"), "大当たり"),
    ]:
        assert expect in play(b, *args), label
        print("OK", label)
    b.close()
