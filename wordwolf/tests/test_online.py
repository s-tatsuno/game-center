# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright"]
# ///
"""通信版を3〜6人分の画面で遊びきる。先にエミュレーターを動かしておく（README参照）。"""
import json
import sys
import threading
import traceback
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent.parent
READ = {t["word"]: (t["readings"] or [t["word"]])[0]
        for pair in json.loads((ROOT / "wordwolf/data/topics.json").read_text(encoding="utf-8")) for t in pair}
NAMES = ["さくら", "<b>けん", "みお", "ゆう", "そら", "りく"]
TIE = {3: [1, 2, 0], 4: [1, 0, 1, 0], 5: [1, 0, 1, 0, 2], 6: [1, 0, 1, 0, 2, 3]}


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


class Table:
    def __init__(self, browser, port, n):
        self.n, self.errors, self.pages = n, [], []
        url = f"http://127.0.0.1:{port}/wordwolf/index.html?emu"
        for i in range(n):
            q = browser.new_context(viewport={"width": 360, "height": 800}).new_page()
            q.set_default_timeout(15000)
            q.on("pageerror", lambda e: self.errors.append(str(e)))
            q.goto(url)
            q.fill("#name", NAMES[i])
            if i == 0:
                q.click(f"#nums [data-num='{n}']")
            q.click("#enter")
            q.wait_for_selector("#url")
            url = q.input_value("#url")
            self.pages.append(q)
        self.url = url

    def every(self, text):
        for q in self.pages:
            q.wait_for_function("t => document.querySelector('#stage').textContent.includes(t)", arg=text)
            assert q.evaluate("document.documentElement.scrollWidth") <= 360, text
        assert not self.errors, self.errors

    def deal(self, by=(0,)):
        """by の全員がほぼ同時に押す。"""
        for q in self.pages:
            q.wait_for_selector("[data-do=deal]:enabled")
        for i in by:
            self.pages[i].evaluate("document.querySelector('[data-do=deal]')?.click()")
        self.every("お題は言わずに")
        self.words = []
        for q in self.pages:
            q.click("#card")
            q.wait_for_function("!['お題を見る', '……'].includes(document.querySelector('#word').textContent)")
            self.words.append(q.inner_text("#word"))
        self.citizen, wolf_word = [w for w, _ in Counter(self.words).most_common()]
        self.wolf = self.words.index(wolf_word)
        assert Counter(self.words)[self.citizen] == self.n - 1

    def vote(self, kind, by=(0,)):
        for i in by:
            self.pages[i].evaluate("document.querySelector('[data-do=vote]')?.click()")
        self.every("ウルフだと思う人")
        target = {"wolf": self.wolf, "citizen": (self.wolf + 1) % self.n}.get(kind)
        for i, q in enumerate(self.pages):
            to = TIE[self.n][i] if target is None else target
            if to == i:
                to = next(x for x in range(self.n) if x not in (i, self.wolf))
            q.click(f"[data-to='{to}']")
            q.click("[data-do=cast]")

    def guess(self, text):
        self.every("はウルフでした")
        for i, q in enumerate(self.pages):
            assert q.locator("#guess").count() == (i == self.wolf), "入力できるのはウルフだけ"
            assert i == self.wolf or self.citizen not in q.inner_text("#stage")
        q = self.pages[self.wolf]
        q.fill("#guess", text)
        q.click("#gf button")
        for q in self.pages:
            q.wait_for_selector("#fx:not([hidden])")
        for q in self.pages:
            q.click("#bye")

    def end(self, text):
        self.every(text)
        self.every("ウルフは")
        assert not any(q.locator("#stage b").count() for q in self.pages), "名前がタグとして入っている"


def rounds(b, port, n):
    t = Table(b, port, n)
    t.deal(by=range(n)); t.vote("wolf", by=range(n)); t.guess(READ[t.citizen]); t.end("大当たり")
    t.deal(by=range(n)); t.vote("wolf"); t.guess("ちがう"); t.end(f"市民{n - 1}人の勝ち")
    t.deal(); t.vote("citizen"); t.end("は市民でした")
    t.deal(); t.vote("tie"); t.every("最多票が並びました")
    t.pages[1].click("[data-do=again]"); t.every("延長の話し合い"); t.vote("tie"); t.end("2回続けて")
    t.deal(); t.vote("tie"); t.every("最多票が並びました")
    t.pages[1].click("[data-do=again]"); t.every("延長の話し合い"); t.vote("wolf")
    t.guess(READ[t.citizen]); t.end("大当たり")
    return f"{n}人 5通り（同時押しを含む）"


