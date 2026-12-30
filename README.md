# ゲームセンター

友だちと遊ぶブラウザゲームの置き場です。`index.html` を開くと、遊ぶ台を選べます。

| フォルダー | ゲーム | 人数 |
|---|---|---|
| `wordwolf/` | ワードウルフ | 3〜6人 |
| `monosashi/` | こころのものさし（秘密の数字を言葉でたとえて並べる） | 3〜6人 |
| `isseno/` | いっせーの（全員一致ゲーム） | 3〜6人 |

## ゲームの足し方
1. 新しいフォルダーを作り、その中に `index.html` を置く。
2. `games.js` に1件加える。入口の画面に台が増える。

## テスト
NodeとJavaが必要です。エミュレーターは別の端末で動かしたままにします。

```
npx firebase-tools emulators:start --project demo-game-center
python3 tests/test_party_rules.py
uv run tests/test_party.py
```

ワードウルフのテストは `wordwolf/README.md` にあります。
