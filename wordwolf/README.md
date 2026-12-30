# ワードウルフ

3〜6人で通話しながら遊ぶ、GMなしのワードウルフです。

- 通信版（`index.html`）: 1人が部屋を作り、ほかの人はURLを開いて名前を入れるだけで遊べます。Firebaseの設定が要ります。
- 合言葉の版（`offline.html`）: 通信しません。同じ合言葉と人数から全員の端末が同じ計算をして、結果をそろえます。

| ファイル | 中身 |
|---|---|
| `index.html` / `config.js` | 通信版 / 接続先（中身は `../shared/config.js`） |
| `offline.html` | 合言葉の版（1ファイル） |
| `data/topics.json` | お題80組と、正解にする読み |
| `tools/rules.py` | セキュリティルール。`../tools/make_rules.py` で書き出す |
| `tools/sync_topics.py` | お題を確かめて `offline.html` に写す |
| `docs/` | ルール、通信版の設計、決めたこと、Firebaseの設定手順 |
| `tests/` | 遊びきるテストと、ルールのテスト |

## テスト
リポジトリの一番上のフォルダーで実行します。

```
uv run wordwolf/tests/test_offline.py

# 通信版。NodeとJavaが必要。エミュレーターは別の端末で動かしたままにする
npx firebase-tools emulators:start --project demo-game-center
python3 wordwolf/tests/test_rules.py
uv run wordwolf/tests/test_online.py
```

エミュレーターを動かし、`python -m http.server 8000` で開いた `http://localhost:8000/wordwolf/index.html?emu` なら、手で試せます。
