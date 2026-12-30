# ワードウルフ

4人で通話しながら遊ぶ、GMなしのワードウルフです。`index.html` をブラウザで開けば動きます。

今の版は端末どうしの通信をしません。同じ合言葉から4台が同じ計算をして、結果をそろえています。

| ファイル | 中身 |
|---|---|
| `index.html` | 今の完成版（1ファイル） |
| `data/topics.json` | お題80組と、正解にする読み |
| `docs/` | ルール、通信版の設計、決めたこと、Firebaseの設定手順 |
| `tests/test_offline.py` | 4人分の画面を開いて遊びきるテスト |
| `CLAUDE.md` | Claude Codeが最初に読む説明 |
| `PROMPT.md` | Claude Codeに最初に送る文 |
