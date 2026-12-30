# ゲームセンター

1つのGitHubリポジトリに複数のブラウザゲームを置き、入口の `index.html` から選んで遊ぶ。公開先はFirebase HostingとGitHub Pages（静的ファイルのみ）。

- ゲームは1つにつき1フォルダー。ほかのゲームのファイルに依存させない。
- 入口に並べる台は `games.js` に書く。`file://` で開いても動くよう、JSONの `fetch` は使わない。
- 各ゲームに、入口へ戻るリンク（`../index.html`）を付ける。
- `localStorage` は全ゲームで共有されるので、キーにはゲームごとに違う名前を付ける。
- ゲームごとの説明は、そのフォルダーの `CLAUDE.md` を読む。
- GitHubへのpushとリポジトリの公開は、ユーザーに確認してから行う。
- 友だちに送るURLは https://game-center-fdd4e.web.app （Firebase Hosting）。更新は `npx firebase-tools deploy --only hosting --project game-center-fdd4e`。公開はユーザーに確認してから行う。
- 公開したくないファイルは `firebase.json` の `ignore` に書く。`**/.*` だけでは `.git` の中身が載るので、`**/.*/**` を消さない。
