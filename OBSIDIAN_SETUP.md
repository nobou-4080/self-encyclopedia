# Obsidian との接続手順

このシステムが生成した記事を Obsidian で閲覧・編集するための手順です。

---

## Obsidian をまだ使っていない場合

### 1. Obsidian をインストールする

https://obsidian.md/ からダウンロードしてインストールしてください（無料）。

### 2. Vault（保管庫）を開く

1. Obsidian を起動する
2. 「フォルダを保管庫として開く」を選択
3. 以下のフォルダを指定する:
   ```
   C:\Users\PC_User\OneDrive\ドキュメント\用語集\MyReference
   ```
4. 「開く」をクリック

これで Self-Encyclopedia の全記事が Obsidian で表示されます。

---

## 既に Obsidian を使っていて、別の Vault を持っている場合

Self-Encyclopedia の記事は以下のフォルダに保存されています:

```
C:\Users\PC_User\OneDrive\ドキュメント\用語集\MyReference
```

このフォルダが既に Obsidian の Vault として開かれていれば、追加の設定は不要です。
記事が自動生成されると Obsidian にそのまま表示されます。

別の Vault を使いたい場合は、`config.json` のパスを変更してください（詳しくは `DEVELOPER.md` の「Vault のフォルダ構成を変えたい」を参照）。

---

## 接続後にやると便利な設定

### グラフビューを開く

左メニューの「グラフビュー」アイコンをクリック。
記事同士のリンク（`[[wikilink]]`）が視覚的なネットワーク図として表示されます。
記事が増えるほど、知識のつながりが見えて面白くなります。

### バックリンクを有効にする

設定 → コアプラグイン → 「バックリンク」をオンにする。

ある用語の記事を開くと、「この用語を参照しているケーススタディ」が一覧で表示されるようになります。
例: `pip.md` を開くと「pip-install-permission-error-windows」が参照元として表示される。

### テンプレートプラグイン（手動で記事を書きたい人向け）

AIに頼らず自分で記事を書きたいとき、Obsidian のテンプレート機能を使うと便利です。

設定 → コアプラグイン → 「テンプレート」をオンにして、テンプレートフォルダを指定:
```
C:\Projects\self-encyclopedia\scripts
```

これで新規ノート作成時に `template_case.md` や `template_glossary.md` の形式を選べるようになります。

---

## 正常に接続できたかの確認方法

Obsidian の左メニュー（ファイルエクスプローラー）に以下が見えていればOK:

```
📁 01_Cases
  └── 2026-04-10_pip-install-permission-error-windows.md
  └── 2026-04-10_wsl-ollama-port-conflict.md
  └── ...
📁 02_Glossary
  └── Docker.md
  └── Git.md
  └── pip.md
  └── ...
📄 Index.md
```

`Index.md` を開いて、紫色のリンクをクリックすると各記事にジャンプできます。
