"""「こころのものさし」「いっせーの」のルールのテスト。エミュレーターを動かしてから実行する: python3 tests/test_party_rules.py"""

import base64, json, time, urllib.error, urllib.request

BASE, PROJECT = "http://127.0.0.1:9000", "demo-game-center"
count = 0


def token(uid):
    enc = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).rstrip(b"=").decode()
    t = int(time.time())
    return enc({"alg": "none", "typ": "JWT"}) + "." + enc({"sub": uid, "user_id": uid, "aud": PROJECT, "iss": f"https://securetoken.google.com/{PROJECT}",
        "iat": t, "exp": t + 3600, "auth_time": t, "firebase": {"sign_in_provider": "anonymous", "identities": {}}}) + "."


def check(game, secret, bad_secrets, publics, extra={}):
    room = "p" + format(int(time.time() * 1000), "011d")[-11:]

    def call(uid, method, path, body=None):
        url = f"{BASE}/{game}/{room}{'/' + path if path else ''}.json?ns={PROJECT}-default-rtdb" + (f"&auth={token(uid)}" if uid else "")
        try:
            urllib.request.urlopen(urllib.request.Request(url, method=method, data=None if body is None else json.dumps(body).encode()), timeout=10)
            return True
        except urllib.error.HTTPError as e:
            assert e.code in (401, 403), (e.code, e.read())
            return False

    def expect(want, uid, method, path, body, label):
        global count
        assert call(uid, method, path, body) == want, f"{game}: {'許可' if want else '拒否'}されるはず: {label}"
        count += 1

    ok = lambda u, b, l: expect(True, u, "PATCH", "", b, l)
    no = lambda u, b, l: expect(False, u, "PATCH", "", b, l)
    reads = lambda u, p, want, l: expect(want, u, "GET", p, None, l)
    meta = lambda phase, r, done=0, wins=0, **k: {"meta": {"num": 3, "round": r, "phase": phase, "done": done, "wins": wins, **extra, **k}}
    seat = lambda i, u: {f"seats/{i}": u, f"names/{i}": "な"}
    now = lambda: int(time.time() * 1000)
    answer = lambda r, i, v=secret: {f"secret/{r}/{i}": v} | {f"{k}/{r}/{i}": x for k, x in publics.items()}

    new = {"info": {"host": "u0", "createdAt": {".sv": "timestamp"}}} | meta("lobby", 0) | seat(0, "u0")
    no(None, new, "ログインなしで部屋を作る")
    ok("u0", new, "部屋を作る")
    no("x", new, "部屋を乗っ取る")
    no("u1", seat(0, "u1"), "埋まった席を奪う")
    no("u1", seat(3, "u1"), "人数を超えて座る")
    ok("u1", seat(1, "u1"), "座る")
    no("u0", meta("play", 1), "そろう前に始める")
    ok("u2", seat(2, "u2"), "座る")
    no("x", meta("play", 1), "部屋の外から始める")
    no("u0", meta("play", 2), "回を飛ばす")
    no("u0", meta("play", 1, 5, 5), "成績をごまかして始める")
    no("u0", answer(0, 0), "始まる前に書く")
    ok("u0", meta("play", 1), "始める")
    no("u1", meta("play", 1), "二重に始める")
    no("x", seat(3, "x"), "途中で参加する")
    no("u0", answer(1, 1), "他人の分を書く")
    no("u0", answer(2, 0), "先の回を書く")
    for b in bad_secrets:
        no("u0", answer(1, 0, b), f"おかしな値 {str(b)[:12]}")
    ok("u0", answer(1, 0), "自分の分を書く")
    no("u0", answer(1, 0), "秘密を書き換える")
    ok("u1", answer(1, 1), "自分の分を書く")
    reads("u0", "secret/1/0", True, "自分の秘密")
    for p in ("secret/1/1", "secret/1", "secret", ""):
        reads("u0", p, False, "開く前の " + (p or "部屋全体"))
    for k in publics:
        reads("u0", f"{k}/1", True, k)
        reads("x", f"{k}/1", False, "部屋の外から " + k)
    reads("x", "names", False, "部屋の外から名前")
    no("u0", meta("open", 1, startAt=now()), "全員そろう前に開く")
    if extra:
        no("u2", {"place/1/2/2": 5}, "枚数を超えて置く")
        ok("u2", {"secret/1/2": secret, "place/1/2/0": 5}, "1枚だけ置く")
        no("u0", meta("open", 1, startAt=now()), "1枚足りないまま開く")
        no("u0", meta("open", 1, startAt=now(), cards=1), "枚数を減らして開く")
        ok("u2", {"place/1/2/1": 6}, "2枚目を置く")
        ok("u2", {"place/1/2/0": 7, "hint/1/2/1": "ねこ"}, "動かして、たとえる")
        no("u2", {"hint/1/2/1": "あ" * 21}, "長すぎるたとえ")
    else:
        ok("u2", answer(1, 2), "自分の分を書く")
    no("x", meta("open", 1, startAt=now()), "部屋の外から開く")
    no("u0", meta("open", 1), "開始時刻なしで開く")
    t = now()
    ok("u0", meta("open", 1, startAt=t), "開く")
    reads("u0", "secret/1", True, "開いた後の全員分")
    reads("x", "secret/1", False, "部屋の外から全員分")
    no("u0", {f"{k}/1/0": v for k, v in publics.items()}, "開いた後に書き換える")
    (ok if game == "isseno" else no)("u1", meta("open", 1, startAt=t, ok=True), "一致とみなす")
    no("u0", meta("play", 2, 1, 2), "成功を2つ増やす")
    ok("u0", meta("play", 2, 1, 1), "次の回")
    reads("u0", "secret/1", True, "前の回")
    reads("u0", "secret/2", False, "今の回")
    ok("u1", meta("play", 3, 1, 1), "お題を変える")
    no("u1", meta("play", 4, 2, 2), "遊ばずに成績を増やす")
    ok("u2", meta("lobby", 3), "待合室に戻る")
    expect(False, "x", "DELETE", "", None, "部屋の外から解散する")
    expect(True, "u1", "DELETE", "", None, "解散する")


check("monosashi", {"0": 7, "1": 42}, [42, {"0": 0}, {"0": 101}, {"0": 3.5}, {"0": "42"}, {"0": 1, "1": 2, "2": 3}], {"place": {"0": 1.5, "1": 2.5}}, {"cards": 2})
check("isseno", "さけ", ["", "あ" * 21, 5], {"ready": True})
print("OK ルール", count, "件")
