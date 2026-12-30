"""セキュリティルールのテスト。エミュレーターを動かしてから実行する: python3 wordwolf/tests/test_rules.py"""
import base64
import json
import time
import urllib.error
import urllib.request

BASE, PROJECT = "http://127.0.0.1:9000", "demo-game-center"
ROOM = "t" + format(int(time.time() * 1000), "011d")[-11:]


def token(uid):
    enc = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).rstrip(b"=").decode()
    t = int(time.time())
    return enc({"alg": "none", "typ": "JWT"}) + "." + enc({
        "sub": uid, "user_id": uid, "aud": PROJECT, "iss": f"https://securetoken.google.com/{PROJECT}",
        "iat": t, "exp": t + 3600, "auth_time": t, "firebase": {"sign_in_provider": "anonymous", "identities": {}}}) + "."


def call(uid, method, path, body=None):
    url = f"{BASE}/wordwolf/{ROOM}{'/' + path if path else ''}.json?ns={PROJECT}-default-rtdb" + (f"&auth={token(uid)}" if uid else "")
    req = urllib.request.Request(url, method=method, data=None if body is None else json.dumps(body).encode())
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return True, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        assert e.code in (401, 403), (e.code, e.read())
        return False, None


count = 0


def ok(uid, path, body, label):
    global count
    assert call(uid, "PATCH", path, body)[0], "許可されるはず: " + label
    count += 1


def no(uid, path, body, label):
    global count
    assert not call(uid, "PATCH", path, body)[0], "断られるはず: " + label
    count += 1


def reads(uid, path, want, label):
    global count
    assert call(uid, "GET", path)[0] == want, ("読めるはず: " if want else "読めないはず: ") + label
    count += 1


now = lambda: int(time.time() * 1000)
U = ["u0", "u1", "u2", "u3"]
STAMP = {".sv": "timestamp"}


def meta(phase, r, **k): return {"num": 4, "round": r, "phase": phase, **k}
def seat(i, uid): return {f"seats/{i}": uid, f"names/{i}": "な" + str(i)}


def deal(r, wolf=2):
    d = {"meta": meta("talk", r, ballot=1, endsAt=now() + 180000), f"wolf/{r}": str(wolf),
         f"answer/{r}": {"citizen": "犬", "wolf": "猫", "pair": 4}}
    return d | {f"words/{r}/{i}": "猫" if i == wolf else "犬" for i in range(4)}


def vote(r, b, i, to): return {f"votes/{r}/{b}/{i}": str(to), f"voted/{r}/{b}/{i}": True}
def judge(r, b, t, top, tie=None):
    m = meta("judge", r, ballot=b, top=str(top)) | ({"tie": str(tie)} if tie is not None else {})
    return {"meta": m, f"tally/{r}/{b}": {str(i): x for i, x in enumerate(t)}}


# 部屋を作って集まる
new = {"info": {"host": "u0", "createdAt": STAMP}, "meta": meta("lobby", 0)} | seat(0, "u0")
no(None, "", new, "ログインなしで部屋を作る")
no("u1", "", new, "他人を部屋主にする")
ok("u0", "", new, "部屋を作る")
no("x", "", new, "部屋を作り直して乗っ取る")
no("u1", "", seat(0, "u1"), "埋まった席を奪う")
no("u0", "", seat(1, "u0"), "1人で2席に座る")
no("u1", "", seat(4, "u1"), "人数を超えた席に座る")
no("u1", "", seat(1, "u2"), "他人を座らせる")
ok("u1", "", seat(1, "u1"), "席に座る")
no("u0", "", {"names/1": "偽名"}, "他人の名前を変える")
no("u0", "", deal(1), "全員そろう前に始める")
ok("u2", "", seat(2, "u2"), "席に座る")
ok("u3", "", seat(3, "u3"), "席に座る")
no("u0", "", {"meta": meta("lobby", 0) | {"num": 3}}, "座っている人をはみ出させる人数変更")
ok("u0", "", {"meta": meta("lobby", 0) | {"num": 5}}, "人数を増やす")
ok("u0", "", {"meta": meta("lobby", 0)}, "人数を戻す")
ok("u1", "", {"online/1": True}, "接続中と書く")
no("u0", "", {"seats/1": None, "names/1": None}, "接続中の人を席から外す")
ok("u0", "", {"seats/3": None, "names/3": None}, "切断中の人を席から外す")
ok("u3", "", seat(3, "u3"), "座り直す")
# 配る
no("x", "", deal(1), "部屋の外の人が配る")
no("u0", "", deal(2), "回を飛ばす")
bad = deal(1); bad["words/1/0"] = "うそ"
no("u0", "", bad, "答えと違うお題を配る")
ok("u1", "", deal(1), "配る")
no("u0", "", deal(1), "二重に配る")
no("x", "", {"seats/4": "x", "names/4": "x"}, "始まってから参加する")
reads("u0", "words/1/0", True, "自分のお題")
reads("u0", "words/1/2", False, "他人のお題")
for p in ("", "words", "words/1", "wolf/1", "answer/1", "votes/1/1"):
    reads("u0", p, False, "話し合い中の " + (p or "部屋全体"))
for p in ("", "words/1/0", "names", "answer/1", "voted/1/1"):
    reads("x", p, False, "部屋の外から " + (p or "部屋全体"))
