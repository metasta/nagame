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
python3 tools/check_install.py
```

`--check`はソースと生成物が一致しない場合に失敗し、ファイルを修復しません。別の場所へ出力する場合は`--output /path/to/nagame-theme.html`を指定します。ビルドは文字列を整形・圧縮せずに結合します。`CustomCSS`はテーマのCSSの最後に置き、利用者の追加指定で上書きできる順にしています。

Python 3.10以降を使います。追加のPythonパッケージやnpmパッケージは不要です。Node.jsがない場合はJavaScriptの実行検査を省略し、その旨を表示します。

## 設定名とフォントの更新

独自設定は`src/theme.html`の英字の識別名を保ち、選択肢の`title`を日本語で表示します。日本語を含む設定名では、編集画面に項目が表示されても、設定変数が展開されず`{select:…}`がCSSに残ることを確認しました。英字との併記でも同じ結果だったため、項目名の日本語化は行いません。設定名や保存値を変更するときは、既存ブログの値を引き継げるか確認してください。

日付の書体は`--font-reading`を使い、投稿全体のタグによる書体の指定も引き継ぎます。プロフィール画像の形は、`AvatarShape`を`ShowAvatar`の外で受け取り、タイトル下の画像を非表示にした場合も投稿内の話者画像へ適用します。形の変更時は、記名・匿名・リブログの話者と代替画像を確認してください。

書体の選択は、本文の`--font-reading`に加え、`body`の`data-reading-font`にも渡します。青磁の選択時は`--font-ui-seiji`、端末書体の選択時は`--font-ui-system`をUIに使います。`oldfont`系と`newfont`系の範囲でも、本文書体とUI書体を対応させます。開発用プレビューで書体を切り替えるときも、CSS変数とこの属性を同時に更新してください。

題名の字重は700とし、青磁明朝・青磁ゴシックのRegular（400）とBold（700）を使います。確認時は見出し・`strong`・インラインの字重指定と、UIの太字を分けて調べてください。

青磁の配信用CSSは`src/theme.html`の`<link>`で、固定URLの`latest.css`を読み込みます。配信側が提供する`Nagame Seiji`と`Nagame Seiji Sans`は、それぞれ`Seiji Mincho`と`Seiji Gothic`の別名で、長雨の設定に保存する名前を維持できます。各400・700の`@font-face`には`font-display: swap`があり、参照先はリリース版と内容のハッシュを含むWOFF2です。長雨は必要な書体・字重を読み込み、`document.fonts.ready`と`loadingdone`の後に再組版します。[配信用CSS](https://metasta.github.io/seiji-fonts/web/latest.css)・[配信元の仕様](https://github.com/metasta/seiji-fonts/blob/main/docs/webfonts.md)

青磁のリリース公開後は配信元のActionsがWOFF2とCSSを公開します。先行版も対象とし、通常はタグの版番号が最大の公開版を選びます。2026年12月8日に確認した`latest.css`はv0.900で、HTTPキャッシュは`max-age=600`でした。次回のページ読み込みでCSSを再取得すると新版に追従し、開いたままのページは即時には切り替わりません。キャッシュ期間をテーマの更新間隔として固定せず、配信元の運用を参照してください。

現行テーマは馬酔木の`@font-face`と選択肢を持ちません。旧`Asebi`の保存値が残った場合は、未定義のファミリーに続く端末明朝へフォールバックします。更新時に設定画面で書体を選び直す案内を保ちます。`oldfont`・`trad`・`classical`・`kyuji`は青磁明朝へ対応させます。過去の比較資料に同梱した馬酔木は更新せず、当時の版とライセンスを[素材記録](materials.md)に残します。

## 和欧文間隔の変更

和欧文間の空きは、CSSだけで表示時に調整します。本文へJavaScriptで空白文字を挿入する処理は追加しません。適用範囲と例外は`src/theme.css`の次の指定にまとめます。

```css
.typeset, .site-title, .post-date, .tags,
.speaker-person, .reblog-author, .answer-person { text-autospace: normal; }
rt, code, kbd, samp, pre { text-autospace: no-autospace; }
```

`normal`は和文と欧文・数字の文字種に応じて空きを付け、既定の`insert`動作では入力済みの空白がある境界に追加しません。空き量はCSS標準の1/8icで、四分アキの指定ではありません。互換性のため`insert`キーワードを明記せず、`normal`だけを指定します。[CSS Textの定義](https://www.w3.org/TR/css-text-4/#text-autospace-property)では、縦組みで正立する英数字と縦中横は対象外です。Safariで短い数字の前へ空きが入る挙動には、後述の数字の箱で対処します。ルビの親文字には自動空きを適用し、読みの`rt`では抑制します。

ブラウザの既定値や対応状況は同一とは限らないため、プロパティの認識や計算済みの値だけで表示の結果を判断しないでください。和文と横倒しの英字・数字、リンク境界、ルビ、入力済みの空白、正立・縦中横、コード、長文の改段を、自動空きの有無で比較します。文章ブロックには横組みの短いリブログ説明や印刷時の文章も含まれます。文字列・リンク先・入力済み空白の保持と、段の重なり・横へのはみ出しを確認してください。

和欧文間隔だけを比較する場合は、次の見本を生成します。

```sh
python3 tools/autospace_preview.py --output-dir preview/autospace
```

4書体の各ページに10条件を表示し、`normal`と`no-autospace`を切り替えられます。元の文字列は`cases.json`、境界の計測用要素は`alpha-before`・`alpha-latin`・`alpha-after`などのIDで参照できます。短い計測例は均等配置を解除して空き量を測り、長文の例だけ本番と同じ段組みを維持します。公開テーマと投稿は変更しません。

## 約物詰め

文章ブロックには、対応環境でのみ`text-spacing-trim: trim-start`を指定します。行頭の開き括弧を詰め、連続する句読点・括弧も標準の規則で調整します。ルビの読みとコード類には`space-all`を指定し、文字列や入力済みの空白を書き換える処理は加えません。

```css
@supports (text-spacing-trim: trim-start) {
  .typeset { text-spacing-trim: trim-start; }
  .typeset :is(rt, code, kbd, samp), pre { text-spacing-trim: space-all; }
}
```

未対応環境では`@supports`の中の追加ルールを適用しません。Safari 27.2では比較用の4値すべてが未対応でした（2026年12月8日確認）。対応判定の定義は[CSS Conditional Rules](https://www.w3.org/TR/css-conditional-3/#at-supports)を参照してください。

比較用の見本は次のコマンドで生成します。

```sh
python3 tools/punctuation_preview.py --output-dir preview/punctuation
```

`normal`・`trim-start`・`space-first`・`space-all`の違いを、4書体の縦組みで比較します。値は初回のレイアウト計測前に選び、切替時はページを読み直します。値の認識と実際の字形・送り量の変化は別に確認します。採用時のIAB比較では端末明朝・端末ゴシック・青磁ゴシックで行頭の開き括弧や連続する約物の空きが縮まり、青磁明朝では値による差がありませんでした。当時の比較に含めた馬酔木明朝2の結果は検証記録に残しています。処理はフォントにも依存するため、`@supports`の成立だけで実際に詰まるとは判断しません。`vpal`による全体の比例詰めは代替にしません。値とフォント依存の定義は[CSS Text Level 4](https://www.w3.org/TR/css-text-4/#text-spacing-trim-property)、比較の結果は[検証記録](verification.md)を参照してください。

## 明示型ルビ

本文段落の`｜親文字《よみ》`は、`src/typesetting.js`でNPFの元テキスト照合後・長短の分類前に変換します。全角の開始記号を必須とし、同じTextノードで完結する指定だけを対象とします。無効な記法を含む段落は全体を保持します。既存のruby・コード・操作部品は除外し、文字列からHTMLを解釈する処理はありません。

`tools/fixtures/aozora-ruby/test_notation.js`は、本体のマーカー間の実関数を抽出して検査します。見本側に変換処理の複製はありません。見本は本体の変換後に、ルビ数・元のリンク・保護対象を検査します。

```sh
node tools/fixtures/aozora-ruby/test_notation.js
python3 tools/aozora_ruby_preview.py --output-dir /path/to/output
```

## 語句単位の傍点と短い数字

`prepareJapaneseEmphasis`は、本文の整理と短いキャプションの分類を終えたあと、最初のレイアウト計測前に実行します。本文の`.typeset`内で、外側の一つの`i`・`em`を強調単位とします。内側の`i`・`em`は同じ単位に含め、リンクやインライン要素で分かれていても本文全体から和文の有無を判定します。文字種ごとの切替で斜体と傍点が混在するのを避けるためです。[TumblrのNPF仕様](https://github.com/tumblr/docs/blob/master/npf-spec.md#inline-formatting-within-a-text-block)では通常の斜体は`i`に出力されます。

判定では、各書記素の先頭がUnicodeの`Script_Extensions`（Han・Hiragana・Katakana）に属し、かつ`General_Category`がLetterまたはNumberであるかを調べます。仮名・漢字などがあれば、変換対象のTextノード全体を生成用の`span`で包み、英数字も含めて通常体と傍点にします。欧文だけなら元の斜体を保ちます。括弧はLetter・Numberの条件に当たらないため、`「The Book of Tea」`も括弧だけでは和文と判定しません。ルビの読みやコード類は和文の判定からも除き、`lang`属性だけで分ける処理は行いません。親の`i`・`em`、元の文字列、リンクとルビの要素構造を保ちます。

`\p{Script=Han}`などの短いプロパティ名は、Tumblrのテーマ展開で波括弧の部分が削除され、JavaScriptが構文エラーになることを確認しました。そのため、上記の長いプロパティ名による組合せを使います。ローカルでの構文検査だけでなく、実際の編集画面でプレビューを更新した後にも、正規表現が保持されることを確認してください。

和文を含む単位では、`Intl.Segmenter`の書記素単位で短い数字の範囲を調べます。独立した半角数字が1桁なら正立、2桁なら縦中横にします。前後の空白を除いた文字が和文の境界か強調単位の端である場合に限り、`第12巻`と`12月12日`の先頭も同じ扱いにします。`A12/B12`・`10kg`・`10%`・`3.14`・`2026`・URLなどは欧文・数値のまとまりとして保護します。ルビの読みは本文につなげず、コードなどの除外範囲は不透明な境界として扱うため、数値がその範囲を越えて結合されません。数字全体が同じTextノードに収まる場合だけ変換し、リンクなどをまたいで一つの縦中横へ再構築することはありません。

自動生成する数字要素には`.nagame-auto-number`と`.upright`または`.tcy`を付けます。既存の明示した`.tcy`・`.upright`は保ち、縦中横の内部へ新たな傍点spanを入れず、その要素自身に傍点を指定します。縦中横は傍点に対して全体を1字として扱います。[CSS Writing Modesの縦中横の配置](https://www.w3.org/TR/css-writing-modes-4/#text-combine-layout)を参照してください。数字の自動変換には`text-combine-upright: all`の対応も必要です。

生成した`.nagame-japanese-emphasis`には、`font-style: normal`、`text-emphasis: filled sesame`、`text-emphasis-position: over right`を指定します。これはテーマ内部の表示用クラスで、投稿者が入力するための指定ではありません。太字の指定は変更しません。位置とルビの扱いは[CSS Text Decoration](https://www.w3.org/TR/css-text-decor-3/#emphasis-marks)に従い、印刷時に本文が横組みへ変わる場合は上側へ傍点を表示します。

ルビの読み・コード類・スクリプト・テンプレート・SVG・数式・入力操作部・図版や媒体の内部・横組みの短いキャプションは、その子孫も傍点への変換から除外します。本文扱いの長い元画像キャプション（`.speaker-original-long-caption`）は対象に含めます。生成した傍点の範囲も除外し、再実行で二重に包まないようにします。CSSの傍点指定または`Intl.Segmenter`に未対応の場合は変換せず、元の斜体を保ちます。JavaScriptが無効な場合も変換しません。

ルビの読みの通常体は別のCSS指定です。組版済みの`.typeset`内の`rt`・`rp`とその全子孫に`font-style: normal`と`text-emphasis: none`を指定し、読みの内側の`em`などによる斜体を抑えます。`Intl.Segmenter`が使えない場合も、このCSSは有効です。

`em`は文章の意味としての強調を表し、class付きの`span`は表示を指定するための要素です。比較試作にあった`.nagame-emphasis`の手動指定は本番には設けません。通常の投稿は斜体操作、HTMLで意味としての強調を記す場合は`em`で指定できます。[HTMLの`em`の定義](https://html.spec.whatwg.org/multipage/text-level-semantics.html#the-em-element)を参照してください。

```sh
python3 tools/emphasis_preview.py --output-dir preview/emphasis
```

比較見本では、4書体ごとに`current`（すべて斜体の比較用表示）と`japanese`（和文を含む語句全体を傍点）を切り替えます。本番と同じ判定を使い、和欧混在、数字の境界、結合文字・異体字、入れ子、ルビ、リンク、コードと短いキャプションの除外を確認します。比較の切替は生成用クラスのCSSを変えるだけで、公開テーマや投稿の保存操作は行いません。

## 段落の字下げと間隔

`prepareProseParagraphs`は本文整理と傍点処理の後、最初のレイアウト計測前に実行します。通常の本文段落に`.nagame-prose-paragraph`を付け、追加の字下げが必要な段落に`.nagame-prose-indent`を付けます。初行1emの字下げを使い、候補段落同士が続く場合だけ`margin-block-start`を0にします。元の文字列・空白・リンク・ルビは保ちます。分類は初期化時の1回です。 空白判定には文字コード9・10・13・32を使います。制御文字のエスケープは実Tumblrのプレビューで文字へ復号され、正規表現が構文エラーになるため使いません。

見本は本番と同じ分類処理を使います。採用済みの`book`と、CSSで段落書式だけを採用前へ戻す`current`を比較できます。見出し前後の余白は両モードとも修正版です。

```sh
python3 tools/paragraph_preview.py --output-dir preview/paragraph
```

4書体の各ページで`current`と`book`を選べます。切替時は`paragraph`クエリを付けてページを読み直し、headで表示モードを決め、図版や投票も初回から再配置します。CSSを切り替えて`resize`を送るだけでは図版の配置キャッシュが残るため、再読込みを使います。

候補は投稿本文と本文扱いの長いキャプションにある、通常の縦組み`p`です。引用・会話・リスト・話者名・質問の吹き出し・媒体UI・短い横組みキャプション、および構造で区別できる出典などは既存の書式を保ちます。普通の`p`に直接書かれた出典は、内容から推測して除外しません。段落間の余白を0にするのは候補同士が連続する場合に限り、先頭ブロックの余白、話者名と本文の間隔、見出し前後の配置は変えません。

先頭に入力済みの全角空白やNBSPがある段落は、空白を削除せず追加字下げだけを0にします。判定前に`trimStart()`などで意味のある空白まで除かないでください。インラインの`text-indent`（0を含む）、計算済みの非0の字下げ、中央・末尾揃え、`br`を含む段落なども尊重し、自動字下げの候補から外します。

普通の`p`だけで書かれた詩と散文は、文書構造だけでは区別できません。[NPFのTextブロック](https://github.com/tumblr/docs/blob/master/npf-spec.md#text-block-basic-subtypes)にも詩専用のsubtypeはありません。HTMLに`.nagame-preserve-paragraphs`を付けた段落や範囲は自動調整の対象外にできます。Tumblrにクラスが保存されることを公開画面でも確認してください。段落の短さや、かぎ括弧で始まることだけでは詩・会話と判定しません。

初行1emと通常の行間を段落間にも使う案は、[JLREQの段落字下げ](https://www.w3.org/TR/jlreq/#line_head_indent_at_the_beginning_of_paragraphs)と[段落間処理](https://www.w3.org/TR/jlreq/#processing_of_space_between_paragraphs)を参考にしています。[行頭の開括弧](https://www.w3.org/TR/jlreq/#positioning_of_opening_brackets_at_line_head)には複数の処理方式があります。字下げの処理では文字列や字幅を変更せず、対応ブラウザでの約物詰めは前述のCSS指定で行います。

## 本文見出しの前後

本文のh1〜h6に`.npf-body-heading`を付け、論理方向で前に1.9rem、後に0、後側の内余白に.75remを指定します。最初に物理marginを0へ戻し、横組み印刷でも左余白が残らないようにします。投稿のTitle欄と媒体UI内の見出しは除外します。

従来はh1・h2だけが対象だったため、第3・第4階層を使った段落見本で古い左余白が現れました。過去の修正が消えたものではありません。先頭の本文要素だけをラッパー越しに調べ、`.npf-leading-heading`を付けます。このクラスの前余白を0にするのは、現在も最初のルート子またはその中にある場合だけです。図版配置で前段へ結合された後は通常の前余白へ戻ります。

## 縦組み全体の数字の向き

`prepareVerticalNumbers`は`.typeset`全体と`.site-title`を対象に、和文の中で独立したASCII数字1桁を正立、2桁を縦中横にします。本文だけでなく題名・説明・質問・出典・台詞も対象です。各root自身と、段落・見出し・箇条書き・div・section・footer・figcaption・`.chat-line`などを判定単位にします。root直下の裸Textも扱い、別ブロックを越えて数字を結合しません。単位とText親の計算済み`writingMode`を確認し、縦組み内に明示した横組みも保ちます。

数字のまとまりは`verticalNumberRanges`で判定し、和文の強調内とも共有します。3桁以上、型番・欧文、単位・小数・桁区切り・半角記号付きの数式や範囲、URL表示とメールアドレスを保護します。URLは日本語パスも保護し、全角括弧と和文の波ダッシュは和文の境界として扱います。数字だけのブロックは和文の文脈を持たないため維持します。

文字列・入力済み空白・リンク先は変更しません。数字全体が同一Textノードに収まる場合だけ`.nagame-vertical-number`と`.upright`または`.tcy`のspanを加え、途中のリンクや装飾を一つへ再構築しません。ルビの読みは連結から省き、コード・媒体・改行・別ブロックは不透明な境界です。既存の正立・縦中横と指定した文字の向きを保ち、生成済みの数字を二重に包みません。`i`・`em`は前後の文脈として読み、追加処理では再包装しません。強調内の数字は既存の強調単位で判定し、上記の共有関数を使います。話者ID・タグ・日付・横組みUIは各表示規則を保ちます。

正立・縦中横の短い数字には`display: inline-block`、`text-indent: 0`、`text-decoration: inherit`を指定します。対象は自動生成した`.nagame-auto-number`・`.nagame-vertical-number`、タグの`.tag-digits`・`.tag-tcy`、手動指定に付けた`.nagame-numeric-box`です。手動の`.tcy`・`.upright`は、内容が1〜2桁のASCII数字だけの場合にこのクラスを追加します。汎用の`.upright`を一括して箱に変えると長い文字列の折返しを妨げるため、対象を短い数字に限定します。

この箱は、Safari 27.2の文字サイズ16pxの見本で、短い数字の前だけに2pxの自動空きが入る挙動への対処です。箱の内側へ段落の字下げを引き継がないようにし、従来の数字の送りを保ちます。字面の前後の余白は書体によって異なるため、一律の位置補正は行いません。[CSS Writing Modesの縦中横の配置](https://www.w3.org/TR/css-writing-modes-4/#text-combine-layout)が定める1emの枠と、書体ごとに異なる字形の余白は区別します。

`text-decoration: inherit`はリンク直下の数字で傍線を続けるための指定です。装飾線は通常の継承とは別の規則で伝播し、インラインの箱の内部へは自動では伝わりません。リンクと数字の間に別の要素があり、その計算済みの装飾が`none`なら、祖先の線があっても数字内部では途切れる場合があります。この制約を残し、要素の入れ子を組み直す処理や別の罫線は加えません。[CSS Text Decorationの線の伝播](https://www.w3.org/TR/css-text-decor-3/#line-decoration)を参照してください。

```sh
python3 tools/numbers_preview.py --output-dir preview/numbers
```

統合見本は4書体・46ケース・5投稿です。`context`は採用済みの全域処理、`current`は追加の処理の呼出だけを止めた比較用表示で、過去のテーマ全体の再現ではありません。強調内の共有判定は両方で有効です。query付きの再読込みで初回の図版計測前から組み直します。説明文の裸Textと段落、数字入り題名、質問、出典、台詞先頭、強調内の括弧とURL、縦組み中の横組み指定、ブロック境界に加え、長い正立範囲の折返しと、リンク内に入れ子の要素がある数字も含めています。数字の作例は確認用に作成し、長文用の『茶の本』の抜粋とは区別しています。

この自動判定は長雨の保守的な方針です。[JLREQの縦組みの欧字・数字](https://www.w3.org/TR/jlreq/)は、単独1字の正立、単語や文章の横倒し、一般的な2桁の縦中横を説明しますが、唯一の自動変換規則を定めるものではありません。[CSS Writing Modes](https://www.w3.org/TR/css-writing-modes-4/#text-combine-upright)の`digits`全体指定による桁区切りの部分変換の例も踏まえ、まとまりを先に保護します。`Intl.Segmenter`と`text-combine-upright: all`に未対応なら追加処理を行いません。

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

`--font`には、明朝体の`System`・`Seiji`、またはゴシック体の`SystemGothic`・`SeijiGothic`を指定します。にじみ効果の確認には`--ink-bleed`を追加します。たとえば青磁とにじみ効果を合わせて確認する場合は、次のように実行します。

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

案内ページから14条件へ移動できます。各条件は同じ7投稿を使い、4書体、行長26／44、にじみ、明暗、ヘッダー各部の非表示、プロフィール画像の丸／四角、配色変更、追加CSSを確認します。四角の条件には、タイトル下の画像を表示する場合と非表示にする場合があります。全組合せの網羅検査ではありません。条件は生成先の`cases.json`に記録します。見本専用の保存キーを使うため、本番ブログの配色選択には影響しません。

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

版番号はHTML冒頭から取得します。テーマHTML、導入ページ`install.html`、README、ライセンス、更新履歴とSHA256SUMSを一つのフォルダーとZIPへ出力します。READMEの開発資料へのリンクは、指定したGitHubの版へ変更します。編集ソースとHTMLが一致しない場合は生成を止めます。

## 導入ページ

導入ページのソースは`tools/install_page/`、生成処理は`tools/build_install.py`にあります。テーマに組み込む`src/`とは分け、導入ページでテーマのJavaScriptやWebフォントを実行・読み込みしません。

```sh
python3 tools/build_theme.py
python3 tools/build_install.py --output /path/to/install.html --source-ref <commit-or-tag>
python3 tools/check_install.py
```

生成済みの`nagame-theme.html`と編集用ソースが一致することを確認してから、コピー・保存用の内容を内蔵します。リンク先を固定するため、`--source-ref`には配布対象のコミットまたはタグを指定します。`package_theme.py`も同じ生成HTMLから導入ページを作るため、配布ZIPの`install.html`と`nagame-theme.html`は同じ内容を提供します。

コピーはClipboard APIの完了後に成功を表示し、利用できない場合はソースの手動選択へ切り替えます。保存用のHTMLは元のUTF-8バイト列から作り、改行やTumblrの変数・スクリプトを保持します。ページ内のソース表示は読み取り専用です。検査では閉じタグを含む原稿の埋込み、コピー失敗時の案内、保存内容の一致、配布ZIPとSHA256SUMS、生成物の再現性を確認します。
