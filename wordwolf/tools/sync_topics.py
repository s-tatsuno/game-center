"""data/topics.json のお題を確かめ、offline.html に写す。お題を変えたら実行する。

実行: python3 wordwolf/tools/sync_topics.py
"""
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def kana(s):
    """index.html の kana と同じ。長音、小さい字、頭の「お」の違いを無視する。"""
    s = re.sub(r"\s", "", unicodedata.normalize("NFKC", s)).lower()
    s = re.sub("[ァ-ヶ]", lambda m: chr(ord(m[0]) - 96), s)
    s = re.sub(r"[ー\-〜~・、。!?「」]", "", s)
    s = re.sub("[ぁぃぅぇぉっゃゅょ]", lambda m: chr(ord(m[0]) + 1), s)
    return re.sub("^お", "", s) if len(s) > 2 else s


pairs = json.loads((ROOT / "data/topics.json").read_text(encoding="utf-8"))
words = [t["word"] for p in pairs for t in p]
assert len(words) == len(set(words)), "同じ言葉が2回出ている"
for a, b in pairs:
    x, y = ({kana(w) for w in [t["word"], *t["readings"]]} for t in (a, b))
    assert not x & y, f"同じ答えとして扱われる: {a['word']} / {b['word']}"
for t in (t for p in pairs for t in p):
    assert not re.search(r"[/|`$ ]", t["word"] + "".join(t["readings"])), f"使えない記号がある: {t['word']}"
    assert re.fullmatch("[ぁ-んァ-ヶー]+", t["word"]) or t["readings"], f"読みがない: {t['word']}"
    assert all(re.fullmatch("[ぁ-んー]+", r) for r in t["readings"]), f"読みがひらがなでない: {t['word']}"

page = ROOT / "offline.html"
s = page.read_text(encoding="utf-8")
T = "|".join("/".join(t["word"] for t in p) for p in pairs)
Y = "|".join(" ".join([t["word"], *t["readings"]]) for p in pairs for t in p if t["readings"])
for pattern, body in ((r"(const T=`)[^`]*(`)", T), (r"(const Y=Object\.fromEntries\(`)[^`]*(`)", Y)):
    s, n = re.subn(pattern, lambda m: m[1] + body + m[2], s)
    assert n == 1, pattern
page.write_text(s, encoding="utf-8")
print("OK", len(pairs), "組")
