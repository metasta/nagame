# 馬酔木明朝

配布版 Version 2.003

日本語の文章を正字で組むための明朝体です。漢字の字形は、一点明朝正字の基準に沿って選定しました。かな・約物の主な素材は錦明朝です。

## 利用方法

`AsebiMincho2-Light.otf` をインストールします。アプリのフォントメニューに表示される「馬酔木明朝 2」または「Asebi Mincho 2」を選びます。旧版と併用できます。

## 収録漢字と技術資料

漢字12,101字を収録します。収録目標の範囲をすべて含みます。 収録漢字の一覧は同梱の `収録漢字.txt` で確認できます。収録範囲の詳細、字形を選んだ根拠、文脈や異体字シーケンスによる字形指定、既知の不具合は技術資料を参照してください。 [技術資料](https://github.com/metasta/asebi-mincho#技術資料)

元号の合字や囲み文字など、漢字を含む記号93字には一点明朝正字の字形を採用しました。符号位置と素材は `編集資料/非漢字記号の割り当て.json` を参照してください。

## 使用許諾と素材

馬酔木明朝には、同梱の `IPA_Font_License_Agreement_v1.0.txt` が適用されます。利用・改変・再配布の条件は、ライセンス本文を参照してください。 [IPAフォントライセンスv1.0](https://moji.or.jp/ipafont/license/)

| 素材 | この書体での役割 |
| --- | --- |
| 錦明朝 1.111（Akenotsuki、旧名は愛宕明朝） | かな、約物、欧文と組版に関する設定 |
| [三番明朝 1.001](https://www.akenotsuki.com/eyeben/fonts/sammin.html) | 錦明朝にない非漢字の補完 |
| [一点明朝正字 v1.1](https://github.com/epistularum/kanji-restoration/releases/tag/v1.1)（epistularum、[I.Font ProjectのI.Ming](https://github.com/ichitenfont/I.Ming)に基づく） | 漢字の字形とその選定基準、漢字を含む記号の一部 |
| [IPAmj明朝 006.01](https://moji.or.jp/mojikiban/font/) | 文脈や異体字シーケンスで指定する字形の一部 |

錦明朝 1.111には独自のライセンスが適用されます。最終版の錦明朝 3.000はSIL Open Font License 1.1で配布されました。 [錦明朝 3.000の配布条件](https://www.akenotsuki.com/eyeben/fonts/nishiki.html)

改変版は別名で配布します。派生版に関する質問は、馬酔木明朝の配布元で受け付けます。素材ごとの著作権表示とSHA-256は `編集資料/素材の著作権とSHA256.json` で確認できます。

## 原版の書体へ戻す

1. 漢字をIPAmj明朝の字形で表示するには、公式配布ページからフォントを取得してインストールします。 [IPAmj明朝の公式配布ページ](https://moji.or.jp/mojikiban/font/)
2. 三番明朝の元であるIPAex明朝に戻す場合は、公式配布ページからIPAex明朝を取得してインストールします。三番明朝と一点明朝正字の配布先は上表で確認できます。 [IPAex明朝の公式配布ページ](https://moji.or.jp/ipafont/ipafontdownload/)
3. 文書のフォント設定で元の書体を指定します。必要なら、OSのフォント管理画面で、インストール時と同じ登録名を選び、馬酔木明朝を削除します。

## フォントを再加工する

配布用OTFのOpenTypeテーブルをXML形式で収録します。再加工するには、`編集資料/AsebiMincho2-Light.ttx` を編集し、次のコマンドでOTFに変換します。以下はFontTools 4.64.0での実行例です。 [FontTools](https://fonttools.readthedocs.io/)

```sh
ttx -b --no-recalc-timestamp -o edited.otf "編集資料/AsebiMincho2-Light.ttx"
```

編集資料には、文字と字形の対応、新たに作成した字形、文脈による字形選択の規則も含まれます。使用した素材は、配布元とSHA-256で特定できます。編集したOTFを再配布するときは、IPAフォントライセンスの派生プログラムの条件を守り、異なるフォント名とファイル名で配布してください。
