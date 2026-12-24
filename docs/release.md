# 長雨の更新と公開

**テーマだけの更新なら、紹介ページの編集は不要です。** 紹介文や手引きだけを直す場合も、テーマのリリースを省略できます。

| 変更する内容 | GitHub Desktop で開く場所 | 作業 |
| --- | --- | --- |
| 組版・配色・操作・設定項目 | `nagame` | [テーマの新版を公開する](#テーマの新版を公開する) |
| 紹介文・画像・手引き | `metasta.github.io` | [紹介ページや手引きを直す](#紹介ページや手引きを直す) |
| 扉の「和紙の美」など、見本の本文・ルビ・太字 | `metasta.github.io` | [見本用フォントも更新する](#見本用フォントも更新する) |
| デモの投稿・実演 | Tumblr | 投稿を編集。固定リンクの変更時は手引きのリンクを確認 |

設定や記法を新設した場合は、テーマと説明の両方が対象です。手元で両方を準備し、新版の配信を確認した後に紹介ページと手引きを公開します。

## テーマの新版を公開する

**変更点を記入 → `./nagame prepare` → プッシュ → 下書きを確認して公開** の順です。ZIPの作成、リリースへの添付、導入欄への配信は GitHub Actions で自動化しました。手元での GitHub CLI の設定は不要です。

### 1　変更点と表示を確認する

GitHub Desktop で `nagame` の `master` を開きます。コマンドは **Repository → Open in Terminal** から実行します。手元の検査には Python 3.10 以降と Node.js が必要です。

[編集用のソース](../src/)を直し、次のコマンドでHTMLと見本を生成します。Safari で `preview/theme/index.html` を開き、広い画面と狭い画面で表示を確認します。Tumblr 特有の処理は、デモブログのテーマ編集画面に `nagame-theme.html` の内容を貼り付け、保存前のプレビューで確認します。

```sh
./nagame preview
```

### 2　更新履歴を記入し、版番号を付ける

[CHANGELOG.md](../CHANGELOG.md) の「# 更新履歴」の直下に、次の形式で変更点を記します。この節の本文がリリースの説明になります。利用者に必要な操作があれば、ここに記します。

```markdown
## 次の版

- 画像の説明が二行以上の場合に、行頭の位置を調整しました。
```

次のコマンドを一度実行します。

```sh
./nagame prepare
```

Mac の日付で「次の版」を版番号に変更し、`src/theme.html` と配布用HTMLの番号も更新して検査します。同日の2回目は末尾に `.1`、3回目は `.2` が付きます。日付を指定する場合は `./nagame prepare --date 2027-01-15` の形式です。

### 3　GitHub Desktop からプッシュする

**Changes** で、編集したソース、`src/theme.html`、`nagame-theme.html`、`CHANGELOG.md` を確認し、まとめて **Commit to master → Push origin** を実行します。

[Check Nagame](https://github.com/metasta/nagame/actions/workflows/check.yml) の検査に合格し、プッシュの前後で版番号が進んだ場合に、ZIP付きの下書きができます。版番号が同じ場合は検査だけです。

### 4　Safari で公開する

[Releases](https://github.com/metasta/nagame/releases) の下書きを開き、版番号、変更点、添付の `nagame-版番号.zip` を確認します。**Set as the latest release** を選び、先行版の指定を外して **Publish release** を選びます。

[Publish Nagame for installation](https://github.com/metasta/nagame/actions/workflows/publish-theme.yml) の `verify` が成功すると、配布ZIPとタグのHTML、公開先のコードの一致を確認できます。[導入欄](https://metasta.github.io/back-in-type-continued/nagame/#install)の「ボタンでコピーするコードを表示」で版番号も確認します。「最新版を取得できませんでした」と出た場合は、[配信内容を確認](#導入欄の予備コード)します。

**Tumblr の各ブログは個別に更新します。** [デモブログ](https://nagame-theme.tumblr.com/)には導入欄のコードを貼り付け、プレビュー後に保存します。既存の設定、投稿一覧、固定リンク、スマートフォンでの表示を確認します。

## 紹介ページや手引きを直す

GitHub Desktop で [metasta.github.io](https://github.com/metasta/metasta.github.io) の `master` を開きます。編集対象は `back-in-type-continued/nagame/` の中です。

| ページ | 編集するファイル | 手元の表示 |
| --- | --- | --- |
| 紹介ページ | `index.html` | [紹介と導入](http://127.0.0.1:8080/back-in-type-continued/nagame/) |
| 手引き | `guide/index.html` | [手引き](http://127.0.0.1:8080/back-in-type-continued/nagame/guide/) |

保存後に **Repository → Open in Terminal** から次の2行を実行します。

```sh
./site check
./site preview
```

上表のリンクを Safari で開き、パソコンとスマートフォンの幅で、改行・リンク・見本を確認します。確認後は Control＋C で終了し、GitHub Desktop で差分を確認してコミット、プッシュします。[公開ページ](https://metasta.github.io/back-in-type-continued/nagame/)で変更箇所を再確認します。

### 見本用フォントも更新する

引用文やルビを直した場合は、見本の文字を収録したフォントの再生成が必要です。`./site check` の前に `./site update seiji` を実行し、生成したファイルもコミットします。青磁の最新版を取得するため、先に[青磁の公開状況](https://github.com/metasta/seiji-fonts/releases/latest)を確認します。詳細は[「文字のつづき」の更新手順](https://github.com/metasta/metasta.github.io/blob/master/tools/README.md)にあります。

### 導入欄の予備コード

通常は長雨の [Pages](https://metasta.github.io/nagame/nagame-theme.txt) からコードを取得します。通信障害の際には紹介ページに収録した版を、版番号と注意書き付きで表示します。手元のプレビューでは長雨の Pages に接続しないため、この注意が出ます。

- `./site verify nagame` で最新の配布ZIPと配信内容を照合し、予備コードの版を確認できます。
- 予備コードを更新する場合は、`./site update nagame` を実行します。`index.html` の埋め込み部分と `nagame-theme.txt` が更新対象です。両方をコミットしてプッシュします。

## 作業が止まった場合

| 状況 | 対処 |
| --- | --- |
| `prepare` の検査でエラー | 原因を修正し、「次の版」が残った状態で再実行します。準備完了後に再検査だけをする場合は `./nagame check` です。 |
| 下書きがない | Check Nagame の実行結果を確認します。検査に合格した版で、同じタグ・リリース・下書きがない場合は、Run workflow で `master` と下書き作成の項目を選びます。 |
| 下書きの作成後に原稿を修正した | 下書きは自動で上書きされません。ZIPと本文の両方を確認します。未公開でタグがない場合は、不要な下書きだけを削除し、修正をプッシュした後に上の手順で再作成できます。 |
| 配信に失敗した、または前の版に戻したい | Releases の Latest と対象のZIPを確認します。前の版に戻す場合は、その版を Latest に指定します。Publish Nagame for installation の Run workflow で `master` を選び、再配信します。Tumblr に保存済みのテーマは別に更新します。 |

手動でのZIP作成、配信の初期設定、個別検査は[開発手順](development.md)にあります。
