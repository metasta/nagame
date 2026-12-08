# 開発手順

## ソースと配布HTML

編集は`src/`で行い、`python3 tools/build_theme.py`で`nagame-theme.html`を再生成します。配布時とTumblrへの導入時には、生成したHTML一枚を使います。

| ファイル | 役割 |
| --- | --- |
| `src/theme.html` | Tumblrの変数・ブロック、投稿のHTML、設定項目 |
| `src/theme.css` | 組版、画面幅への対応、明暗の配色、印刷 |
| `src/appearance-init.js` | 初回描画前に保存した配色を適用 |
| `src/appearance-controls.js` | 訪問者の配色選択、保存、別タブとの同期 |
| `src/typesetting.js` | 投稿構造の整理、縦組みの段と媒体の配置 |

```sh
python3 tools/build_theme.py
python3 tools/build_theme.py --check
python3 tools/check_theme.py
python3 tools/check_build.py
```

`--check`はソースと生成物が一致しない場合に失敗し、ファイルを修復しません。別の場所へ出力する場合は`--output /path/to/nagame-theme.html`を指定します。ビルドは文字列を整形・圧縮せずに結合します。`CustomCSS`はテーマのCSSの最後に置き、利用者の追加指定で上書きできる順にしています。

Python 3.10以降を使います。追加のPythonパッケージやnpmパッケージは不要です。Node.jsがない場合はJavaScriptの実行検査を省略し、その旨を表示します。

## 設定名とフォントの更新

独自設定は`src/theme.html`の英字の識別名を保ち、選択肢の`title`を日本語で表示します。日本語を含む設定名では、編集画面に項目が表示されても、設定変数が展開されず`{select:…}`がCSSに残ることを確認しました。英字との併記でも同じ結果だったため、項目名の日本語化は行いません。設定名や保存値を変更するときは、既存ブログの値を引き継げるか確認してください。

日付の書体は`--font-reading`を使い、投稿全体のタグによる書体の指定も引き継ぎます。プロフィール画像の形は、`AvatarShape`を`ShowAvatar`の外で受け取り、タイトル下の画像を非表示にした場合も投稿内の話者画像へ適用します。形の変更時は、記名・匿名・リブログの話者と代替画像を確認してください。

書体の選択は、本文の`--font-reading`に加え、`body`の`data-reading-font`にも渡します。馬酔木・青磁の選択時は`--font-ui-seiji`、端末書体の選択時は`--font-ui-system`をUIに使います。`oldfont`系と`newfont`系の範囲でも、本文書体とUI書体を対応させます。開発用プレビューで書体を切り替えるときも、CSS変数とこの属性を同時に更新してください。

