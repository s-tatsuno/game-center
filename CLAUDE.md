# ゲームセンター

1つのGitHubリポジトリに複数のブラウザゲームを置き、入口の `index.html` から選んで遊ぶ。公開先はFirebase HostingとGitHub Pages（静的ファイルのみ）。

- ゲームは1つにつき1フォルダー。ほかのゲームのファイルに依存させない。共通の部品は `shared/` に置く。
- 入口に並べる台は `games.js` に書く。`file://` で開いても動くよう、JSONの `fetch` は使わない。
- 各ゲームに、入口へ戻るリンク（`../index.html`）を付ける。
- `localStorage` は全ゲームで共有されるので、キーにはゲームごとに違う名前を付ける。
- ゲームごとの説明は、そのフォルダーの `CLAUDE.md` を読む。
- GitHubへのpushとリポジトリの公開は、ユーザーに確認してから行う。
- 友だちに送るURLは https://game-center-fdd4e.web.app （Firebase Hosting）。更新は `npx firebase-tools deploy --only hosting --project game-center-fdd4e`。公開はユーザーに確認してから行う。
- 公開したくないファイルは `firebase.json` の `ignore` に書く。`**/.*` だけでは `.git` の中身が載るので、`**/.*/**` を消さない。
- 通信するゲームを足すときは `shared/room.js` の `party()` を使う（部屋作り、待合室、再接続、回の進行を受け持つ）。例は `monosashi/` と `isseno/`。ワードウルフは先に作ったので使っていない。
- お題は各フォルダーの `themes.js`。Firebaseの接続先は `shared/config.js`。
- `database.rules.json` は直接書き換えず、`tools/make_rules.py` で全ゲーム分を書き出す。ルールを変えたら `npx firebase-tools deploy --only database --project game-center-fdd4e` で反映する（ユーザーに確認してから）。
