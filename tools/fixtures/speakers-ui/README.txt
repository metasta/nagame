質問・回答とリブログの話者表示

speaker_preview.pyは、採用した話者表示と採用前のテーマを比較するローカル見本を生成します。入力は17例で、通常回答、匿名と長い質問、長い名前、回答への複数の追記、退会済み、画像の有無と短文・長文キャプションを含みます。ケースには内部検査を含み、全例を実際のTumblr出力として扱うものではありません。

通常の質問と回答は、24pxの丸い画像、名前、「からの質問」または「の回答」を添えます。原投稿は画像と名前、追記は画像・リブログ記号・名前で示します。原投稿／追記の役割は読み上げ用の文字として保持し、画面には重ねて表示しません。匿名・退会済み・リンクのない名前では、元の名前とリンク状態を保ちます。

AnswererとAnswerは元の回答として一度だけ表示します。回答リブログのReblogsは後続の追記として扱い、各著者の名前・画像・本文を表示します。全native本文が空の場合だけ、template内の元Repliesノードを一度有効化します。JavaScriptが無効な場合はnative追記を隠し、元のRepliesだけを表示します。作者を特定できない旧Repliesへブログ所有者名を補いません。この分岐は公式テーマ文書のAnswer例に基づくローカル入力です。実際のAnswerer/Answer/Reblogsの分担と、Customizerの連続プレビュー更新は実環境でも確認してください。

原投稿に属する画像は本文と同じ段へ置きます。短い説明は画像の下で横組み、長い説明はその左へ縦組みで続けます。元画像、リンク、ALT、配列と埋込み要素の元ノードを移動して使い、複製しません。

template.pyとmedia.pyは採用時の変換です。識別コメントがあるテーマへの再適用では変更しません。採用前テーマは隣のspeakers-baseline.htmlに固定しています。proposedは現在のテーマ、currentは固定した採用前テーマを使用します。

生成例（リポジトリのルートから）
python3 tools/speaker_preview.py --output-dir preview/speakers

別のソース配置を使う場合
python3 tools/speaker_preview.py --source-root /absolute/path/to/nagame --output-dir /absolute/path/to/output

素材は既存のanswer-ui/reblog-continuous見本から再利用しています。青空文庫の引用・作品カード・底本・入力者・校正者と、広重の図版・CC0表示は各本文とfigure-flow/assetsの出典ファイルに保持しています。試験名とexample.comのリンクは合成入力です。assets内のreader/anonymousのSVGは話者を区別するための単純な図形です。metastaのプロフィール画像は本人のTumblr配信URLを参照し、画像を新たに取得・同梱しません。

この生成器はローカルHTMLだけを作成し、公開テーマ・投稿を変更しません。保存・公開済みの既存投稿に基づく例も、ここでの比較自体はローカル検証です。今回の本番反映・実ブラウザ確認は別途記録します。
