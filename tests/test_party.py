# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright"]
# ///
"""「こころのものさし」「いっせーの」を3〜6人分の画面で遊びきる。先にエミュレーターを動かしておく。"""
import sys
import threading
import traceback
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
NAMES = ["さくら", "<b>けん", "みお", "ゆう", "そら", "りく"]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


class Table:
    def __init__(self, browser, origin, game, n, query="?emu"):
        self.n, self.errors, self.pages, self.browser = n, [], [], browser
        url = f"{origin}/{game}/index.html{query}"
        for i in range(n):
            q = self.page()
            q.goto(url)
            q.fill("#name", NAMES[i])
            if i == 0:
                q.click(f"#nums [data-num='{n}']")
            q.click("#enter")
            q.wait_for_selector("#url")
            url = q.input_value("#url")
            self.pages.append(q)
        self.url = url

    def page(self):
        q = self.browser.new_context(viewport={"width": 360, "height": 800}).new_page()
        q.set_default_timeout(20000)
        q.on("pageerror", lambda e: self.errors.append(str(e)))
        return q

    def every(self, text):
        for q in self.pages:
            q.wait_for_function("t => document.querySelector('#stage').textContent.includes(t)", arg=text)
            assert q.evaluate("document.documentElement.scrollWidth") <= 360, "横にはみ出した: " + text
            assert not q.locator("#stage b b, #stage span b:not(.scale b)").count(), "名前がタグとして入っている"
        assert not self.errors, self.errors

    def press(self, do, by=(0,)):
        """by の全員がほぼ同時に押す。"""
        self.pages[by[0]].wait_for_selector(f"[data-do={do}]:enabled")
        for i in by:
            self.pages[i].evaluate("d => document.querySelector(`[data-do=${d}]:enabled`)?.click()", do)


def numbers(t):
    """全員の手札。{(席, 何枚目): 数字}"""
    out = {}
    for i, q in enumerate(t.pages):
        q.wait_for_function("[...document.querySelectorAll('.hand b')].every(e => /^[0-9]+$/.test(e.textContent)) && document.querySelector('.hand b')")
        out |= {(i, k): int(x) for k, x in enumerate(q.locator(".hand b").all_inner_texts())}
    return out


def on_table(q, n):
    q.wait_for_function("n => document.querySelectorAll('.line .card').length === n", arg=n)


def arrange(t, want):
    """want の順に並ぶよう、1枚ずつ置く。"""
    done = []
    for c in sorted(want):
        done = [x for x in want if x in done or x == c]
        i, k = c
        q = t.pages[i]
        on_table(q, len(done) - 1)
        q.click(f".hand [data-v='{k}']")
        q.wait_for_selector(f".hand [data-v='{k}'][aria-pressed=true]")
        q.click(f"[data-do=place][data-v='{done.index(c)}']")
        on_table(q, len(done))
    names = [NAMES[i] for i, _ in want]
    for q in t.pages:
        q.wait_for_function("w => [...document.querySelectorAll('.line .card span')].map(e => e.textContent.replace('（あなた）', '')).join() === w", arg=",".join(names))


def monosashi(b, origin, n, query="?emu"):
    size = {3: 3, 4: 1, 5: 2, 6: 3}[n]
    t = Table(b, origin, "monosashi", n, query)
    assert t.pages[1].locator("[data-do=cards][aria-pressed=true]").inner_text() == "2枚"
    t.pages[1].click(f"[data-do=cards][data-v='{size}']")
    for x in t.pages:
        x.wait_for_selector(f"[data-do=cards][data-v='{size}'][aria-pressed=true]")
    t.press("start", range(n)); t.every("あなたのカード")
    v = numbers(t); assert len(v) == n * size
    # 入力の途中でほかの人が動いても、入力欄が作り直されない
    q = t.pages[0]
    q.click("#hint"); q.keyboard.type("よなかの"); q.evaluate("document.querySelector('#hint').keep = true")
    # 送信が終わる前に次のボタンを押しても、操作が消えない
    t.pages[1].fill("#hint", "<i>ねこ")
    t.pages[1].evaluate("() => { document.querySelector('#hf').requestSubmit(); document.querySelector('[data-do=place]').click() }")
    t.every("ねこ")
    for x in t.pages:
        on_table(x, 1)
    q.keyboard.type("おと")
    assert q.evaluate("document.querySelector('#hint').keep && document.activeElement.id === 'hint'"), "入力欄が作り直された"
    q.press("#hint", "Enter")
    if size > 1:
        # 1枚目を送っている間に、2枚目を同じ位置へ置いても消えない
        q.evaluate("""() => { const tap = s => document.querySelector(s).click();
            tap("[data-do=place][data-v='0']"); tap(".hand [data-v='1']"); tap("[data-do=place][data-v='0']") }""")
        for x in t.pages:
            on_table(x, 3)
        q.click(".hand [data-v='0']")
        # 置いたら次のカードに移る。カードを切り替えても、たとえは混ざらない
        t.pages[1].wait_for_selector(".hand [data-v='1'][aria-pressed=true]"); assert t.pages[1].input_value("#hint") == ""
        q.click(".hand [data-v='1']"); assert q.input_value("#hint") == ""
        q.fill("#hint", "いぬ"); q.press("#hint", "Enter")
        q.click(".hand [data-v='0']"); assert q.input_value("#hint") == "よなかのおと"
        q.click(".hand [data-v='1']"); assert q.input_value("#hint") == "いぬ"
        t.pages[1].click(".line .own button"); t.pages[1].wait_for_selector(".hand [data-v='0'][aria-pressed=true]")
    # いったん配り直して、正しい順に並べる
    t.press("skip", range(n))
    for x in t.pages:
        on_table(x, 0)
    t.every("あなたのカード"); assert q.input_value("#hint") == ""
    v = numbers(t)
    arrange(t, sorted(v, key=lambda c: (v[c], c)))
    t.pages[0].reload(); t.pages[0].wait_for_selector(".hand"); assert numbers(t) == v, "読み込み直したら数字が変わった"
    for x, page in enumerate(t.pages):
        shown = page.locator(".line .card:not(.own) b").all_inner_texts()
        assert set(shown) == {"？"} and len(shown) == (n - 1) * size, "ほかの人の数字が見えている"
    t.press("open", range(n)); t.every("大成功")
    assert [int(x) for x in t.pages[0].locator(".line .card b").all_inner_texts()] == sorted(v.values())
    t.press("next", range(n)); t.every("1回遊んで1回成功")
    # 逆順に並べて失敗する。全部同じ数字のときだけは成功になる
    for x in t.pages:
        on_table(x, 0)
    v = numbers(t); worst = sorted(v, key=lambda c: (-v[c], c)); arrange(t, worst)
    miss = sum(v[a] > v[c] for a, c in zip(worst, worst[1:]))
    t.press("open"); t.every(f"逆になったところが{miss}か所" if miss else "大成功")
    t.press("next"); t.every(f"2回遊んで{1 if miss else 2}回成功")
    finish(t)
    return f"こころのものさし {n}人・{size}枚"


