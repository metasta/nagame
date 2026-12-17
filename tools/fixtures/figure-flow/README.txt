長雨：NPF図版配置のHTML試作

index.htmlをブラウザーで開くと、上部のリンクで4案を比較できます。
現行／独立・余白を縮める／本文内・行取り／本文内・回り込み
画像と書体はassetsに同梱しています。フォルダー全体を一緒に保管してください。

投稿者の指定方法（提案）
・指定なし：画像は独立配置。
・投稿タグに「本文内図版」を追加：その投稿の画像群は本文内配置を優先。
・本文内図版の行取り／回り込みは、ブログ全体のテーマ設定で選ぶ想定。
・狭い画面、または回り込みの下に十分な本文の行長を確保できない場合は独立配置。
・タグは投稿全体への指定です。一枚ごとの役割を選び分ける機能ではありません。

このHTMLは公開デモの個別投稿をもとにした試作です。
公開テーマ、投稿、ブログ設定は変更していません。
ライク／リブログは操作見本です。本文・出典・画像順序は各案で共通です。
テーマ本体への導入にあたっては、複数画像群やリブログ元への適用範囲、
Safari等の実機表示を別途確認します。画面サイズの変更時は再読込します。

題材と権利
・夏目漱石『草枕』第一章：青空文庫（ルビ省略）
  https://www.aozora.gr.jp/cards/000148/files/776_14941.html
  底本『夏目漱石全集3』ちくま文庫、筑摩書房、1987年。
  入力：柴田卓治、校正：伊藤時也。
・歌川広重の花鳥画2点：The Metropolitan Museum of Art / Wikimedia Commons、CC0 1.0。
  https://commons.wikimedia.org/wiki/File:MET_DP121517.jpg
  https://commons.wikimedia.org/wiki/File:Hibiscus_Mutabilis_and_Jay_-_MET_JP1293.jpg
  https://creativecommons.org/publicdomain/zero/1.0/
  『草枕』の挿絵ではなく参考図版です。詳細な来歴は投稿本文に記載。
・アイコン：見本用に作成した雨粒のSVG（assets/avatar.svg）。MIT License。
・馬酔木明朝2 Version 2.003：作者公開のWOFF2を無改変で同梱。
  IPAフォントライセンスv1.0。原文、素材の著作権表示、復元手順をassetsに収録。
  https://metasta.github.io/back-in-type-continued/assets/fonts/AsebiMincho2-Light.woff2
  再加工用TTX等の提供先：https://github.com/metasta/asebi-mincho/releases/tag/v2.003
・長雨テーマ：Copyright 2014, 2016 Yoichiro MATSUMOTO / MIT License。
  https://github.com/metasta/nagame/blob/master/LICENSE.txt

再生成（nagameリポジトリ内）
python3 tools/figure_flow_preview.py --output-dir preview/figure-flow
