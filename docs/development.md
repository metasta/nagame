# 開発手順

普段の作業は[長雨の更新と公開](release.md)を参照してください。ここでは個別の検査や手動での配布物の作成を扱います。

編集するのは `src/` の各ファイルです。Tumblrに貼り付ける `nagame-theme.html` は、これらのファイルから生成します。生成後のHTMLに直接加筆すると、次の生成時に加筆分が残りません。

[編集と生成](#編集と生成) · [自動検査](#自動検査) · [ブラウザでの確認](#ブラウザでの確認) · [配布用ZIPの作成](#配布用zipの作成) · [実装上の注意点](#実装上の注意点)

## 編集と生成

Python 3.10以降を用意し、リポジトリのルートで次のコマンドを実行します。JavaScriptの構文と動作の検査にはNode.jsも必要です。追加のPythonパッケージやnpmパッケージは不要です。

```sh
python3 tools/build_theme.py --check
```

`--check` は編集用ソースから生成した結果と `nagame-theme.html` を比較します。ファイルは変更しません。編集前に不一致があれば、HTMLだけに残る変更がないか確認してください。

| 変更する箇所 | 編集するファイル |
| --- | --- |
| 投稿のHTML、Tumblrの変数とブロック、設定項目 | `src/theme.html` |
| 組版、画面幅ごとの配置、配色、印刷 | `src/theme.css` |
| 初回の描画前に適用する配色 | `src/appearance-init.js` |
| 配色の選択と保存、別タブとの同期 | `src/appearance-controls.js` |
| 投稿の構造、記法の解釈、縦書きの段や図版の配置 | `src/typesetting.js` |

編集後に次のコマンドでHTMLを生成します。

```sh
python3 tools/build_theme.py
```

`src/theme.html` の `<!-- nagame:include … -->` の位置に各ファイルの内容が入ります。整形や圧縮はしません。`src/` 内のHTML・CSS・JavaScriptはそれぞれ一度だけ参照します。利用者の追加CSSを最後に適用するため、`{CustomCSS}` は `src/theme.css` の末尾に置きます。

## 自動検査

GitHub Actions の [Check Nagame](../.github/workflows/check.yml) では、プルリクエストと `master` への反映時に `./nagame check` を実行します。手元で同じコマンドを実行できます。個別に検査する場合は次のコマンドを使用します。

```sh
python3 tools/check_theme.py
python3 tools/check_build.py
python3 tools/check_install.py
node tools/fixtures/aozora-ruby/test_notation.js
python3 tools/test_release.py
```

| 検査 | 確認する内容 |
| --- | --- |
| `check_theme.py` | ソースと配布HTMLの一致、Tumblrのブロックと変数、生成した見本の本文とリンク、JavaScriptの構文、配色の保存と同期 |
| `check_build.py` | 参照の抜け・重複、古い生成物などを検出できるか |
| `check_install.py` | コピーと手動選択、保存するHTMLのバイト列、配布ZIPの再現性、ファイル構成、リンクとチェックサム |
| `test_notation.js` | 本体のルビ変換関数で、指定の境界・不完全な入力・リンクの保持・二重変換の防止を確認 |
| `test_release.py` | 日付と連番、更新履歴の抽出、下書きの作成条件と上書き防止（通信なし） |

`check_theme.py` は一時ディレクトリで見本を生成します。手元の `preview/` は変更しません。配色だけを検査する場合は `python3 tools/check_color_mode.py` を実行します。Node.jsがない環境では、Pythonから呼び出すJavaScriptの検査は省略されます。出力の `SKIP` を確認してください。

## ブラウザでの確認

### 基本の見本

```sh
python3 tools/preview.py --font System
python3 -m http.server 8000 --bind 127.0.0.1 --directory preview
```

ブラウザで `http://127.0.0.1:8000/` を開きます。サーバーの起動中は別のターミナルでリポジトリのルートから見本を生成し、ページを再読み込みします。終了は Ctrl＋C です。

| 確認する画面 | `preview/` 内のファイル |
| --- | --- |
| 投稿一覧の先頭・中間・末尾・全一ページ | `index.html`、`index-middle.html`、`index-last.html`、`index-single.html` |
| 個別投稿の最新・中間・最古 | `permalink.html`、`permalink-middle.html`、`permalink-oldest.html` |
| 日付別の一覧で前後・以後・以前に投稿がある場合 | `day.html`、`day-previous.html`、`day-next.html` |
| 検索結果がない場合 | `empty.html` |

フォントとにじみは見本右下の「表示確認」から変更できます。異なる初期設定を見比べるには、出力先を分けます。次の例では `http://127.0.0.1:8000/dark/` に青磁明朝・にじみあり・暗い配色の見本ができます。

```sh
python3 tools/preview.py --font Seiji --ink-bleed --color-mode dark --output-dir preview/dark
```

`--font` は明朝体なら `System` または `Seiji`、ゴシック体なら `SystemGothic` または `SeijiGothic` です。`--color-mode` は `auto`・`light`・`dark` の三択です。ブラウザに保存済みの配色があれば、初期設定より優先されます。

### 変更箇所に合った見本

次の表から該当するコマンドを選びます。各出力先の `index.html` が入口です。先ほどのサーバーで `preview/settings/index.html` を開く場合のアドレスは `http://127.0.0.1:8000/settings/` です。

| 確認する内容 | コマンド |
| --- | --- |
| フォント・行長・配色・プロフィール画像・追加CSS | `python3 tools/settings_preview.py --output-dir preview/settings` |
| 段落の字下げ・天付き・見出しの余白 | `python3 tools/paragraph_preview.py --output-dir preview/paragraph` |
| ルビ・コードの記法 | `python3 tools/aozora_ruby_preview.py --output-dir preview/aozora-ruby` |
| 斜体と傍点 | `python3 tools/emphasis_preview.py --output-dir preview/emphasis` |
| 数字の向き・リンクや太字の境界 | `python3 tools/numbers_preview.py --output-dir preview/numbers` |
| 和文と欧文の間の空き | `python3 tools/autospace_preview.py --output-dir preview/autospace` |
| 約物の詰め | `python3 tools/punctuation_preview.py --output-dir preview/punctuation` |
| 出典・小さい字・図注 | `python3 tools/source_notes_preview.py --output-dir preview/source-notes` |
| 複合投稿の本文・画像・見出し・引用 | `python3 tools/npf_preview.py --output-dir preview/npf` |
| 複合投稿のリストの階層 | `python3 tools/npf_lists_preview.py --output-dir preview/npf-lists` |
| 質問と回答 | `python3 tools/answer_preview.py --output-dir preview/answer` |
| 話者の画像と名前 | `python3 tools/speaker_preview.py --output-dir preview/speaker` |
| リブログの原投稿と追記 | `python3 tools/reblog_continuous_preview.py --output-dir preview/reblog-continuous` |
| 投票パネルと前後の本文 | `python3 tools/poll_side_preview.py --output-dir preview/poll-side` |

比較画面の「採用前」は各機能を検討した時点の組版です。青磁は採用前・採用後ともに[共通の配信用CSS](https://metasta.github.io/seiji-fonts/web/latest.css)から取得します。フォントの版は配信元の更新に連動します。段落の見本では、`current` は採用前の段落書式、`book` は採用後の書式です。数字の見本では、`current` は本文全体の数字処理だけを除いた表示です。

比較用の入力・素材・当時の変換処理は `tools/fixtures/` にあります。自動検査でも一部を参照するため、現行テーマの変更に伴って過去の比較基準まで更新しないでください。

### 音声の見本

「荒城の月」の比較には、指定のMP3ファイルが必要です。音声はリポジトリに含みません。別の音源に誤った出典が付くのを防ぐため、生成時に[音源のSHA-256](materials.md#音声)を照合します。`--audio-file` には手元のファイルのパスを指定します。

```sh
python3 tools/audio_preview.py --audio-file /path/to/kojo-no-tsuki.mp3 --output-dir preview/audio
python3 tools/audio_design_preview.py --audio-file /path/to/kojo-no-tsuki.mp3 --output-dir preview/audio-design
```

### Tumblrでの確認

手元の見本には、投稿保存時のHTMLの変更や外部プレーヤーの動作まで再現できない部分があります。テンプレートや投稿の記法を変更した場合は、Tumblrのプレビューで組版を確認します。公開時はブログの一覧と固定リンクの両方で、本文・画像・話者の欠落や重複がないか確認してください。編集画面だけで発生した例は[検証記録](verification.md)にあります。

## 配布用ZIPの作成

通常は [Check Nagame](../.github/workflows/check.yml) の下書き作成時に、検査済みのコミットからZIPを生成します。手元で作成する場合の手順は次の通りです。

版番号は `src/theme.html` 冒頭のコメントで指定します。版番号を変更したら、HTMLの生成と検査を済ませます。配布するファイルをコミットし、そのコミットがGitHubから参照できる状態で、次のコマンドを実行します。

```sh
python3 tools/package_theme.py --output-dir dist --source-ref "$(git rev-parse HEAD)"
```

`--source-ref` は配布物内のGitHubリンクの参照先です。配布物の内容は手元のファイルから取得するため、指定したコミットと手元の内容を一致させてください。その版のタグでも指定できます。

`dist/` に同じ内容のフォルダーとZIPができます。中身は `nagame-theme.html`、`install.html`、`README.md`、`LICENSE.txt`、`CHANGELOG.md`、`SHA256SUMS` の6点です。ZIP内のREADMEから、同梱のファイルは直接、それ以外の資料は指定した版のGitHubで開けます。

ZIP用の `install.html` は `tools/install_page/` から生成する単独のページです。テーマ本体と同じHTMLを内蔵し、コピーとファイル保存に対応します。このページだけを生成する場合は次のコマンドを実行します。

```sh
python3 tools/build_install.py --output dist/install.html --source-ref "$(git rev-parse HEAD)"
```

### 紹介ページとリリースの連動

GitHub Releases の正式版には、`v2026.12.17` の形式のタグと、同じ版の配布用ZIPを指定します。ZIPの添付後にリリースを公開します。

[Publish Nagame for installation](../.github/workflows/publish-theme.yml) は、正式版の公開時に GitHub の Latest に指定した版を取得します。ZIP内のHTMLがタグのHTMLと一致し、版番号がタグと一致する場合に限り、[導入用のコード](https://metasta.github.io/nagame/nagame-theme.txt)を更新します。旧URLの転送には `master` の [tools/pages/index.html](../tools/pages/index.html) を使用します。公開するファイルは転送用の `index.html` と配布用の `nagame-theme.txt` の2点です。

配信後の `verify` では、公開先から取得したコードをタグのHTMLと照合します。

初回の設定は `metasta/nagame` で実施します。

1. Settings → Pages で Source に GitHub Actions を指定します。
2. Settings → Environments の `github-pages` で公開元の制限を確認します。手動実行にはブランチ `master`、リリース時の実行にはタグ `v*.*.*` の許可が必要です。
3. Actions から上記のワークフローを `master` で手動実行します。[旧URL](https://metasta.github.io/nagame/)の転送と、導入用のコードと配布用HTMLの一致を確認します。

配布の再試行、Latest の指定変更、転送先の変更の際は手順3を実行します。

## 実装上の注意点

表示の規則と設定の初期値は[組版と表示の仕様](layout.md)を参照してください。

### Tumblrの変数とJavaScript

- 設定の識別名には英字を使用し、選択肢の `title` に日本語を記します。識別名に日本語を含めると、設定値が展開されず、CSSに `{select:…}` が残った例があります。識別名や保存値を変更する際は、旧版の設定を引き継げるか確認します。
- インラインスクリプトはASCIIで記述し、日本語はUnicodeエスケープで表します。TumblrではJavaScript内の `${name}`、正規表現の `{4}` や `\p{Script=Han}` もテーマ変数として削除される場合があります。文字種の判定には `Script_Extensions` と `General_Category` を使用します。
- Tumblrのプレビューで `\t` や `\n` が制御文字に戻ると、正規表現が構文エラーになります。空行の判定には `\x09`・`\x0a`・`\x0d` と半角空白を指定します。

### フォントとプロフィール画像

- 「Font」の値は `--font-reading` と `body` の `data-reading-font` の両方に渡します。ゴシック体の判定には保存値の末尾の `sans-serif` を参照します。設定変更時は、タグなし・`shinji`・`seiji`・`kyuji` で本文と日付、操作欄のフォントを確認します。
- [青磁の配信用CSS](https://metasta.github.io/seiji-fonts/web/latest.css)では `Nagame Seiji` と `Nagame Seiji Sans` が保存値に対応する名前です。明朝体・ゴシック体とも字重400と700を確認します。配信の詳細は[配信元の仕様](https://github.com/metasta/seiji-fonts/blob/main/docs/webfonts.md)を参照してください。
- `AvatarShape` は `ShowAvatar` の外で取得します。タイトル下の画像を非表示にした場合も、質問・回答・リブログの話者と代替画像に形の指定が必要です。

### 投稿の変換順序

1. 複合投稿（NPF）の元の文字列と照合してリストの階層を復元し、投稿者ごとの区切りを保ったまま図注をまとめます。
2. `markCodeSpans` で段落・リスト項目ごとに指定の範囲を確認し、末尾から順に `Range` で内容を `code` に移します。続いて `aozoraRuby.convert` でルビを処理します。この順序で、コード内の記法が文字のまま残ります。
3. `needsBodyLayout` では、ルビの読みと空白を除いて説明文の長さを判定します。`［＃図注］` で指定した段落は判定の対象外です。音声の見出しは `moveAudioHeading` でプレーヤーにまとめます。リブログでは投稿者ごとの本文をつなぐ前に処理します。
4. `prepareJapaneseEmphasis` で強調の範囲を決め、`prepareSmallNotes` で小さい字の段落を分類してから、`prepareProseParagraphs` で通常の段落の字下げを決めます。本文の長さだけで詩や出典と判定する処理はありません。
5. `prepareVerticalNumbers` で本文の数字を処理します。強調内と本文で `verticalNumberRanges` と `applyNumberRanges` を共有します。数字の途中でリンクや書式の範囲が切れる場合は、一つに組み直しません。`Intl.Segmenter` で書記素の境界を判定し、結合文字や異体字を保ちます。

### 組版と再計測

- 段落や数字の書式は、対象全体のスタイルを取得してからまとめて変更します。`scheduleLayout` では、画面幅の変更、画像の読み込み、`document.fonts.ready` と `loadingdone` の通知を受けて再計測します。同じフレーム内の処理は `requestAnimationFrame` で一つにまとめます。
- 本文の見出しには `h1` から `h6` まで `.npf-body-heading` を付けます。段の先頭では `.npf-leading-heading` の前余白を除き、図版の配置で見出しが前の段に移った場合は余白を戻します。投稿タイトルとプレーヤー内の見出しは対象外です。
- 短い数字の `inline-block` は、Safariで数字の前だけに空きが入る現象への対策です。`text-indent: 0` で段落の字下げを解除し、`text-decoration: inherit` でリンク直下の傍線を続けます。
- 和欧文間の空きと約物の詰めはCSSで調整します。`text-autospace` と `text-spacing-trim` はブラウザの対応を調べた上で、フォントごとに実際の字間を確認してください。
