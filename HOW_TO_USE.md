# Self-Encyclopedia — 使い方ガイド

## このシステムは何？

**「PCで困ったこと・学んだことを、AIが自動で整理して百科事典にしてくれる」** ツールです。

たとえば：
- エラーが出て1時間かけて解決した → その記録を自動で作ってくれる
- 「Docker って何？」と思った → わかりやすい解説記事を自動で作ってくれる
- 何をしたか覚えてない → AIが履歴を読んで「これ記録する？」と聞いてくれる

記録は全て Obsidian（ノートアプリ）で見られます。記事同士がリンクでつながるので、後から「あのときどうやって直したっけ？」と探すのが簡単です。

---

## 使い方は2つある

| 方法 | 向いている人 | 必要なもの |
|------|------------|-----------|
| **方法A: ローカルLLM** | インターネットなしで使いたい人 | Ollama（PC内で動くAI） |
| **方法B: Claude Code** | 日本語で話しかけるだけで使いたい人 | Claude Code（クラウドAI） |

どちらを使っても同じ場所（Vault）に記事が保存されます。両方使ってもOKです。

---

## 方法A: ローカルLLM で使う（PowerShell からコマンドを打つ）

### はじめに確認すること

使う前に、以下が動いている必要があります:

```powershell
# Ollama が起動しているか確認（何か表示されればOK）
ollama list

# もし「ollama が見つからない」と出たら → Ollama をインストールしてください
# もし何も表示されなかったら → モデルをダウンロード:
ollama pull qwen2.5:14b
```

### パターン1: エラーを解決したとき → 記録する

エラーを解決したら、**何が起きて、どう直したかを自分の言葉で書いて**ください:

```powershell
python C:\Projects\self-encyclopedia\scripts\agent.py compile "ここに何が起きたかを書く"
```

**実際の例:**
```powershell
python C:\Projects\self-encyclopedia\scripts\agent.py compile "pip install requestsを実行したらPermissionError: Permission deniedが出た。Windows 11、PowerShell、Python 3.13。管理者権限なしだった。--userオプションをつけたら解決した"
```

**何が起きるか（自動で全部やってくれる）:**
1. `01_Cases/` に「トラブル解決の記録」が作られる
2. `02_Glossary/` に登場した専門用語の解説が作られる（pip, PermissionError など）
3. `Index.md`（目次ページ）が更新される
4. 記事同士が `[[リンク]]` でつながる

**コツ:** 書く内容は完璧じゃなくてOK。「こんなエラーが出た。こうしたら直った」くらいで十分です。AIが整理してくれます。

### パターン2: 用語の意味がわからないとき → 調べる

```powershell
python C:\Projects\self-encyclopedia\scripts\agent.py glossary "調べたい用語"
```

**実際の例:**
```powershell
python C:\Projects\self-encyclopedia\scripts\agent.py glossary "Docker"
```

**何が起きるか:**
- `02_Glossary/Docker.md` という解説記事が作られる
- 「意味」「たとえ話」「何ができるか」「いつ使うか」「実践例」の5つの視点で解説される
- 同じ用語が既にあれば「既にあります」と表示されてスキップされる（重複しない）

### パターン3: 何をしたか覚えてないとき → AIに聞く

```powershell
python C:\Projects\self-encyclopedia\scripts\agent.py scan
```

**何が起きるか:**
- AIがPowerShellで最近打ったコマンドの履歴を自動で読む
- エラーや注目すべき操作があれば「これを記録しますか？」と聞いてくる
- `y`（はい）を押せば自動でパターン1と同じ処理が走る

---

## 方法B: Claude Code で使う（日本語で話しかけるだけ）

### はじめに確認すること

Claude Code を **`C:\Projects\self-encyclopedia`** フォルダの中で起動してください。
このフォルダで起動すると、Claude が `CLAUDE.md`（ルールブック）を自動で読み込みます。

```powershell
# プロジェクトフォルダに移動して Claude Code を起動
cd C:\Projects\self-encyclopedia
claude
```

### 使い方

コマンドを覚える必要はありません。日本語で話しかけるだけです:

