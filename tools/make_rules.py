"""全ゲームのセキュリティルールを database.rules.json に書き出す。

実行: python3 tools/make_rules.py
"""
import json
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEATS = range(6)
NO = {".validate": False}


def party(game, secret, public, ready, extra_meta=None, extra_move="false", cards=False):
    """shared/room.js を使うゲームの部屋。

    secret: 自分の答えの条件。public: 全員に見せる場所と条件。ready: 席iの準備ができた条件。
    cards: 1人が複数のカードを持つ。値は席の下に 0〜2 番のカードごとに置く。
    """
    old = f"root.child('{game}/'+$room)"
    meta = old + ".child('meta')"
    val = lambda k: f"{meta}.child('{k}').val()"
    every = lambda f: "(" + " && ".join(f(i) for i in SEATS) + ")"
    member = "(" + " || ".join(f"{old}.child('seats/{i}').val() == auth.uid" for i in SEATS) + ")"
    mine = f"{old}.child('seats/'+$s).val() == auth.uid"
    m = lambda k: f"data.child('{k}').val()"
    n = lambda k: f"newData.child('{k}').val()"
    same = lambda *ks: " && ".join(f"{m(k)} == {n(k)}" for k in ks)
    step = lambda a, b: f"{m('phase')} == '{a}' && {n('phase')} == '{b}'"
    new = "newData.parent()"
    zero = f"{n('done')} == 0 && {n('wins')} == 0"
    keep = ("num", "cards") if cards else ("num",)
    full = every(lambda i: f"({i} >= {n('num')} || {new}.child('seats/{i}').exists())")
    create = f"!data.exists() && {n('phase')} == 'lobby' && {n('round')} == 0 && {zero} && {new}.child('info/host').val() == auth.uid && !{old}.child('info').exists()"
    moves = " || ".join(f"({x})" for x in (
        f"{n('phase')} == 'lobby' && {same('round')} && {zero} && " + every(lambda i: f"({i} < {n('num')} || !{new}.child('seats/{i}').exists())"),
        f"{step('lobby', 'play')} && {n('round')} == {m('round')} + 1 && {same(*keep)} && {zero} && {full}",
        f"{step('play', 'play')} && {n('round')} == {m('round')} + 1 && {same(*keep, 'done', 'wins')}",
        f"{step('play', 'open')} && {same(*keep, 'round', 'done', 'wins')} && newData.child('startAt').isNumber() && "
        + every(lambda i: f"({i} >= {m('num')} || ({ready(old, m('round'), i)}))"),
        f"{step('open', 'play')} && {n('round')} == {m('round')} + 1 && {same(*keep)} && {n('done')} == {m('done')} + 1"
        f" && ({n('wins')} == {m('wins')} || {n('wins')} == {m('wins')} + 1)",
        extra_move.format(same=same("num", "round", "done", "wins", "startAt"), step=step("open", "open")),
    ))
    current = f"{val('phase')} == 'play' && $r == {val('round')} + ''"
    if cards:
        def each(rule):
            return {".validate": "newData.hasChildren()", "$c": {".validate":
                    f"($c == '0' || ($c == '1' && {val('cards')} > 1) || ($c == '2' && {val('cards')} > 2)) && {rule}"}}
        extra_meta = {"cards": {".validate": "newData.val() == 1 || newData.val() == 2 || newData.val() == 3"}}
    else:
        def each(rule):
            return {".validate": rule}
    number = {".validate": "newData.isNumber()"}
    room = {
        ".write": f"auth != null && !newData.exists() && ({member} || {old}.child('info/host').val() == auth.uid)",
        "info": {
            ".read": "auth != null",
            ".write": "auth != null && !data.exists() && newData.child('host').val() == auth.uid",
            ".validate": "newData.hasChildren(['host', 'createdAt']) && newData.child('createdAt').val() == now",
            "host": {".validate": "newData.isString()"}, "createdAt": number, "$other": NO,
        },
        "meta": {
            ".read": "auth != null",
            ".write": f"auth != null && newData.exists() && (({create}) || ({member} && ({moves})))",
            ".validate": "newData.hasChildren(['num', 'round', 'phase', 'done', 'wins'" + (", 'cards'" if cards else "") + "])",
            "num": {".validate": "newData.val() == 3 || newData.val() == 4 || newData.val() == 5 || newData.val() == 6"},
            "round": number, "done": number, "wins": number, "phase": {".validate": "newData.isString()"},
            "startAt": {".validate": "newData.isNumber() && newData.val() <= now + 10000"},
            **(extra_meta or {}), "$other": NO,
        },
        "seats": {".read": "auth != null", "$s": {
            ".write": f"auth != null && ((!data.exists() && newData.val() == auth.uid && !{member}"
                      f" && ({val('phase')} == 'lobby' || (!{meta}.exists() && newData.parent().parent().child('info/host').val() == auth.uid)))"
                      f" || (data.exists() && !newData.exists() && {val('phase')} == 'lobby'"
                      f" && (data.val() == auth.uid || ({member} && !{old}.child('online/'+$s).exists()))))",
            ".validate": "$s.matches(/^[0-5]$/) && newData.isString() && newData.parent().parent().child('names/'+$s).exists() && ("
                         + " || ".join(f"($s == '{i}' && newData.parent().parent().child('meta/num').val() > {i})" for i in SEATS) + ")",
        }},
        "names": {".read": f"auth != null && {member}", "$s": {
            ".write": f"auth != null && (newData.parent().parent().child('seats/'+$s).val() == auth.uid || (!newData.exists() && !newData.parent().parent().child('seats/'+$s).exists() && {member}))",
            ".validate": "newData.isString() && newData.val().length > 0 && newData.val().length <= 10",
        }},
        "online": {".read": f"auth != null && {member}", "$s": {".write": f"auth != null && {mine}", ".validate": "newData.val() == true"}},
        # 自分の答えは1回だけ書ける。ほかの人の分は、開いた後にだけ読める
        "secret": {"$r": {
            ".read": f"auth != null && {member} && ($r != {val('round')} + '' || {val('phase')} == 'open')",
            "$s": {".read": f"auth != null && {mine}", ".write": f"auth != null && {mine} && !data.exists() && {current}", **each(secret)},
        }},
        "$other": NO,
    }
    for name, rule in public.items():
        room[name] = {"$r": {".read": f"auth != null && {member}", "$s": {".write": f"auth != null && {mine} && {current}", **each(rule)}}}
    return room


