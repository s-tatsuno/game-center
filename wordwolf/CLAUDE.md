# ワードウルフ（3〜6人・GMなし）

通話しながら、3〜6人がそれぞれの端末で遊ぶワードウルフ。ウルフは1人で、残りは市民。
今の `index.html` は通信しない版で、完成して動いている。次の仕事は、Firebaseで全員の端末をつなぐ通信版を作ること。

## 読む順番
1. `docs/spec.md` 遊びのルールと、変えてはいけない演出
2. `docs/realtime-design.md` 通信版の設計案
3. `docs/decisions.md` これまでに決めたことと理由
4. `docs/firebase-setup.md` ユーザーが自分で行う設定

## 守ること
- 登録するのは部屋を用意するユーザーだけ。ほかの人はURLを開いて名前を入れるだけで遊べる。
- GMは置かない。部屋を作った人にも、ほかの人のお題やウルフが誰かを画面に出さない。
- 演出（リール、虹色、コイン、音）は残す。点滅は1秒に3回を超えない。`prefers-reduced-motion` に対応する。
- 名前や答えなど、ほかの人が入力した値はエスケープするか `textContent` で入れる。
- スマホ幅（360px）で横スクロールを出さない。
- 画面の文言は日本語。「効く」は使わず、対象に合った動詞を使う。
- 公開先はGitHub Pages（静的ファイルのみ）。ビルド工程は、必要な理由がない限り増やさない。

## 環境
- ユーザーはArch Linux / Windows、zsh、uv、Git（SSH）を使う。
- ローカル表示: `python -m http.server 8000`
- テスト: `uv run tests/test_offline.py`（初回は `uv run --with playwright playwright install chromium`）

## 確認してから行うこと
- 有料プラン（Blaze）への変更、GitHubへのpush、リポジトリの公開、Firebaseのルールの本番反映。
