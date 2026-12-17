# 開発用見本の素材

## テーマ本体と見本の区別

テーマ本体と自作のコード・SVGには、ルートの[MITライセンス](../LICENSE.txt)を適用します。本文の引用、図版、フォント、外部プレーヤーには、それぞれの出典と利用条件があります。`nagame-theme.html`はフォントや見本画像を含みません。配布ZIPにも開発用の見本は入りません。

## 図版・本文・フォント

| 素材 | 開発用ファイルと出典 |
| --- | --- |
| 歌川広重の花鳥画2点 | `tools/fixtures/figure-flow/assets/hiroshige-jp263.jpg`・`hiroshige-jp1293.jpg`。The Metropolitan Museum of Art／Wikimedia Commons、CC0 1.0。来歴は[figure-flowの資料](../tools/fixtures/figure-flow/README.txt)。 |
| 青空文庫の本文 | 『草枕』『茶の本』『天地有情』等の抜粋。作品・底本・入力者・校正者とリンクを各本文と[回答](../tools/fixtures/answer-ui/README.txt)・[NPF](../tools/fixtures/npf-prose/README.txt)・[リブログ](../tools/fixtures/reblog-continuous/README.txt)の資料に記録。『天地有情』の音声見本は[音声見本の生成スクリプト](../tools/audio_preview.py)に記録。 |
| 青磁のWebフォント | 現行テーマは[配信用CSS](https://metasta.github.io/seiji-fonts/web/latest.css)を参照し、必要な明朝・ゴシックのRegular／BoldをWOFF2で読み込む。リリースに連動して更新されるため、版と使用条件は[配信ページ](https://metasta.github.io/seiji-fonts/web/)と[SIL Open Font License 1.1](https://github.com/metasta/seiji-fonts/blob/main/OFL.txt)で確認する。 |
| 過去の比較用の馬酔木明朝2 WOFF2 | 過去の比較資料の `assets/`に無改変で同梱。現行テーマの選択肢と配信参照には含めない。IPAフォントライセンスv1.0の[原文](../tools/fixtures/figure-flow/assets/IPA_Font_License_Agreement_v1.0.txt)、[配布元の説明](../tools/fixtures/figure-flow/assets/AsebiMincho2-README.md)、[Web版と原版復元の案内](../tools/fixtures/figure-flow/assets/asebi-webfonts.txt)を同梱。 |
| 見本のアイコン | `avatar.svg`と話者のSVGは見本用に作成した図形。MITライセンス。公開ブログのプロフィール画像は本人の配信URLを参照。 |
| TumblrのNPF用CSS | `tools/preview.py`の`NPF_DEFAULT_CSS`は標準の表示条件を再現するための抜粋。コード内に配信元を記録。テーマ独自のスタイルと区別して保持。 |

## 音声

音声の固定見本にはContributorQの[Wikimedia Commons「Kojonotsuki.ogg」](https://commons.wikimedia.org/wiki/File:Kojonotsuki.ogg)のMP3形式変換版を使用し、[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)を明記します。音声自体はリポジトリに同梱しません。1997年9月13日はCommonsに記載された日付として表示します。

音声見本の生成時に照合するMP3ファイルのSHA-256は次の通りです。元のOGGファイルや、別の条件で変換したMP3ファイルには、この値は適用できません。

```text
3cf6574c12c6eaae308ddd6e004ae5d33a0304231e565d79872a89a2770307ba
```

SoundCloudの「花緑青に足拍子」は外部プレーヤーを埋め込み、音声・ジャケットを同梱しません。演奏者・配信元の情報は[音声見本の生成スクリプト](../tools/audio_preview.py)に記載しました。
