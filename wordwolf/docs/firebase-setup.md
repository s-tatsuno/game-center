# Firebaseの設定（ユーザーが行う作業）

最初の1回だけ。ほかの3人には不要です。無料のSparkプランのまま使い、支払い方法は登録しません。
画面の並びや名前は変わることがあるので、違っていたらClaude Codeに画面を見せてください。

1. https://console.firebase.google.com をGoogleアカウントで開き、プロジェクトを作る。Google アナリティクスは不要。
2. **Authentication** を開き、「Sign-in method」で **匿名（Anonymous）** を有効にする。
3. **Realtime Database** を作る。場所は日本に近いシンガポール（asia-southeast1）が目安。最初は **ロックモード** を選ぶ。テストモードは誰でも読み書きできるので選ばない。
4. プロジェクトの設定で **ウェブアプリ** を追加し、表示された `firebaseConfig` をClaude Codeに渡す。`databaseURL` が入っているか確かめる。
5. Authenticationの設定の「承認済みドメイン」に、公開先（例 `s-tatsuno.github.io`）を追加する。
6. セキュリティルールは、エミュレーターでテストしたものをClaude Codeと一緒に反映する。

## 鍵について
`firebaseConfig` の `apiKey` はページに載る前提の識別子で、公開リポジトリに入れて構いません。データを守るのはセキュリティルールです。
GitHubから鍵の検出通知が来ることがあります。サービスアカウントの秘密鍵（JSONファイル）は別物なので、絶対に入れないでください。

## 無料枠（2026年12月に公式ページで確認）
- 同時接続 100
- 保存 1 GB、ダウンロード 月10 GB

出典: https://firebase.google.com/docs/database/faq-and-troubleshooting / https://firebase.google.com/docs/database/usage/billing