no("u0", "", {"meta": meta("result", 1, ballot=1)}, "話し合いから結果へ飛ばす")
no("u0", "", {"meta": meta("guess", 1, ballot=1, top="2")}, "話し合いから逆転チャンスへ飛ばす")
no("u0", "", vote(1, 1, 0, 1), "話し合い中に投票する")
ok("u0", "", {"meta": meta("talk", 1, ballot=1, endsAt=now() + 240000)}, "時間を延ばす")
ok("u1", "", {"meta": meta("talk", 1, ballot=1, endsAt=now() + 120000)}, "時間を縮める")
no("u1", "", {"meta": meta("talk", 1, ballot=1)}, "時間を消す")
no("x", "", {"meta": meta("talk", 1, ballot=1, endsAt=now() + 60000)}, "部屋の外から時間を変える")
# 1回目の投票: 同数
ok("u0", "", {"meta": meta("vote", 1, ballot=1)}, "投票へ進む")
no("u0", "", vote(1, 1, 0, 0), "自分に入れる")
no("u0", "", vote(1, 1, 1, 0), "他人の票を入れる")
ok("u0", "", vote(1, 1, 0, 1), "投票する")
no("u0", "", vote(1, 1, 0, 2), "二重に投票する")
reads("u1", "voted", True, "だれが投票済みか")
reads("x", "voted", False, "部屋の外から投票済みの一覧")
ok("u1", "", vote(1, 1, 1, 0), "投票する")
ok("u2", "", vote(1, 1, 2, 1), "投票する")
reads("u0", "votes/1/1", False, "全員が入れる前の票")
reads("u0", "votes/1/1/1", False, "開票前の他人の票")
no("u0", "", judge(1, 1, [1, 2, 0, 0], 1), "全員が入れる前に開票する")
ok("u3", "", vote(1, 1, 3, 0), "投票する")
reads("u0", "votes/1/1", True, "全員が入れた後の票")
no("u0", "", judge(1, 1, [0, 0, 4, 0], 2), "集計をごまかす")
no("u0", "", judge(1, 1, [2, 2, 0, 0], 1), "同数を隠す")
no("u0", "", judge(1, 1, [2, 2, 0, 0], 0, 2), "同数の相手を偽る")
ok("u0", "", judge(1, 1, [2, 2, 0, 0], 0, 1), "同数で開票する")
reads("u2", "wolf/1", False, "再投票前のウルフ")
no("u0", "", {"meta": meta("result", 1, ballot=1, top="0", tie="1")}, "1回目の同数で結果へ飛ばす")
ok("u0", "", {"meta": meta("talk", 1, ballot=2, endsAt=now() + 60000)}, "延長する")
reads("u2", "wolf/1", False, "延長中のウルフ")
ok("u0", "", {"meta": meta("vote", 1, ballot=2)}, "再投票へ進む")
for i, to in enumerate([2, 2, 0, 2]):
    ok(U[i], "", vote(1, 2, i, to), "再投票する")
no("u0", "", judge(1, 2, [1, 0, 3, 0], 2, 0), "同数だと偽る")
ok("u1", "", judge(1, 2, [1, 0, 3, 0], 2), "開票する")
reads("u0", "wolf/1", True, "指名後のウルフ")
reads("u2", "answer/1", False, "逆転チャンス前の答え")
g = meta("guess", 1, ballot=2, top="2")
no("u2", "", {"meta": g | {"phase": "result"}}, "ウルフが答えずに結果へ飛ばす")
ok("u0", "", {"meta": g}, "逆転チャンスへ進む")
no("u2", "", {"meta": g | {"phase": "result"}}, "答えを書かずに結果へ進む")
reads("u2", "answer/1", False, "逆転チャンス中の答え")
done = {"guess/1": "いぬ", "meta": g | {"phase": "result", "startAt": now()}}
no("u0", "", done, "市民が代わりに答える")
ok("u2", "", done, "ウルフが答える")
no("u2", "", {"guess/1": "ねこ"}, "答え直す")
reads("u0", "answer/1", True, "結果での答え")
# 2回目: 市民を指名、次の回のお題は漏れない
ok("u3", "", deal(2, 0), "次の回を配る")
reads("u0", "answer/1", True, "前の回の答え")
reads("u0", "answer/2", False, "今の回の答え")
ok("u0", "", {"meta": meta("vote", 2, ballot=1)}, "投票へ進む")
for i, to in enumerate([1, 0, 1, 1]):
    ok(U[i], "", vote(2, 1, i, to), "投票する")
ok("u0", "", judge(2, 1, [1, 3, 0, 0], 1), "開票する")
no("u0", "", {"meta": meta("guess", 2, ballot=1, top="1")}, "市民の指名を逆転チャンスにする")
ok("u0", "", {"meta": meta("result", 2, ballot=1, top="1")}, "市民の指名で終わる")
# 中止と解散
ok("u0", "", deal(3), "配る")
ok("u1", "", {"meta": meta("lobby", 3)}, "回を中止する")
reads("u0", "answer/3", False, "中止した回の答え")
assert not call("x", "DELETE", "")[0]; count += 1
assert call("u1", "DELETE", "")[0]; count += 1
print("OK ルール", count, "件")
