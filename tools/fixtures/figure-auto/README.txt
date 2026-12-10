長雨：縮小率で図版配置を選ぶHTML試作

index.htmlをブラウザーで開いてください。書体・画像はassetsに同梱しています。
「配置」で自動判定／常に独立を比較し、「独立配置に切り替える縮小率」で境界を変えられます。
2枚組は公開デモの元の配列です。縦長1枚・横長1枚も比較できます。

・本文を実際に縦組みし、図の手前に残った段の左余白を測ります。
・基準は、段の高さと投稿幅に収まる通常の表示サイズです。画像列の最大幅は500px。
・枠の余白24px、罫線1px、画像間隔8px、本文との間隔24pxは縮めません。
・画像が設定値以上の縮小を必要とする場合、次の段へ独立配置します。
・独立時の40pxの前後余白と段の高さは、現行テーマの指定をそのまま使います。
・本文内配置は行取りのみです。図版の下へ本文を回り込ませません。
・公開テーマ、投稿、設定は変更していません。ライク／リブログは操作見本です。

題材・書体と権利
・夏目漱石『草枕』第一章（ルビ省略）：青空文庫。
  https://www.aozora.gr.jp/cards/000148/files/776_14941.html
  底本『夏目漱石全集3』ちくま文庫、筑摩書房、1987年。入力：柴田卓治、校正：伊藤時也。
・歌川広重の花鳥画2点：The Metropolitan Museum of Art / Wikimedia Commons、CC0 1.0。
  https://commons.wikimedia.org/wiki/File:MET_DP121517.jpg
  https://commons.wikimedia.org/wiki/File:Hibiscus_Mutabilis_and_Jay_-_MET_JP1293.jpg
  https://creativecommons.org/publicdomain/zero/1.0/
  詳細な来歴は本文に記載。『草枕』の挿絵ではなく参考図版です。
・アイコン：見本用に作成した雨粒のSVG（assets/avatar.svg）。MIT License。
・馬酔木明朝2 Version 2.003：作者のWOFF2を無改変で同梱。IPAフォントライセンスv1.0。
  ライセンス原文、素材著作権、原版復元手順はassets内に収録。
  https://metasta.github.io/back-in-type-continued/assets/fonts/AsebiMincho2-Light.woff2
  再加工資料：https://github.com/metasta/asebi-mincho/releases/tag/v2.003
・長雨：Copyright 2014, 2016 Yoichiro MATSUMOTO / MIT License。LICENSE.txt参照。

再生成（nagameリポジトリ内）
python3 tools/figure_auto_preview.py --output-dir preview/figure-auto
