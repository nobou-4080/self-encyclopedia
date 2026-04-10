# Self-Encyclopedia

**PCでの「困った」と「学び」を、AIが自動で整理して Obsidian に蓄積する個人百科事典システム**

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![Ollama](https://img.shields.io/badge/Ollama-Local%20LLM-green)
![Claude Code](https://img.shields.io/badge/Claude%20Code-supported-purple)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## どんなツール？

エラーを解決したとき、新しい技術用語に出会ったとき——そういう「学びの瞬間」をその場でAIが記事にして、Obsidian の Vault に保存します。

記事同士は `[[wikilink]]` で自動的につながるので、時間が経つほど **自分だけの百科事典** が育っていきます。

### 3つの機能

| コマンド | 何をしてくれるか |
|----------|----------------|
| `compile` | エラー解決の経緯を伝えると、**トラブル記録** + **関連用語の解説** を自動生成 |
| `glossary` | 用語名を伝えると、意味・比喩・使い方・実践例を含む **解説記事** を生成 |
| `scan` | PowerShell の履歴を AI が自動で読み、記録すべきものを提案 |

### 2つの使い方

| 方法 | 特徴 |
|------|------|
| **ローカルLLM（Ollama）** | オフライン動作。Python スクリプトで実行 |
| **Claude Code** | 日本語で話しかけるだけ。クラウド接続が必要 |

---

## デモ

```powershell
# エラーの解決記録を自動生成
python scripts/agent.py compile "pip installでPermissionErrorが出た。--userオプションで解決した"

# 用語の解説記事を自動生成
python scripts/agent.py glossary "Docker"

# PowerShellの履歴からAIが自動で記録候補を抽出
python scripts/agent.py scan
```

### 生成される記事の例

**ケーススタディ（トラブル記録）:**
```markdown
## 何が起きたか (What Happened)
Windows 11 / PowerShell / Python 3.13 環境で `pip install requests` を実行したところ、
PermissionError: [Errno 13] Permission denied が発生した。

## なぜ起きたか (Root Cause)
管理者権限なしで実行したため、システム全体の Python ディレクトリへの書き込みが拒否された。

## どう直したか (Solution)
1. `pip install requests --user` でユーザーフォルダにインストール

## 関連リファレンス
[[pip]] [[PermissionError]] [[Python]]
```

**用語リファレンス:**
```markdown
# pip
## 意味 — Pythonのパッケージ管理ツール
## 比喩 — スマホの「App Store」のPython版
## 役割とできること — ライブラリのインストール・削除・更新
## いつ・どこで使うか — 新しいプロジェクトを始めるとき
## 実践例 — pip install requests  # HTTPライブラリをインストール
```

---

## セットアップ

### 必要なもの

- **Python** 3.10 以上
- **Ollama**（ローカルLLM を使う場合）
- **Obsidian**（記事を閲覧する場合。なくてもファイルは生成される）
- **Claude Code**（Claude Code から使う場合）

### インストール

```bash
# 1. リポジトリをクローン
git clone https://github.com/YOUR_USERNAME/self-encyclopedia.git
cd self-encyclopedia

# 2. Python パッケージをインストール
pip install ollama --user

# 3. Ollama のモデルをダウンロード
ollama pull qwen2.5:14b

# 4. 設定ファイルを作成（パスを自分の環境に合わせて編集）
cp config.example.json config.json
# config.json 内の paths.vault 等を自分の Obsidian Vault パスに書き換える

# 5. Vault のフォルダ構造を作成
mkdir -p "$(jq -r .paths.vault config.json)/01_Cases"
mkdir -p "$(jq -r .paths.vault config.json)/02_Glossary"

# 6. 動作確認
python scripts/agent.py glossary "テスト"
```

### Claude Code で使う場合（追加設定）

```bash
# MCP 設定ファイルを作成
cp .mcp.example.json .mcp.json
# .mcp.json 内のパスを自分の Vault パスに書き換える

# プロジェクトフォルダで Claude Code を起動
claude
```

---

## アーキテクチャ

```
ユーザー
  │
  ├─ [ローカルLLM] PowerShell → agent.py → Ollama → Vault (Markdown)
  │
  └─ [Claude Code] 日本語で対話 → CLAUDE.md (行動規範) → Vault (Markdown)
                                    ↑ MCP Filesystem で読み書き
```

### ファイル構成

```
self-encyclopedia/
├── scripts/
│   ├── agent.py              # ローカルLLM の心臓部
│   ├── compile.md            # Claude Code 用の手順書
│   ├── template_case.md      # ケーススタディのテンプレート
│   └── template_glossary.md  # 用語リファレンスのテンプレート
├── CLAUDE.md                 # Claude Code の行動規範
├── config.example.json       # 設定ファイルのサンプル
├── .mcp.example.json         # MCP 設定のサンプル
├── HOW_TO_USE.md             # ユーザーガイド
├── DEVELOPER.md              # 開発者マニュアル
└── OBSIDIAN_SETUP.md         # Obsidian 接続手順
```

### Vault に生成されるファイル

```
YourObsidianVault/
├── 01_Cases/                 # トラブル解決の記録
│   └── 2026-04-10_pip-install-permission-error-windows.md
├── 02_Glossary/              # 用語の解説
│   ├── pip.md
│   ├── Docker.md
│   └── Git.md
└── Index.md                  # 全記事の目次（自動更新）
```

---

## 技術的な工夫

### ローカルLLM の出力品質を担保する仕組み

ローカルLLM（Qwen 2.5 14B）は指示通りのテンプレートを出力しないことがあるため、3段階の品質保証を実装:

1. **初回生成** — システムプロンプトでテンプレートを指示
2. **リトライ（最大2回）** — 必須セクションが欠けていたら再生成を依頼
3. **フォールバック** — それでも失敗したら、ユーザーの入力を使ってスクリプト側でテンプレートを組み立てる

### 用語の重複防止

大文字・小文字を無視した重複チェック（`Git` と `git` は同一と判定）により、同じ用語が二重に作られることを防止。

### 双方向リンク

- ケーススタディ → 用語リファレンスへの `[[wikilink]]` を本文中に自動挿入
- 用語リファレンス → ケーススタディへのリンクを `frontmatter` に自動記録
- `Index.md` に全記事のリンクを自動追記

---

## カスタマイズ

| やりたいこと | 変更するファイル |
|-------------|----------------|
| LLM モデルを変更 | `config.json` の `ollama.model` |
| 記事の形式を変更 | `agent.py` の `GLOSSARY_SYSTEM` / `COMPILE_SYSTEM` |
| Claude Code の振る舞いを変更 | `CLAUDE.md` |
| Vault のパスを変更 | `config.json` の `paths` + `.mcp.json` |
| 新しいコマンドを追加 | `agent.py` の `main()` に追記 |

詳しくは [DEVELOPER.md](DEVELOPER.md) を参照。

---

## 動作環境

- **OS:** Windows 10/11（WSL でも動作可能）
- **GPU:** VRAM 12GB 以上推奨（qwen2.5:14b 使用時）
- **開発・テスト環境:** Windows 11 / RTX 4090 / Python 3.13 / Ollama / Qwen 2.5 14B (Q4_K_M)

---

## ライセンス

MIT License
