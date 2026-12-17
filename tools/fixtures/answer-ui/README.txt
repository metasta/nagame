回答投稿・境界表示の監査用ケース

目的
既存の『茶の本』の質問・引用と参考図版で、Answerテンプレートの境界を確認するためのローカル入力です。公開投稿、受信質問、ブログ設定は変更していません。

データ形式
cases.jsonは8件のJSON配列です。各要素はid、label、description、Asker、Question、Repliesを持ち、回答リブログの2件だけAnswererとAnswerを追加しています。Asker、Question、Answerer、Answer、RepliesはHTML文字列です。通常の回答はRepliesに本文を入れ、Answerer/Answerを省略しています。root側の実テンプレートレンダラーでは、本文をHTMLとして渡してください。これらの文字列を再度HTMLエスケープするとタグが表示されます。

本文と質問の出典
・質問・回答と出典は同梱のcases.jsonに保存しています。
・画像と素材の出典は以下を参照してください。
・質問：「茶室の「数寄屋」には、どのような意味があるのでしょうか。」（既存デモ用の質問文。文学作品からの引用ではありません。）
・回答：岡倉覚三（岡倉天心）著、村岡博訳『茶の本』第四章「茶室」の既存363字抜粋。投稿用素材と同じくルビ省略。元の一段落を画像の前後に分ける場合も、本文は加筆していません。
・作品カード：https://www.aozora.gr.jp/cards/000238/card1276.html
・本文：https://www.aozora.gr.jp/cards/000238/files/1276_31472.html
・底本：岩波文庫、岩波書店。入力：kompass、校正：鈴木厚司。クレジットは各回答にも残しています。

反復・名前・追記の扱い
long-questionだけ、元の質問を12回反復します。Question本文にも反復であることを表示しています。
long-asker-nameは既存プレビューの名前テスト文字列「複数行のコメントを投稿した読者の長い表示名」を3回反復した合成名です。
「読者」「別の読者」「回答者」「匿名」は表示確認用です。https://example.com/以下のリンクはテスト用であり、実際の質問者・回答者を指しません。
reblogged-answerとmultiple-reblog-contributorsの追記本文は、同じ『茶の本』抜粋の部分再掲です。新しい文学作品や架空の論評は作成していません。Replies内のreblog-trail/reblog-entry/reblog-bodyはローカルの構造確認用HTMLであり、Tumblrが実際に返すすべての形式を再現したものではありません。

使用画像
1. NPF figureケース
ローカルファイル：tools/fixtures/figure-flow/assets/hiroshige-jp263.jpg
HTML内src：assets/hiroshige-jp263.jpg
寸法：700×1932。歌川広重《Hibiscus Mutabilis and Long-Tailed Bird》（1842年頃）。The Metropolitan Museum of Art、JP263、Purchase, Joseph Pulitzer Bequest, 1918。
出典：https://commons.wikimedia.org/wiki/File:MET_DP121517.jpg
Met：https://www.metmuseum.org/art/collection/search/36735

2. 従来のp内画像ケース
ローカルファイル：tools/fixtures/figure-flow/assets/hiroshige-jp1293.jpg
HTML内src：assets/hiroshige-jp1293.jpg
寸法：3325×2302。歌川広重《Hibiscus Mutabilis and Jay》（1840年頃）。The Metropolitan Museum of Art、JP1293、Rogers Fund, 1922。
出典：https://commons.wikimedia.org/wiki/File:Hibiscus_Mutabilis_and_Jay_-_MET_JP1293.jpg
Met：https://www.metmuseum.org/art/collection/search/55235

両図版の利用条件：CC0 1.0（既存素材カタログの表示を継承）。https://creativecommons.org/publicdomain/zero/1.0/
これらは本文と独立した参考図版で、『茶の本』の挿絵ではありません。画像・クレジットを既存素材から参照しており、新たな画像ファイルは作成していません。

レンダリング時の注意
画像srcはassets/以下の相対URLです。レンダラー側で生成HTMLの隣のassets/へ、上記既存ローカル画像をコピーまたは適切に参照してください。この準備では画像を複製していません。
NPFケースはfigure.tmblr-full > img、従来形式はp > imgです。画像には元のwidth/heightと出典を付けています。画像の前後の引用は、すべて元の文の順を維持します。
先頭ケースのidはindexです。Askerのリンクには公開投稿と同じaskerクラス、引用には公開Repliesと同じnpf_indentedクラスを付けています（元payloadにはないクラスの補足です）。表示名とリンク先はテストデータのままであり、公開投稿の質問者metastaを複製したものではありません。通常記名と匿名ではAsker以外の質問・回答を同一にしています。匿名はリンクなしです。長い質問と長い名前は通常ケースから一つの条件だけを変えています。
検査対象はAsker/Question、Answerer/Answer、Repliesの順序、長文での段組、画像前後の文字列と出典の保持、追記の著者と本文の対応です。実際のTumblr投稿形式の網羅や公開環境での表示を、このケースだけで確認済みとは扱わないでください。


配布用見本の補足
生成先では画像をassets内へ同梱し、相対URLを変更しています。先頭は公開投稿と同じmetastaの質問として表示し、匿名は公式変数のAnonymousを想定しています。追記のないリブログを追加し、合計11件を2案で比較します。元回答に画像があり追記が空の場合と、16pxの小さな本文画像も追加しています。採用した回答表示は2026年12月5日にテーマ本体と公開デモへ反映しました。このケース集から公開投稿は作成していません。書体・アイコンの権利表記はassets内、テーマはLICENSE.txtを参照してください。
