NPF複合投稿のローカル表示見本

cases.jsonは表示比較用のJSON配列です。各要素のidをページ名に、Bodyを本文HTMLに使用します。
labelとdescriptionは比較画面の説明用です。is_indexを省略した例はfalseとして扱います。
more_hrefを持つ一覧では、既存のa.read_moreを保持し、リンクを追加しないでください。
10例：index / headings / quotes / chat / lists / image-mixed / more-index / more-full / more-image-index / more-only-index。
投稿の作成・変更、公開ブログの検証結果を表すデータではありません。

原文と出典

夏目漱石『草枕』第一章・第十一章
作品カード：https://www.aozora.gr.jp/cards/000148/card776.html
本文：https://www.aozora.gr.jp/cards/000148/files/776_14941.html
底本：『夏目漱石全集3』ちくま文庫、筑摩書房（1987年）。入力：柴田卓治、校正：伊藤時也。
第一章は既存demo-draft-payloads.htmlの二段落を再利用。第二段落は「歌も湧く。」までの抜粋です。
会話は第十一章の連続する六発話。話者名・コロンを補わず、原文の「」を保持しています。

岡倉覚三（岡倉天心）著・村岡博訳『茶の本』第四章「茶室」と章題
作品カード：https://www.aozora.gr.jp/cards/000238/card1276.html
本文：https://www.aozora.gr.jp/cards/000238/files/1276_31472.html
底本：岩波文庫、岩波書店。入力：kompass、校正：鈴木厚司。
既存demo-draft-payloads.htmlの363字の段落と「茶の諸流」「茶室」「芸術鑑賞」「花」を再利用しています。
表示用本文は親文字を保持してルビを省き、本文中のクレジットでも明示しています。

再構成の範囲

headingsは原文の文をh1/h2へ割り当てた見本で、原著の見出しではありません。
quotesとchatは原文の表示形式をNPFのHTMLに合わせた見本です。
listsの階層・項目への分割と結合・start=9以降の番号は検証用です。原著にあるリストや章番号として解釈しないでください。
indexとimage-mixedは複数資料を組み合わせています。参考図版を『草枕』の挿絵として扱いません。
more-full.htmlはこの表示見本の全文です。書籍全体の全文ではありません。
三つのmore一覧は共通の全文例を異なる位置で切断したものです。more-image-indexとmore-only-indexでは、出典も続きを読むの後へ置いています。

画像

npf_rowは tools/fixtures/figure-flow/post.html のものをそのまま再利用しています。
assets/hiroshige-jp263.jpg（縦長）とassets/hiroshige-jp1293.jpg（横長）を、生成HTMLから同じ相対位置で解決できるようにしてください。
元の画像ファイル： tools/fixtures/figure-flow/assets/
歌川広重、The Metropolitan Museum of Art、JP263／JP1293。Commons各ファイルはCC0 1.0です。
JP263：https://commons.wikimedia.org/wiki/File:MET_DP121517.jpg
JP1293：https://commons.wikimedia.org/wiki/File:Hibiscus_Mutabilis_and_Jay_-_MET_JP1293.jpg
利用条件：https://creativecommons.org/publicdomain/zero/1.0/
画像クレジットを各見本またはリンク先の全文例に保持しています。

比較上の注意

比較用の標準文字CSSはtools/preview.pyのNPF_DEFAULT_CSSに収録しています。quote/chat/quirkyの3ルールは公式CSSからの抜粋です。フォント定義を含む完全な標準CSSではありません。
公式CSS：https://assets.tumblr.com/client/prod/standalone/blog-network-npf/index.build.css?_v=95f5092e0d649ce1fa2920ae25a6c556
TumblrのHTML変換と全subtypeの対応が固定契約であるとは扱わず、今回作成したローカルHTMLと区別してください。
引用・会話の専用フォント、h1/h2の長い見出し、入れ子と長いli、9から12の番号、画像を挟む読順、続きを読むリンクだけの本文を比較します。
Tumblr公式NPF仕様：https://github.com/tumblr/docs/blob/master/npf-spec.md


2026-12-05 見本の再調整
見出し前1.9rem・後0.75rem。直後の引用やリスト自身の前余白を重ねず、見出しを後続本文に近づけます。リスト項目間の追加余白を0にし、番号なしは各項同じ「一、」の一つ書き、番号付きは元の連番を保ちます。
一般のpとして保存された参考文献や図版クレジットは、語句やリンク先から注記と推測しません。別欄Captionの長文だけ14pxへ小さくする例を追加しています。この11番目は旧PhotoのCaption経路の確認であり、NPFに別のCaption欄があると示すものではありません。図は歌川広重《Hibiscus Mutabilis and Jay》、本文は既存の引用と出典です。
表示リンクは提案側のみ「さらに表示」へ変え、リンクノードとhrefは保持します。比較用の変更前はサーバー由来の表記「さらに読む」を残します。
一つ書き： https://kotobank.jp/word/一書-434220

2026-12-05 採用
調整した表示をテーマ本体と公開デモへ反映しました。比較ツールでは採用版の本体を使用し、採用前はtools/fixtures/adopted-baseline.htmlから生成します。このケース集から公開投稿は作成していません。
