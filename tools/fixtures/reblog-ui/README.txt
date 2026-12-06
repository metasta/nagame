リブログ表示のローカル比較用ケース

目的
縦組みの本文、投稿者ごとの区切り、追記中の画像、旧形式の引用HTMLを確認する15件の合成入力です。この準備では投稿や公開テーマを変更しません。Tumblrの変換結果を取得したデータではなく、現行テンプレートと境界条件を比較するためのローカルHTMLです。

データ形式
cases.jsonはJSON配列です。idはページ名、labelとdescriptionは比較画面の説明用です。
post_typeはtextまたはphoto。Title、Body、Caption、各_reblogs内のBodyは既存テンプレートへ渡す文字列で、HTMLを含むフィールドは再度エスケープしないでください。
_reblogsの各要素はUsername、Permalink、Body、_blocksを持ちます。_blocksはisactive/isdeactivated/haspermalink/isoriginalentryです。最上位のnotreblog=false/rebloggedfrom=trueも保持してください。
expectedは検査の意図です。現在のテーマがすでにすべて満たすとの宣言ではありません。native_entry_countとnative_entry_usernamesは最上位の_reblogsだけを数え、手書きの入れ子trailや旧引用内の投稿者を含みません。
photoケースは既存preview.fixtures()の写真用URL・寸法・ALT等と組み合わせてください。native reblogを使わない旧Captionケースでは_reblogsを空にし、Captionをそのまま表示します。

ケース一覧
index：2人のflat trail。Title欄の見出しも持ち、post-titleの区別を確認します。
flat-three：3人のflat trail。各人の本文が順に一度ずつ表示されることを確認します。
deactivated：退会済みの試験名と空Permalink。存在しないリンクを作らず、本文を残します。
long-username：ASCII試験名を反復した長名。横溢れや本文幅の変化を確認します。
added-gallery：追記内に縦長・横長のNPF2枚行。ALT、寸法情報、画像順、前後の本文を保持します。
added-figure-caption：追記内の単独figureとfigcaption。図の大きさと独立した説明を確認します。試作では既存の画像枠への正規化をリブログ本文にも適用し、説明付き図版の独立配置を維持します。
no-comment：元投稿1区画だけの無言リブログ。架空の追記区画を生成しない確認です。
legacy-caption-short：短い引用を含む旧Photo Caption連鎖。blockquoteがあるため、短い文字列でも縦組み本文captionになることを確認します。
legacy-nested：既存のflat Bodyに旧tumblr_blogリンクと二重blockquoteを含めた境界例。元のHTMLを無断で平坦化しません。
nested-trail：Body内のreblog-trail/reblog-bodyを二重prepareしない確認。標準的なTumblr出力の再現とは扱いません。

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
生成HTMLの隣のassetsへ、既存tools/fixtures/figure-flow/assets内の同名画像をコピーまたは参照してください。この準備では画像を複製していません。フォント・アバターを同梱する場合は、既存assetsのライセンス・出典ファイルも引き継いでください。

検査の目安
本文・投稿者・画像・リンクの順序と個数、元ノードの保持、タイトルとBody見出しの区別を確認します。
画像の行取りは採用済みの追加縮小20%未満の条件を維持し、著者の境界をまたいで本文や画像を連結しません。figcaptionは独立のまま保持します。
長い名前の折返し、退会済み名のリンクなし表示、空flow、入れ子typeset、横溢れ、図版・プレーヤーの切れ、リサイズ後の本文順を確認します。
投稿者間の余白はCSSの親子margin相殺もあるため、宣言値を単純に足して判断せず実測してください。
公開Photo Captionの実例はこのケース集には含めず、rootが別途取り込みます。ローカル合成ケースの通過を、公開環境やすべてのリブログ形式の検証完了とは扱いません。

追加の確認例：画像投稿のnative履歴相当、短い追記、元投稿リンクが欠けた場合の3例を追加し、合計13例。media-trailは公開PhotosetのReblogs出力（原投稿/追記の2項目）に構造を合わせた再構成で、実投稿そのもののHTMLダンプではありません。参考図版は既存の歌川広重、本文は既存青空文庫抜粋です。
2026-12-05 実データ確認：公開PhotosetリブログをCustomizerで保存せずに試作へ切り替え、原投稿の短文と追記本文・著者リンク・3枚の画像が重複なく保持されることを確認。追記なしNPFリブログはデモブログの下書きに保存して確認（未公開）。退会済みと複数人・長名などは依然として合成データです。
Customizerで続けて複数回プレビューを更新するとReblogsの各フィールドが空になる挙動を観測しました。同じ試作を新しいCustomizer画面で1回適用すると正しく出力されます。テーマ自体の表示と区別し、元Caption/Descriptionをfallbackとして保持します。

埋込み重複の境界2例を追加し、合計15例。srcdocの小さな確認枠は読込み時に親ページの整数カウンターだけを増やし、通信・音声再生は行いません。native本文があるとき旧Captionはtemplate.content内に不活性保存し、native本文がない場合だけ元ノードを移して表示します。どちらも実際に動くiframeは1つ、確認カウンターは1を期待します。