GAMES = {
    "wordwolf": runpy.run_path(str(ROOT / "wordwolf/tools/rules.py"))["room"],
    "monosashi": party(
        "monosashi", "newData.isNumber() && newData.val() >= 1 && newData.val() <= 100 && newData.val() % 1 == 0",
        {"hint": "newData.isString() && newData.val().length <= 20", "place": "newData.isNumber()"},
        lambda room, r, i: " && ".join(
            f"({k} >= {room}.child('meta/cards').val() || ({room}.child('place/'+{r}+'/{i}/{k}').exists() && {room}.child('secret/'+{r}+'/{i}/{k}').exists()))" for k in range(3)),
        cards=True),
    "isseno": party(
        "isseno", "newData.isString() && newData.val().length > 0 && newData.val().length <= 20 && newData.parent().parent().parent().child('ready/'+$r+'/'+$s).val() == true",
        {"ready": "newData.val() == true && newData.parent().parent().parent().child('secret/'+$r+'/'+$s).exists()"},
        lambda room, r, i: f"{room}.child('secret/'+{r}+'/{i}').exists()",
        {"ok": {".validate": "newData.val() == true"}}, "{step} && {same} && newData.child('ok').val() == true"),
}

if __name__ == "__main__":
    rules = {".read": False, ".write": False} | {
        g: {"$room": {".validate": "$room.matches(/^[a-z0-9]{12}$/)", **room}} for g, room in GAMES.items()}
    out = ROOT / "database.rules.json"
    out.write_text(json.dumps({"rules": rules}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(out, out.stat().st_size, "bytes")