| あなたの言い方 | Claude がやること |
|---------------|-----------------|
| 「今のエラーをまとめて」「この作業を記録して」 | → ケーススタディ + 用語リファレンスを自動生成 |
| 「○○って何？」「○○がわからない」 | → その用語の解説記事を自動生成 |
| 「○○を説明して」 | → まず会話で説明してくれて、同時に記事も作ってくれる |

Claude Code は会話の流れも見ているので、あなたが知らなそうな用語が出てきたら「これをリファレンスにまとめましょうか？」と提案してくれます（勝手には作りません）。

---

## 記録はどこに保存される？

すべてこのフォルダに保存されます:

```
C:\Users\PC_User\OneDrive\ドキュメント\用語集\MyReference\
│
├── 01_Cases\           ← トラブル解決の記録（日付_内容.md）
│   ├── 2026-04-10_pip-install-permission-error-windows.md
│   ├── 2026-04-10_wsl-ollama-port-conflict.md
│   └── ...
│
├── 02_Glossary\        ← 用語の解説（用語名.md）
│   ├── Docker.md
│   ├── Git.md
│   ├── pip.md
│   └── ...
│
└── Index.md            ← 全体の目次（ここから全記事に飛べる）
```

中身は普通のテキストファイル（Markdown）なので、**メモ帳や VS Code でも開けます。**
でも Obsidian で開くと、記事同士のリンクをクリックして移動したり、全体のつながりを図で見たりできるのでおすすめです。

→ Obsidian の接続方法は `OBSIDIAN_SETUP.md` を見てください。

---

## よくある質問

**Q: インターネットに繋がってなくても使える？**
→ 方法A（ローカルLLM）なら使えます。PC の中だけで完結します。
方法B（Claude Code）はインターネット接続が必要です。

**Q: 同じ用語を二度登録しちゃわない？**
→ 自動で重複チェックするのでスキップされます。大文字・小文字の違い（git と Git）も同一として扱います。

**Q: AIが作った記事の内容がイマイチだったら？**
→ 記事は普通の Markdown ファイルなので、Obsidian やメモ帳で自由に編集できます。AIの出力は叩き台と思ってください。

**Q: どこのフォルダでコマンドを打ってもいい？**
→ はい。フルパスで指定すればどこからでも動きます:
```powershell
python C:\Projects\self-encyclopedia\scripts\agent.py glossary "Git"
```

**Q: 「Ollama に繋がらない」と言われたら？**
→ Ollama サーバーが起動していません。PowerShell で以下を実行してください:
```powershell
ollama serve
```
その後、別の PowerShell ウィンドウを開いてコマンドを実行してください。
（`ollama serve` を実行した窓はサーバーとして動き続けるので、閉じないでください）

**Q: 方法Aと方法Bを両方使って大丈夫？**
→ 大丈夫です。どちらも同じ Vault（フォルダ）に記事を保存するので、混ざりません。

**Q: 記事を消したくなったら？**
→ 該当の `.md` ファイルを削除するだけでOKです。ただし `Index.md` にリンクが残るので、Index.md の該当行も消してください。

---

## セットアップ（初回だけ）

以下は既にセットアップ済みの場合は不要です。新しい PC で最初から使うときの手順:

### 方法A（ローカルLLM）に必要なもの

1. **Python**（3.10以上）をインストール
   - https://www.python.org/ からダウンロード
   - インストール時に「Add Python to PATH」にチェックを入れる

2. **Ollama** をインストール
   - https://ollama.com/ からダウンロード
   - インストール後: `ollama pull qwen2.5:14b`

3. **Python パッケージ** をインストール
   ```powershell
   pip install ollama --user
   ```

4. **動作確認**
   ```powershell
   python C:\Projects\self-encyclopedia\scripts\agent.py glossary "テスト"
   ```
   → `02_Glossary/テスト.md` が生成されれば成功。確認後に削除してOK。

### 方法B（Claude Code）に必要なもの

1. **Claude Code** をインストール
   - https://claude.ai/claude-code の案内に従う

2. **プロジェクトフォルダで起動**
   ```powershell
   cd C:\Projects\self-encyclopedia
   claude
   ```

3. **動作確認:** 「Dockerって何？」と話しかける
   → `02_Glossary/Docker.md` が生成されれば成功。

---

## カスタマイズしたくなったら

モデルの変更やテンプレートの改造など、詳しくは `DEVELOPER.md`（開発者マニュアル）を参照してください。
