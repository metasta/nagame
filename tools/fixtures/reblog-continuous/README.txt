リブログ連続表示と投稿者ごとの改段を比較するローカル試作

目的と範囲
このケース集は、投稿者の名前と本文を表示する順序を保ちながら、本文を続けて組む表示と、投稿者の境界で改段する表示を比較する24件の合成入力です。元のtools/fixtures/reblog-ui/cases.jsonの15件とIDを保ち、長い原投稿と短い追記、双方が長いPhoto Caption、画像行で始まるText投稿、音声見出し付きの原投稿、二人がそれぞれ音声を持つ投稿の5件と、媒体先頭・空の履歴を組み合わせる内部検査1件を追加しています。
入力は既存の青空文庫抜粋、図版、出典HTMLを再利用・再構成したものです。このケース集の作成・実行では、canonicalのテーマ、公開テーマ、投稿本文を変更しません。ローカル比較の結果と、公開環境で確認した結果は分けて記録してください。

二つの表示モード
continuousは、投稿者の境界で強制的に改段せず、名前と本文を文書順に続けて組むモードです。名前の表示とリンクを残し、どの本文がどの履歴項目に属していたかを保持します。画像、プレーヤー、入れ子の引用など、独立した配置を要する部分ではフローを分けることがあります。
separateは、各投稿者の本文を別のフローにし、投稿者の境界で改段するモードです。名前や本文の内容・順序を変えず、continuousと段の終わりの余白を見比べます。
各ページの初期化では元ノードを移動して再利用し、名前・本文・画像・リンクの文書順を保ちます。モード切替は別ページへの移動です。本文や埋込みを複製して同じページで二重に動作させないことを確認します。退会済み名やPermalinkのない名前には、新たなリンクを付けません。

データ形式と期待値
cases.jsonはJSON配列です。idはページ名、labelとdescriptionは比較画面の説明です。post_typeはtextまたはphoto。Title、Body、Caption、各_reblogs内のBodyは既存テンプレートへ渡す文字列で、HTMLを含むフィールドは再度エスケープしないでください。
_reblogsの各要素はUsername、Permalink、Body、_blocksを持ちます。_blocksのisactive/isdeactivated/haspermalink/isoriginalentryと、最上位のnotreblog=false/rebloggedfrom=trueを保持しています。isoriginalentryは履歴上の位置を表す試験用フラグで、引用作品の著作者を表すものではありません。
expectedは検査の意図です。既存15件の入力と期待項目を引き継ぎ、投稿者をまたぐフロー統合の期待だけをexpected.by_modeへ移しました。continuous.no_cross_author_flow_merge=falseは連続フローを許容する意味で、すべての内容を一つのフローに統合する指示ではありません。separate.no_cross_author_flow_merge=trueは、投稿者をまたいでフローを統合しない期待です。共通項目のpreserve_author_name_and_link_orderで、両モードとも名前とリンクの順序を確認します。
photoケースは既存preview.fixtures()の写真用URL・寸法・ALT等と組み合わせてください。投稿者ごとの履歴が渡されない旧Captionケースでは_reblogsを空にし、Caption内の元ノードを使って表示します。既存のnative_entry_*などの期待項目は原本を引き継いでいるため、入力配列の件数とDOMでの検査対象を区別してください。

ケース一覧
index：標準の2人。Title欄の見出しと本文の区別。
flat-three：3人の履歴。本文・名前・リンクが順に一度ずつ現れること。
deactivated：退会済みの試験名と空Permalink。本文を残し、名前をリンクにしないこと。
short-commentary：短い本文を二つ続ける場合の行長と区切り。
no-permalink：元記事のリンクが渡されない場合の名前と本文。
long-username：ASCII試験名を反復した長名の折返しと本文幅。
added-gallery：追記内の縦長・横長NPF2枚行。画像・ALT・寸法・前後の本文順。
added-figure-caption：追記内の単独figureとfigcaption。説明付き図版の独立配置。
media-trail：Photo投稿の短い原文と長い追記。参考図版と既存の引用による再構成。
no-comment：元投稿1項目だけの履歴。架空の追記項目を生成しないこと。
legacy-caption-short：短い引用を含む旧Photo Caption連鎖。blockquoteを含む本文caption。
legacy-nested：旧tumblr_blogリンクと二重blockquoteを含む本文。元HTMLとリンク順。
nested-trail：Body内のreblog-trail/reblog-body。入れ子の本文を重複処理しないこと。
inert-embed：投稿者ごとの本文と旧Captionに同じ埋込みがある場合の二重動作防止。
fallback-embed：投稿者ごとの履歴がない場合に旧Caption内の埋込みを一度だけ表示すること。
long-original-short-commentary：既存の草枕抜粋・出典を4回再掲した原投稿と、既存の茶の本の短い追記。
long-media-caption：Photo投稿の両者の説明を長くした例。原投稿は草枕抜粋・出典を4回、追記は茶の本抜粋・出典を3回再掲。
media-first-text：既存のNPF2枚行を原投稿本文の先頭へ移したText投稿。同じ本文・図版クレジット・出典と短い追記を保持。

audio-with-title：原投稿のBody先頭に見出しと単独音声。元の見出し・audio/sourceを保持し、同名の曲名だけ非表示にする境界。
two-audio-authors：二人のBodyがそれぞれ見出しと単独音声で始まる例。各見出しが自分の音声へ付属すること。

media-first-hidden-boundaries：媒体先頭のText見本に先頭コメント・空pと空のnative履歴項目を追加した内部検査。internal=trueのため見本ナビには表示しません。