def trouble(b, port, _):
    t = Table(b, port, 3)
    late = b.new_context().new_page()
    late.goto(t.url); late.wait_for_selector("text=満席です")
    # お題の一覧を読むのが遅い端末が先に押しても、別の人が配った回を邪魔しない
    slow, held = t.pages[2], []
    slow.route("**/topics.json", lambda r: held.append(r))
    slow.click("[data-do=deal]")
    t.deal(by=(1,))
    slow.evaluate("() => { window.closed = 0; new MutationObserver(() => { if (!document.querySelector('#card').classList.contains('open')) window.closed++ }).observe(document.querySelector('#card'), { attributes: true }) }")
    assert held, "お題の一覧を読みに行っていない"
    held[0].continue_()
    slow.wait_for_timeout(1500)
    assert slow.evaluate("window.closed") == 0 and slow.inner_text("#word") == t.words[2], "開いたカードが閉じた"
    late.wait_for_selector("text=ゲームの途中です")
    # 1人が時間を変えると全員に伝わり、残り1分以下では縮められない
    def clock(start):
        for x in t.pages:
            x.wait_for_function("s => document.querySelector('#clock').textContent.startsWith(s)", arg=start)
    t.pages[1].click("[data-do=minus]"); clock("1:")
    t.pages[2].click("[data-do=plus]"); clock("2:")
    t.pages[0].click("[data-do=minus]"); clock("1:")
    t.pages[0].click("[data-do=minus]"); clock("0:")
    assert all(x.is_disabled("#minus") for x in t.pages)
    t.pages[0].click("[data-do=plus]"); clock("1:")
    # 再読み込みしても同じ席と同じお題に戻る
    q = t.pages[1]
    q.reload(); q.wait_for_selector("#card"); q.click("#card")
    q.wait_for_function("w => document.querySelector('#word').textContent === w", arg=t.words[1])
    # 通信が切れて戻る
    q.context.set_offline(True); q.wait_for_timeout(300); q.context.set_offline(False)
    # 投票中の再読み込み
    t.pages[0].click("[data-do=vote]"); t.every("ウルフだと思う人")
    t.pages[0].click("[data-to='1']"); t.pages[0].click("[data-do=cast]")
    t.pages[0].wait_for_selector("text=投票しました")
    t.pages[0].reload(); t.pages[0].wait_for_selector("text=投票しました")
    # 1人が閉じたら切断中になり、中止して席を空け、待っていた人が入る
    t.pages[2].context.close(); gone = t.pages.pop()
    t.every("切断中")
    t.pages[0].click("#stopRound"); t.pages[0].click("#stopRound"); t.every("このURLを送って")
    t.pages[1].click("[data-kick='2']")
    late.fill("#name", "りく"); late.click("#enter"); late.wait_for_selector("#url")
    late.set_viewport_size({"width": 360, "height": 800}); t.pages.append(late)
    t.deal(); t.vote("citizen"); t.end("は市民でした")
    # 時間切れで自動的に投票へ進む
    for q in t.pages:
        q.wait_for_selector("[data-do=deal]:enabled")
    t.pages[0].evaluate("() => { const f = Date.now; Date.now = () => f() - 177000 }")
    t.deal(); t.every("ウルフだと思う人")
    t.pages[0].click("#stopRound"); t.pages[0].click("#stopRound"); t.every("このURLを送って")
    t.pages[0].click("#close"); t.pages[0].click("#close")
    for q in t.pages:
        q.wait_for_selector("text=部屋は解散しました")
    assert not t.errors, t.errors
    return "満席・途中参加・再読み込み・切断・中止・交代・時間切れ・解散"


def run(job):
    f, port, n = job
    with sync_playwright() as p:
        b = p.chromium.launch()
        try:
            return f(b, port, n)
        except Exception as e:
            seen = [q.evaluate("[document.querySelector('#title').textContent, document.querySelector('#stage').innerText, document.querySelector('#err').textContent].join(' | ')")
                    for c in b.contexts for q in c.pages]
            raise AssertionError(str(e)[:300] + "\n" + traceback.format_exc()[-500:] + "\n画面: " + "\n画面: ".join(seen)) from None
        finally:
            b.close()


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(ROOT)))
    port = server.server_address[1]
    jobs = [(rounds, port, n) for n in (3, 4, 5, 6)] + [(trouble, port, 0)]
    with ProcessPoolExecutor(5) as ex:
        fs = [ex.submit(run, j) for j in jobs]
        threading.Thread(target=server.serve_forever, daemon=True).start()
        bad = 0
        for j, f in zip(jobs, fs):
            try:
                print("OK", f.result(), flush=True)
            except Exception as e:
                bad = 1
                print("NG", j[0].__name__, j[2], str(e)[:2500], flush=True)
    server.shutdown()
    sys.exit(bad)