題名の字重は700とし、馬酔木には[font-synthesis-weight: none](https://www.w3.org/TR/css-fonts-4/#font-synthesis-weight)を継承させます。計算済みの字重が700でも、単独のLight面を人工的に太くせず描画します。青磁ゴシックの実Boldは妨げません。端末書体へ戻す範囲では合成の指定を`auto`へ戻します。確認時は見出し・`strong`・インラインの字重指定と、UIの実Boldを分けて調べてください。

WebフォントのURLは`src/theme.css`にまとめています。青磁は版番号付き、馬酔木は版番号なしのファイル名です。フォントのリリースと配信ファイルの更新は別なので、更新時は配信元のファイル、版、ライセンスを確認し、READMEの記載とURLのキャッシュキーをそろえます。`?v=…`はキャッシュを区別するための値で、ファイル内容の固定にはなりません。開発用の凍結資料に同梱したフォントは、公開テーマの参照先を変えても更新されません。

## 和欧文間隔の変更

和欧文間の空きは、CSSだけで表示時に調整します。本文へJavaScriptで空白文字を挿入する処理は追加しません。適用範囲と例外は`src/theme.css`の次の指定にまとめます。

```css
.typeset, .site-title, .post-date, .tags { text-autospace: normal; }
rt, code, kbd, samp, pre { text-autospace: no-autospace; }
```

`normal`は和文と欧文・数字の文字種に応じて空きを付け、既定の`insert`動作では入力済みの空白がある境界に追加しません。空き量はCSS標準の1/8icで、四分アキの指定ではありません。互換性のため`insert`キーワードを明記せず、`normal`だけを指定します。縦組みで正立する英数字と縦中横の除外は、ブラウザの規則に従います。ルビの親文字には自動空きを適用し、読みの`rt`では抑制します。

ブラウザの既定値や対応状況は同一とは限らないため、プロパティの認識や計算済みの値だけで表示の結果を判断しないでください。和文と横倒しの英字・数字、リンク境界、ルビ、入力済みの空白、正立・縦中横、コード、長文の改段を、自動空きの有無で比較します。文章ブロックには横組みの短いリブログ説明や印刷時の文章も含まれます。文字列・リンク先・入力済み空白の保持と、段の重なり・横へのはみ出しを確認してください。

和欧文間隔だけを比較する場合は、次の見本を生成します。

```sh
python3 tools/autospace_preview.py --output-dir preview/autospace
```

5書体の各ページに10条件を表示し、`normal`と`no-autospace`を切り替えられます。元の文字列は`cases.json`、境界の計測用要素は`alpha-before`・`alpha-latin`・`alpha-after`などのIDで参照できます。短い計測例は均等配置を解除して空き量を測り、長文の例だけ本番と同じ段組みを維持します。公開テーマと投稿は変更しません。

## 約物詰めの比較

句読点・括弧の約物詰めは比較試作にとどめ、本番の指定は変更していません。Chromiumでは既定の`normal`による隣接約物の調整があり、同じ値の明示だけでは改善になりません。Safariでは対応しておらず、[WebKit公式の状況表](https://webkit.org/css-status/)でも`normal`・`trim-start`などは未実装とされています（2026年12月8日確認）。

```sh
python3 tools/punctuation_preview.py --output-dir preview/punctuation
```

`normal`・`trim-start`・`space-all`の違いを、5書体の縦組みで比較します。値の認識と実際の字形・送り量の変化は別に確認します。処理はフォントにも依存するため、`@supports`の成立だけでは採用を判断しません。`vpal`による全体の比例詰めは文脈に応じた約物詰めの代替にしません。値の定義は[CSS Text Level 4](https://www.w3.org/TR/css-text-4/#text-spacing-trim-property)、対応状況とフォント依存は[W3Cの解説](https://www.w3.org/International/articles/styling/inline-space.en)を参照してください。

## 和文に限定した傍点

`prepareJapaneseEmphasis`は、本文の整理と短いキャプションの分類を終えたあと、最初のレイアウト計測前に実行します。本文の`.typeset`内で`i`・`em`に含まれるTextノードを調べ、仮名・漢字などの和文の連続部分だけを生成用の`span`で包みます。親の`i`・`em`は残すため、文章の意味と欧文の斜体を保てます。[TumblrのNPF仕様](https://github.com/tumblr/docs/blob/master/npf-spec.md#inline-formatting-within-a-text-block)では通常の斜体は`i`に出力されます。

文字種はUnicodeの`Script_Extensions`（Han・Hiragana・Katakana）で判定し、言語属性だけでは分けません。日本語固有の句読点もこの判定に含まれますが、半角・全角の英数字とASCII由来の全角記号は元の斜体を保ちます。漢数字は和文として扱います。`Intl.Segmenter`の書記素単位で分割するため、結合文字や異体字セレクターはその親文字と同じ部分に残します。Textノードの範囲内だけで処理し、文字列・リンク・ルビの要素構造は書き換えません。

生成した`.nagame-japanese-emphasis`には、`font-style: normal`、`text-emphasis: filled sesame`、`text-emphasis-position: over right`を指定します。これはテーマ内部の表示用クラスで、投稿者が入力するための指定ではありません。太字は変更せず、馬酔木の合成太字禁止も保ちます。位置とルビの扱いは[CSS Text Decoration](https://www.w3.org/TR/css-text-decor-3/#emphasis-marks)に従い、印刷時に本文が横組みへ変わる場合は上側へ傍点を表示します。

ルビの読み・コード類・スクリプト・テンプレート・SVG・数式・入力操作部・図版や媒体の内部・横組みの短いキャプションは、その子孫も除外します。本文扱いの長い元画像キャプション（`.speaker-original-long-caption`）は対象に含めます。生成した傍点の範囲も除外し、入れ子の強調や再実行で二重に包まないようにします。CSSの傍点指定または`Intl.Segmenter`に未対応の場合は変換せず、元の斜体を保ちます。JavaScriptが無効な場合も変換しません。

`em`は文章の意味としての強調を表し、class付きの`span`は表示を指定するための要素です。比較試作にあった`.nagame-emphasis`の手動指定は本番には設けません。通常の投稿は斜体操作、HTMLで意味としての強調を記す場合は`em`で指定できます。[HTMLの`em`の定義](https://html.spec.whatwg.org/multipage/text-level-semantics.html#the-em-element)を参照してください。

```sh
python3 tools/emphasis_preview.py --output-dir preview/emphasis
```

比較見本では、5書体ごとに`current`（元の太字・斜体）と`japanese`（和文だけ傍点）を切り替えます。本番と同じ文字種判定を使い、和欧混在、結合文字・異体字、入れ子、ルビ、リンク、コードと短いキャプションの除外を確認します。比較の切替は生成用クラスのCSSを変えるだけで、公開テーマや投稿の保存操作は行いません。

## 検査の分担

`check_theme.py`は、生成物の一致、Tumblrブロックとスクリプト、37投稿・11ページの本文とリンク、質問・回答・リブログ・投票・NPFリストの入力保持を確認します。配色切替の実スクリプトはNode.jsのVMで実行し、保存値・保存拒否・別タブからの変更を含む動作を検査します。これはブラウザでのCSS描画の代用にはなりません。

`check_build.py`は、古い生成物、参照の抜けや重複などを検出するビルドの検査です。表示を変えた場合は、基本の見本と該当する形式の見本をブラウザで確認し、Tumblrの出力に関わる変更は公開ページでも照合します。

## 凍結した比較資料

`tools/fixtures/`には、採用前のテーマ、当時の変換処理、比較する入力と素材を残しています。本体の生成はこれらの変換処理に依存しません。過去の変換は固定した入力から同じ結果を作れるか確認し、現在の本体は内容保持などの条件で検査します。

一部の比較資料は検査コードからも参照しています。場所を変えるときは参照元を確認してください。生成物や検証記録の「採用前」は、その比較の基準となった時点を指します。

## 基本の見本

Python 3の標準ライブラリで、テーマにサンプル投稿を当てはめたHTMLを生成できます。このリポジトリのディレクトリで、次のコマンドを実行します。

```sh
python3 tools/preview.py --font System
```

`--font`には、明朝体の`System`・`Seiji`・`Asebi2`、またはゴシック体の`SystemGothic`・`SeijiGothic`を指定します。にじみ効果の確認には`--ink-bleed`を追加します。たとえば青磁とにじみ効果を合わせて確認する場合は、次のように実行します。

```sh
python3 tools/preview.py --font Seiji --ink-bleed --color-mode dark
python3 -m http.server 8000
```

ブラウザで次の見本ページを開きます。ファイルは`preview/`以下に生成され、設定を変えて生成するたびに上書きします。

| 用途 | 見本ページ |
| --- | --- |
| 一覧・最新（1/7ページ） | [index.html](http://localhost:8000/preview/index.html) |
| 一覧・中間（4/7ページ） | [index-middle.html](http://localhost:8000/preview/index-middle.html) |
| 一覧・最後（7/7ページ） | [index-last.html](http://localhost:8000/preview/index-last.html) |
| 一覧・全1ページ | [index-single.html](http://localhost:8000/preview/index-single.html) |
| 検索結果がない場合 | [empty.html](http://localhost:8000/preview/empty.html) |
| 個別投稿・最新とリアクション | [permalink.html](http://localhost:8000/preview/permalink.html) |
| 個別投稿・中間 | [permalink-middle.html](http://localhost:8000/preview/permalink-middle.html) |
| 個別投稿・最古 | [permalink-oldest.html](http://localhost:8000/preview/permalink-oldest.html) |
| 日付・前後の日へ移動可能 | [day.html](http://localhost:8000/preview/day.html) |
| 日付・以後の日だけ | [day-previous.html](http://localhost:8000/preview/day-previous.html) |
| 日付・以前の日だけ | [day-next.html](http://localhost:8000/preview/day-next.html) |

このプレビューは、固定サンプル37投稿を11種類のページに当てはめてレイアウトを確認するものです。Tumblrのテンプレート処理を完全には再現しないため、実際の投稿、リブログ、埋め込みプレーヤー、テーマ設定はTumblr上でも確認してください。

配色の初期値は`--color-mode auto`・`light`・`dark`で指定します。ブラウザに保存した訪問者の選択があれば、そちらが優先されます。

右下の「表示確認」を開くと、フォントとにじみ効果をその場で切り替えられます。この操作部分は開発用プレビューにだけ含まれ、本番のテーマには入りません。

変更後は、次のコマンドでテーマのブロックの対応と、Tumblrがスクリプト内でも変数と解釈して削除する波括弧トークンを検査できます。

```sh
python3 tools/check_theme.py
```

HTML側のテーマ変数は許可します。転送時の文字コードへの依存を避けるため、このテーマでは`script`内をASCIIで記述する方針とし、非ASCII文字も検出します（Unicodeエスケープは使用できます）。プレビューは一時ディレクトリに生成し、Node.jsがあれば生成後のJavaScriptも構文検査します。


## 設定の組合せ

```sh
python3 tools/settings_preview.py --output-dir preview/settings
```

案内ページから14条件へ移動できます。各条件は同じ7投稿を使い、5書体、行長26／44、にじみ、明暗、ヘッダー各部の非表示、プロフィール画像の丸／四角、配色変更、追加CSSを確認します。四角の条件には、タイトル下の画像を表示する場合と非表示にする場合があります。全組合せの網羅検査ではありません。条件は生成先の`cases.json`に記録します。見本専用の保存キーを使うため、本番ブログの配色選択には影響しません。

## 形式ごとの比較

音声・回答・NPF・連続リブログ・話者・投票の比較コマンドは[検証記録](verification.md)と各`tools/fixtures/*/README.txt`に記載しています。生成先は各ツールの`--output-dir`で変更できます。公開テーマや投稿は変更しません。

音声比較は、既存の「荒城の月」のMP3変換版を使う固定素材の見本です。別の音声に誤ったクレジットを付けないよう、入力のSHA-256を検査します。音声はリポジトリに同梱しません。

```sh
python3 tools/audio_preview.py --audio-file /path/to/kojo-no-tsuki.mp3 --output-dir preview/audio
python3 tools/audio_design_preview.py --audio-file /path/to/kojo-no-tsuki.mp3 --output-dir preview/audio-design
```

対象ファイルのSHA-256は`3cf6574c12c6eaae308ddd6e004ae5d33a0304231e565d79872a89a2770307ba`です。配布元と利用条件は[見本素材](materials.md)を参照してください。

## 配布ファイル

コミットした内容をGitHubへ反映したあと、そのコミットまたはタグを指定して配布ファイルを作ります。

```sh
python3 tools/package_theme.py --output-dir dist --source-ref <commit-or-tag>
```

版番号はHTML冒頭から取得します。テーマHTML、README、ライセンス、更新履歴とSHA256SUMSを一つのフォルダーとZIPへ出力します。READMEの開発資料へのリンクは、指定したGitHubの版へ変更します。編集ソースとHTMLが一致しない場合は生成を止めます。
