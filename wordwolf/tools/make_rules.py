"""database.rules.json を書き出す。ルールには繰り返しや関数がないので、席0〜5の分をここで展開する。

実行: python3 wordwolf/tools/make_rules.py
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent.parent / "database.rules.json"
SEATS = range(6)
OLD = "root.child('wordwolf/'+$room)"          # 書き込む前の部屋
M = OLD + ".child('meta')"


def every(f): return "(" + " && ".join(f(i) for i in SEATS) + ")"
def some(f): return "(" + " || ".join(f(i) for i in SEATS) + ")"
def old(k): return f"{M}.child('{k}').val()"


member = some(lambda i: f"{OLD}.child('seats/{i}').val() == auth.uid")
mine = f"{OLD}.child('seats/'+$s).val() == auth.uid"


def all_voted(r, b):
    return every(lambda i: f"({i} >= {old('num')} || {OLD}.child('votes/'+{r}+'/'+{b}+'/{i}').exists())")


# meta のルール。m は今の値、n は書き込む値、R は書き込んだ後の部屋
def m(k): return f"data.child('{k}').val()"
def n(k): return f"newData.child('{k}').val()"
R = "newData.parent()"
def same(*ks): return " && ".join(f"{m(k)} == {n(k)}" for k in ks)
def step(a, b): return f"{m('phase')} == '{a}' && {n('phase')} == '{b}'"
def tally(s): return f"{R}.child('tally/'+{n('round')}+'/'+{n('ballot')}+'/'+{s}).val()"


at = f"{n('round')}"
wolf = f"{OLD}.child('wolf/'+{at}).val()"
soon = f"{n('endsAt')} <= now + 900000"
tie = "data.child('tie').exists()"
create = (f"!data.exists() && {n('phase')} == 'lobby' && {n('round')} == 0 && {R}.child('info/host').val() == auth.uid"
          f" && !{OLD}.child('info').exists()")
lobby = (f"{n('phase')} == 'lobby' && {same('round')} && "
         + every(lambda i: f"({i} < {n('num')} || !{R}.child('seats/{i}').exists())"))
deal = (f"({m('phase')} == 'lobby' || {m('phase')} == 'result') && {n('phase')} == 'talk' && {n('round')} == {m('round')} + 1"
        f" && {same('num')} && {n('ballot')} == 1 && {soon} && {R}.child('wolf/'+{at}).exists() && {R}.child('answer/'+{at}).exists() && "
        + every(lambda i: f"({i} >= {n('num')} || ({R}.child('seats/{i}').exists() && {R}.child('words/'+{at}+'/{i}').exists()))"))
retime = f"{step('talk', 'talk')} && {same('num', 'round', 'ballot')} && newData.child('endsAt').isNumber() && {soon}"
to_vote = f"{step('talk', 'vote')} && {same('num', 'round', 'ballot')}"
judge = (f"{step('vote', 'judge')} && {same('num', 'round', 'ballot')} && {all_voted(old('round'), old('ballot'))}"
         f" && newData.child('top').exists() && {n('top')} != {n('tie')} && "
         + every(lambda i: f"({i} >= {n('num')} || {n('top')} == '{i}' || ({tally(n('top'))} > {tally(repr(str(i)))})"
                           f" || (newData.child('tie').exists() && {tally(n('top'))} == {tally(repr(str(i)))}))")
         + f" && (!newData.child('tie').exists() || {tally(n('top'))} == {tally(n('tie'))})")
again = f"{step('judge', 'talk')} && {tie} && {m('ballot')} == 1 && {n('ballot')} == 2 && {same('num', 'round')} && {soon}"
guess = f"{step('judge', 'guess')} && !{tie} && {m('top')} == {wolf} && {same('num', 'round', 'ballot', 'top', 'tie')}"
result = (f"{n('phase')} == 'result' && {same('num', 'round', 'ballot', 'top', 'tie')} && ("
          f"({m('phase')} == 'judge' && (({tie} && {m('ballot')} == 2) || (!{tie} && {m('top')} != {wolf})))"
          f" || ({m('phase')} == 'guess' && {R}.child('guess/'+{at}).exists()))")
moves = " || ".join(f"({x})" for x in (lobby, deal, retime, to_vote, judge, again, guess, result))

dealing = (f"{member} && !data.exists() && $r == ({old('round')} + 1) + ''")
now_ballot = f"$r == {old('round')} + '' && $b == {old('ballot')} + ''"
seat_id = "newData.isString() && newData.val().matches(/^[0-5]$/)"
NO = {".validate": False}

# 空いた席に座れるのは、部屋を作る瞬間か待合室だけ。待合室では、自分の席か切断中の席を空けられる
sit = (
    f"auth != null && ((!data.exists() && newData.val() == auth.uid && !{member}"
    f" && ({old('phase')} == 'lobby' || (!{M}.exists() && newData.parent().parent().child('info/host').val() == auth.uid)))"
    f" || (data.exists() && !newData.exists() && {old('phase')} == 'lobby'"
    f" && (data.val() == auth.uid || ({member} && !{OLD}.child('online/'+$s).exists()))))")

room = {
    # 解散: 部屋をまるごと消すときだけ、上の階層で許す
    ".write": f"auth != null && !newData.exists() && ({member} || {OLD}.child('info/host').val() == auth.uid)",
    "info": {
        ".read": "auth != null",
        ".write": "auth != null && !data.exists() && newData.child('host').val() == auth.uid",
        ".validate": "newData.hasChildren(['host', 'createdAt']) && newData.child('createdAt').val() == now",
        "host": {".validate": "newData.isString()"},
        "createdAt": {".validate": "newData.isNumber()"},
        "$other": NO,
    },
    "meta": {
        ".read": "auth != null",
        ".write": f"auth != null && newData.exists() && (({create}) || ({member} && ({moves})))",
        ".validate": "newData.hasChildren(['num', 'round', 'phase'])",
        "num": {".validate": "newData.isNumber() && (newData.val() == 3 || newData.val() == 4 || newData.val() == 5 || newData.val() == 6)"},
        "round": {".validate": "newData.isNumber()"},
        "phase": {".validate": "newData.isString()"},
        "ballot": {".validate": "newData.val() == 1 || newData.val() == 2"},
        "endsAt": {".validate": "newData.isNumber()"},
        "startAt": {".validate": "newData.isNumber() && newData.val() <= now + 10000"},
        "top": {".validate": seat_id},
        "tie": {".validate": seat_id},
        "$other": NO,
    },
    "seats": {
        ".read": "auth != null",
        "$s": {
            ".write": sit,
            ".validate": "$s.matches(/^[0-5]$/) && newData.isString() && newData.parent().parent().child('names/'+$s).exists() && ("
                         + " || ".join(f"($s == '{i}' && newData.parent().parent().child('meta/num').val() > {i})" for i in SEATS) + ")",
        },
    },
    "names": {
        ".read": f"auth != null && {member}",
        "$s": {
            ".write": f"auth != null && (newData.parent().parent().child('seats/'+$s).val() == auth.uid || (!newData.exists() && !newData.parent().parent().child('seats/'+$s).exists() && {member}))",
            ".validate": "newData.isString() && newData.val().length > 0 && newData.val().length <= 10",
        },
    },
    "online": {
        ".read": f"auth != null && {member}",
        "$s": {".write": f"auth != null && {mine}", ".validate": "newData.val() == true"},
    },
    "words": {"$r": {"$s": {
        ".read": f"auth != null && {mine}",
        ".write": f"auth != null && {dealing}",
        ".validate": "$s.matches(/^[0-5]$/) && newData.isString() && newData.val() == (newData.parent().parent().parent().child('wolf/'+$r).val() == $s"
                     " ? newData.parent().parent().parent().child('answer/'+$r+'/wolf').val() : newData.parent().parent().parent().child('answer/'+$r+'/citizen').val())",
    }}},
    "wolf": {"$r": {
        ".read": f"auth != null && {member} && ($r != {old('round')} + '' || {old('phase')} == 'guess' || {old('phase')} == 'result'"
                 f" || ({old('phase')} == 'judge' && !{M}.child('tie').exists()))",
        ".write": f"auth != null && {dealing}",
        ".validate": f"{seat_id} && newData.parent().parent().child('words/'+$r+'/'+newData.val()).exists()",
    }},
    "answer": {"$r": {
        ".read": f"auth != null && {member} && ($r != {old('round')} + '' || {old('phase')} == 'result')",
        ".write": f"auth != null && {dealing}",
        ".validate": "newData.hasChildren(['citizen', 'wolf', 'pair']) && newData.child('citizen').val() != newData.child('wolf').val()",
        "citizen": {".validate": "newData.isString() && newData.val().length <= 30"},
        "wolf": {".validate": "newData.isString() && newData.val().length <= 30"},
        "pair": {".validate": "newData.isNumber()"},
        "$other": NO,
    }},
    "votes": {"$r": {"$b": {
        ".read": f"auth != null && {member} && {all_voted('$r', '$b')}",
        "$s": {
            ".read": f"auth != null && {mine}",
            ".write": f"auth != null && {mine} && !data.exists() && {old('phase')} == 'vote' && {now_ballot}",
            ".validate": f"{seat_id} && newData.val() != $s && {OLD}.child('seats/'+newData.val()).exists()"
                         " && newData.parent().parent().parent().parent().child('voted/'+$r+'/'+$b+'/'+$s).val() == true",
        },
    }}},
    "voted": {".read": f"auth != null && {member}", "$r": {"$b": {
        "$s": {
            ".write": f"auth != null && {mine} && !data.exists() && {old('phase')} == 'vote' && {now_ballot}",
            ".validate": "newData.val() == true && newData.parent().parent().parent().parent().child('votes/'+$r+'/'+$b+'/'+$s).exists()",
        },
    }}},
    # 集計は端末が書くが、票と合っているかをルールが数え直す
    "tally": {"$r": {"$b": {
        ".read": f"auth != null && {member}",
        ".write": f"auth != null && {member} && !data.exists() && {old('phase')} == 'vote' && {now_ballot} && {all_voted('$r', '$b')}",
        ".validate": every(lambda i: f"({i} >= {old('num')} || newData.child('{i}').exists())"),
        "$s": {".validate": "newData.isNumber() && $s.matches(/^[0-5]$/) && newData.val() == "
                            + " + ".join(f"({OLD}.child('votes/'+$r+'/'+$b+'/{i}').val() == $s ? 1 : 0)" for i in SEATS)},
    }}},
    "guess": {"$r": {
        ".read": f"auth != null && {member}",
        ".write": f"auth != null && !data.exists() && {old('phase')} == 'guess' && $r == {old('round')} + ''"
                  f" && {OLD}.child('seats/'+{OLD}.child('wolf/'+$r).val()).val() == auth.uid",
        ".validate": "newData.isString() && newData.val().length > 0 && newData.val().length <= 20",
    }},
    "$other": NO,
}
rules = {"rules": {".read": False, ".write": False,
                   "wordwolf": {"$room": {".validate": "$room.matches(/^[a-z0-9]{12}$/)", **room}}}}

if __name__ == "__main__":
    OUT.write_text(json.dumps(rules, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(OUT, OUT.stat().st_size, "bytes")