def isseno(b, origin, n, query="?emu"):
    t = Table(b, origin, "isseno", n, query)

    def answer(words):
        t.every("みんなが書きそうな答え")
        for i, (q, w) in enumerate(zip(t.pages, words)):
            q.fill("#ans", w); q.click("#af button")
            if i < t.n - 1:
                q.wait_for_selector("text=出しました")
                assert not any(w in x.inner_text("#stage") for x in t.pages if x is not q), "開く前に答えが見えた"
    t.press("start", range(n)); answer((["サーモン", "さーもん", "さもん"] * 2)[:n]); t.every("全員一致！")
    t.press("next", range(n)); t.every("1回遊んで1回成功")
    answer((["鮭", "さけ", "鮭", "鮭", "<b>梅", "鮭"])[:n]); t.every("おしい！")
    t.pages[1].click("[data-do=ok]"); t.every("全員一致！")
    t.press("next"); t.every("2回遊んで2回成功")
    # お題が変わる直前に出した答えは、新しいお題に送られない
    before = t.pages[0].inner_text(".ask")
    t.pages[0].fill("#ans", "まえのこたえ")
    t.pages[0].evaluate("() => { document.querySelector('[data-do=skip]').click(); document.querySelector('#af').requestSubmit() }")
    for x in t.pages:
        x.wait_for_function("b => document.querySelector('.ask').textContent !== b", arg=before)
    t.pages[0].wait_for_timeout(500)
    assert "出しました" not in t.pages[0].inner_text("#stage"), "前のお題の答えが送られた"
    answer([f"ばらばら{'あいうえおか'[i]}" for i in range(n)]); t.every("みんなバラバラ")
    t.press("next"); t.every("3回遊んで2回成功")
    finish(t)
    return f"いっせーの {n}人"


def finish(t):
    """途中参加、切断、交代、解散。"""
    late = t.page(); late.goto(t.url); late.wait_for_selector("text=ゲームの途中です")
    gone = t.pages.pop(); gone.context.close(); t.every("切断中")
    t.pages[0].click("#abort"); t.pages[0].click("#abort"); t.every("このURLを送って")
    t.pages[0].click(f"[data-do=kick][data-v='{t.n - 1}']")
    late.fill("#name", "あと"); late.click("#enter"); late.wait_for_selector("#url"); t.pages.append(late)
    t.press("start"); t.every("お題を変えて" if "monosashi" in t.url else "といえば？")
    t.pages[0].click("#abort"); t.pages[0].click("#abort"); t.every("このURLを送って")
    t.pages[0].click("#close"); t.pages[0].click("#close")
    for q in t.pages:
        q.wait_for_selector("text=部屋は解散しました")
    assert not t.errors, t.errors


def run(job):
    name, origin, n = job
    with sync_playwright() as p:
        b = p.chromium.launch()
        try:
            return globals()[name](b, origin, n)
        except Exception as e:
            seen = [q.evaluate("(document.querySelector('#stage')?.innerText || document.querySelector('main')?.innerText || '').replace(/\\n+/g, ' / ').slice(0, 400)") for c in b.contexts for q in c.pages]
            raise AssertionError(str(e)[:300] + "\n" + "".join(l for l in traceback.format_exc().splitlines(True) if "test_party.py" in l) + "画面: " + "\n画面: ".join(seen)) from None
        finally:
            b.close()


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(ROOT)))
    origin = f"http://127.0.0.1:{server.server_address[1]}"
    jobs = [(g, origin, n) for g in ("monosashi", "isseno") for n in (3, 4, 5, 6)]
    with ProcessPoolExecutor(8) as ex:
        fs = [ex.submit(run, j) for j in jobs]
        threading.Thread(target=server.serve_forever, daemon=True).start()
        bad = 0
        for j, f in zip(jobs, fs):
            try:
                print("OK", f.result(), flush=True)
            except Exception as e:
                bad = 1
                print("NG", j[0], j[2], str(e)[:2500], flush=True)
    server.shutdown()
    sys.exit(bad)