音声素材
追加の2例はtools/preview.pyのnpf-audio見本を再利用しています。音源は同ファイルが生成する四分の一秒の無音WAVで、録音作品・外部音源を使用しません。見出し「短い無音の試聴」と説明文も既存見本の文字列です。各投稿者の名前は、ほかのケースと同じ試験名です。

埋込みの検査
inert-embedとfallback-embedのsrcdocは、読込み時に親ページのdata-reblog-embed-loads（dataset.reblogEmbedLoads）の整数カウンターだけを増やします。通信・音声再生は行いません。各ページで実際に動くiframeは1つ、読込み後のカウンターは1を期待します。cases.jsonではactive_iframe_count=1とiframe_load_counter=1を明記しています。
投稿者ごとの本文がある場合は、同じ埋込みを含む旧Captionをtemplate.content内で不活性に保ちます。本文がない場合だけ旧Captionの元ノードを移します。切替時には、同じiframeを複製したり、同じsrcdocを再設定したりして再読込みを起こさないことも確認してください。

投稿者の試験名
source_test、reader_one_test等はすべて合成した投稿者表示名です。example.comのリンク先は試験用であり、実在の第三者や引用の著作者を指しません。各本文は文学作品の引用であり、これらの試験名の人が書いた発言や論評として扱わないでください。
long-usernameは表示上の境界検査のための反復名です。実際のTumblr名の長さ制限を再現するものではありません。
indexのTitleはローカル表示確認のために付けた見出しで、原著の題名・見出しではありません。


原文と再利用元
夏目漱石『草枕』第一章
作品カード：https://www.aozora.gr.jp/cards/000148/card776.html
本文：https://www.aozora.gr.jp/cards/000148/files/776_14941.html
底本：『夏目漱石全集3』ちくま文庫、筑摩書房（1987年）。入力：柴田卓治、校正：伊藤時也。ルビ省略。
既存tools/fixtures/npf-prose/cases.jsonのquotes、image-mixedを再利用しています。

岡倉覚三（岡倉天心）著・村岡博訳『茶の本』第四章「茶室」および章題
作品カード：https://www.aozora.gr.jp/cards/000238/card1276.html
本文：https://www.aozora.gr.jp/cards/000238/files/1276_31472.html
底本：岩波文庫、岩波書店。入力：kompass、校正：鈴木厚司。ルビ省略。
既存tools/fixtures/answer-ui/cases.jsonのindex、reblogged-answer、answer-with-npf-figureを再利用しています。旧Captionの短文2つも、この既存抜粋から取ったものです。旧Captionでは本文中の出典表記を短くしていますが、作品カードへのリンクを残し、完全な底本・入力者・校正者情報は本書に記載しています。
追記本文は同じ引用の再掲を含みます。新しい文学本文や架空の論評は作成していません。画像を含む組合せ、投稿者への割当、入れ子HTMLは検証用の再構成です。

画像と素材
assets/hiroshige-jp263.jpg：歌川広重《Hibiscus Mutabilis and Long-Tailed Bird》（1842年頃）。The Metropolitan Museum of Art、JP263、Purchase, Joseph Pulitzer Bequest, 1918。700×1932。
出典：https://commons.wikimedia.org/wiki/File:MET_DP121517.jpg
assets/hiroshige-jp1293.jpg：歌川広重《Hibiscus Mutabilis and Jay》（1840年頃）。The Metropolitan Museum of Art、JP1293、Rogers Fund, 1922。3325×2302。
出典：https://commons.wikimedia.org/wiki/File:Hibiscus_Mutabilis_and_Jay_-_MET_JP1293.jpg
利用条件：CC0 1.0。https://creativecommons.org/publicdomain/zero/1.0/
画像と図版クレジットは既存の見本を再利用しています。これらは独立した参考図版であり、『草枕』『茶の本』の挿絵として扱いません。
生成器は、既存tools/fixtures/figure-flow/assetsを生成HTMLの隣のassetsへコピーします。画像を新たにダウンロードせず、フォント・アバターの既存ライセンス・出典ファイルも引き継ぎます。


検査の目安
両モードで、元ノードの同一性、本文文字列、名前・画像・リンクの順序と個数、TitleとBody見出しの区別を確認します。旧引用HTMLと入れ子履歴の構造を残し、空flow、入れ子typeset、名前の横溢れ、本文や媒体の切れ、リサイズ後の順序変化を調べます。
画像の行取りは、段高に収めた通常表示サイズからの追加縮小20%未満という採用済み条件を維持します。padding・画像間gap・本文との間隔は試作の既定値を保ち、figcaptionは独立配置のまま扱います。投稿者の境界を越えた画像の行取りは、本文を連続表示する指定から自動的に許可されるものではありません。
投稿者間の余白は、親子のmargin相殺も含めて実測してください。21件の合成入力での通過は、公開環境やすべてのリブログ形式を確認したことにはなりません。原本READMEに記録された過去のCustomizer・実投稿の確認は、この試作を確認した結果として転記していません。

入れ子の連続表示（2026年12月6日）
本文だけの入れ子履歴は元のwrapperを共通の縦組み段へ入れ、字下げと細い罫で階層を示します。媒体・未処理の履歴・既存組版領域を含む場合は、この本文内処理の対象にしません。旧blockquoteのHTMLと引用階層は保持します。
nested-long / nested-deep / nested-media は内部検査です。既存の引用・出典・検査用埋込みを再利用し、複段と複数階層、媒体による区切りを確認します。見本ナビには表示しません。
