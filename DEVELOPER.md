# Self-Encyclopedia — 開発者マニュアル

このドキュメントは「機能を追加・変更したい」人向けの設計図です。
後からこのファイルだけ読めば、システムの全体構造と改造方法がわかるようにしています。

> **注意:** このシステムには2つの使い方があります。
> - **ローカルLLM（Ollama）** — Python スクリプトで動く。オフラインOK
> - **Claude Code** — CLAUDE.md を読んで自動で動く。クラウド接続が必要
>
> 改造するときは「どちら側を変えるか」を意識してください。

---

## 全体アーキテクチャ

```
ユーザー
  │
  ├─【方法A: ローカルLLM】──────────────────────────────────
  │  PowerShell で実行:
  │    python scripts/agent.py compile/glossary/scan
  │       │
  │       ├── agent.py ← 全処理の心臓部（Python スクリプト）
  │       ├── config.json ← パス・モデル名の設定ファイル
  │       ├── Ollama (localhost:11434) ← ローカルLLM で文章生成
  │       │     model: qwen2.5:14b（メイン）/ gemma2:9b（予備）
  │       └── ファイル書き込み → Obsidian Vault
  │
  └─【方法B: Claude Code】──────────────────────────────────
     Claude Code を起動して日本語で話しかける:
     「まとめて」「○○って何？」
        │
        ├── CLAUDE.md ← 行動規範（Claude が起動時に自動で読む）
        ├── compile.md ← 「まとめて」時の手順書
        ├── .mcp.json ← MCP 経由で Vault に読み書きする設定
        └── ファイル書き込み → Obsidian Vault

     ★ Claude Code は agent.py を使わない。
       CLAUDE.md のルールに従って直接ファイルを生成する。
```

**データの最終到達先（共通）:**

```
C:\Users\PC_User\OneDrive\ドキュメント\用語集\MyReference\
├── 01_Cases\           ← トラブル解決の記録
├── 02_Glossary\        ← 用語の解説
└── Index.md            ← 全体の目次
```

---

## ファイル一覧と役割

### 全体に関わるファイル

| ファイル | 場所 | 何をしているか |
|----------|------|---------------|
| `config.json` | プロジェクト直下 | **全設定の中心。** Vault のパス、モデル名、MCP設定。ローカルLLM側の設定はここで管理 |
| `Index.md` | Vault 直下 | 全記事の目次。自動更新される |

### ローカルLLM（agent.py）側のファイル

| ファイル | 場所 | 何をしているか |
|----------|------|---------------|
| `agent.py` | `scripts/` | **心臓部。** LLM呼び出し → Markdown生成 → ファイル書き込みの全処理 |
| `template_case.md` | `scripts/` | ケーススタディのテンプレート見本（人間の参考用） |
| `template_glossary.md` | `scripts/` | 用語リファレンスのテンプレート見本（人間の参考用） |

### Claude Code 側のファイル

| ファイル | 場所 | 何をしているか |
|----------|------|---------------|
| `CLAUDE.md` | プロジェクト直下 | **Claude Code の行動規範。** トリガー条件・記事形式・文体ルールを定義。Claude Code が起動時に自動で読む |
| `.mcp.json` | プロジェクト直下 | MCP Filesystem サーバーの接続設定。Claude Code が Vault のファイルを読み書きするために必要 |
| `compile.md` | `scripts/` | 「まとめて」と言われたとき Claude Code が参照する手順書 |

### ドキュメント

| ファイル | 対象読者 | 内容 |
|----------|---------|------|
| `HOW_TO_USE.md` | エンドユーザー | 使い方ガイド（初心者向け） |
| `DEVELOPER.md` | 開発者 | このファイル |
| `OBSIDIAN_SETUP.md` | ユーザー | Obsidian との接続手順 |

---

## agent.py の構造（関数マップ）

```
agent.py
│
├── 設定読み込み（config.json → VAULT, MODEL 等の変数に格納）
│
├── ask_llm(system, user)           ← Ollama にプロンプトを送る（全機能の基盤）
│     失敗時 → FALLBACK_MODEL で自動リトライ
│
├── get_recent_terminal_history()   ← PowerShell 履歴ファイルを読む
├── list_existing_glossary()        ← 02_Glossary/ の .md 一覧を取得
├── glossary_exists(term)           ← 重複チェック（大文字小文字を無視して比較）
├── write_article(dir, name, md)    ← Markdown ファイルを書き込む
├── update_index(cases, glossary)   ← Index.md の末尾にリンクを追記
├── extract_terms(text)             ← LLM にテキストから専門用語を最大5つ抽出させる
├── make_case_filename(context)     ← コンテキストから kebab-case ファイル名を生成
│
├── GLOSSARY_SYSTEM                 ← 用語リファレンス生成のシステムプロンプト（定数）
├── COMPILE_SYSTEM                  ← ケーススタディ生成のシステムプロンプト（定数）
│
├── cmd_glossary(term)              ← 「glossary」コマンドの処理
│   └── ask_llm → write_article → update_index
│
├── cmd_compile(context)            ← 「compile」コマンドの処理
│   ├── ask_llm (ケース生成)
│   ├── 品質チェック (必須セクションの存在確認、最大2回リトライ)
│   ├── フォールバック (LLMが失敗し続けたらスクリプトでテンプレートを組み立て)
│   ├── make_case_filename → write_article
│   └── extract_terms → cmd_glossary 相当の処理 (各用語) → update_index
│
└── cmd_scan()                      ← 「scan」コマンドの処理
    └── get_recent_terminal_history → ask_llm (判定) → cmd_compile
```

### 品質チェック（compile コマンド）の流れ

```
LLM にケーススタディ生成を依頼
  ↓
必須セクションがあるか確認: ["## 何が起きたか", "## なぜ起きたか", "## どう直したか"]
  ↓ 足りない場合
リトライ (最大2回、LLM に再依頼)
  ↓ それでも足りない場合
フォールバック: ユーザーのコンテキストをそのまま使ってテンプレートを組み立てる
  ↓
ファイル書き込み
```

---

## ローカルLLM（agent.py）の改造ガイド

> 以下は `scripts/agent.py` を直接編集する場合のガイドです。
> Claude Code の動作を変えたい場合は、この後の「Claude Code の改造ガイド」を参照。

### 1. 用語リファレンスの形式を変えたい

**何を変えるか:** LLM に渡すテンプレートの見出し・構造

**変更箇所:** `agent.py` の `GLOSSARY_SYSTEM` 変数（164行目付近）

```python
# ← この定数がLLMへのシステムプロンプト。テンプレートの見出しを書き換えれば出力が変わる
GLOSSARY_SYSTEM = """あなたは「Self-Encyclopedia」の用語解説AIです。
...
テンプレート:
# {用語名}
## 意味 (What It Is)     ← 見出しを追加・削除・名前変更できる
...
"""
```

**同時に変更すべき箇所（忘れるとズレる）:**
| ファイル | 場所 | 理由 |
|----------|------|------|
| `CLAUDE.md` | 「リファレンス (02_Glossary)」セクション | Claude Code 側も同じ形式にするため |
| `template_glossary.md` | `scripts/` | テンプレート見本を最新に合わせるため |

### 2. ケーススタディの形式を変えたい

**変更箇所:** `agent.py` の `COMPILE_SYSTEM` 変数（278行目付近）

```python
COMPILE_SYSTEM = """あなたはトラブルシューティングの記録係です...
## 何が起きたか (What Happened)   ← ここの見出しを変える
...
"""
```

**重要:** 品質チェック（346行目付近）の `required_sections` も必ず合わせて変更すること:
```python
# ← ここの見出し名が COMPILE_SYSTEM と一致しないと、毎回リトライが走る
required_sections = ["## 何が起きたか", "## なぜ起きたか", "## どう直したか"]
```

**さらにフォールバック（377行目付近）のテンプレートも合わせること:**
```python
# ← LLMが何度失敗しても、最低限この構造で記事が出力される
case_article = f"""---
tags: [case]
...
## 何が起きたか (What Happened)   ← ここも同じ見出しに
...
"""
```

**同時に変更すべき箇所:**
| ファイル | 場所 | 理由 |
|----------|------|------|
| `CLAUDE.md` | 「ケーススタディ (01_Cases)」セクション | Claude Code 側も同じ形式にするため |
| `compile.md` | `scripts/` | Claude Code の手順書 |
| `template_case.md` | `scripts/` | テンプレート見本 |

### 3. LLMモデルを変更したい

**変更箇所:** `config.json`

```json
"ollama": {
    "model": "qwen2.5:14b",     ← メインモデル名（ollama list で表示される名前）
    "fallback": "gemma2:9b",    ← メインが失敗したときに使う予備モデル
    "endpoint": "http://localhost:11434"  ← 通常は変更不要
}
```

**手順:**
```powershell
# 1. 新しいモデルをダウンロード
ollama pull 新しいモデル名

# 2. config.json を編集（上記の "model" を書き換え）

# 3. テスト実行
python scripts/agent.py glossary "テスト"
# → 02_Glossary/テスト.md が生成されればOK。内容を確認して削除する
```

**モデル選びの目安（VRAM 24GB / RTX 4090 の場合）:**
| モデル | サイズ | 速度 | 品質 | 備考 |
|--------|--------|------|------|------|
| `qwen2.5:14b` | 約9GB | 中 | 良 | 現在のメイン。日本語もそこそこ |
| `qwen2.5:7b` | 約5GB | 速い | 中 | 速度優先ならこちら |
| `gemma2:9b` | 約6GB | 中 | 中 | 現在のフォールバック |
| `llama3:8b` | 約5GB | 速い | 中 | 英語は強いが日本語はやや弱い |

### 4. 新しいコマンドを追加したい

**例: `python scripts/agent.py search "キーワード"` で Vault 内の記事を検索する**

手順は3箇所への追記:

```python
# ── (1) agent.py の末尾付近、main() 内のサブコマンド定義に追加 ──
p_search = sub.add_parser("search", help="Vault内の記事を検索する")
p_search.add_argument("keyword", help="検索キーワード")

# ── (2) 同じく main() 内の分岐に追加 ──
elif args.command == "search":
    cmd_search(args.keyword)

# ── (3) 処理関数を新規作成（cmd_scan() の後あたりに置く） ──
def cmd_search(keyword: str):
    """Vault 内の記事をキーワード検索する。"""
    results = []
    for md_file in VAULT.rglob("*.md"):
        content = md_file.read_text(encoding="utf-8")
        if keyword.lower() in content.lower():
            results.append(md_file.relative_to(VAULT))
    if results:
        print(f"'{keyword}' が見つかった記事:")
        for r in results:
            print(f"  - {r}")
    else:
        print(f"'{keyword}' に一致する記事はありません。")
```

### 5. Vault のフォルダ構成を変えたい

**変更箇所:** `config.json` の `paths` セクション

```json
"paths": {
    "vault": "C:\\Users\\PC_User\\OneDrive\\ドキュメント\\用語集\\MyReference",
    "cases": "...\\MyReference\\01_Cases",
    "glossary": "...\\MyReference\\02_Glossary",
    "index": "...\\MyReference\\Index.md"
}
```

**新しいカテゴリ（例: `03_Tips`）を追加する場合:**
1. `config.json` の `paths` に新パスを追加（例: `"tips": "...\\MyReference\\03_Tips"`）
2. `agent.py` の先頭にパスを読み込む変数を追加（例: `TIPS_DIR = Path(CONFIG["paths"]["tips"])`）
3. 新カテゴリ用のコマンドや処理関数を追加
4. `update_index()` 内に新セクションへの追記ロジックを追加
5. `Index.md` に新セクションの見出しを追加

### 6. 用語の抽出ロジックを変えたい

**変更箇所:** `agent.py` の `extract_terms()` 関数（142行目付近）

```python
def extract_terms(text: str) -> list[str]:
    prompt = f"""以下のテキストに登場するPC・IT関連の専門用語を抽出してください。
    ...
    最大5つまで。  ← この数を変えれば抽出数が変わる
    """
    # ↓ この部分で LLM 出力のクリーニングをしている
    # 番号(1. 2. 3.)、記号(* ` 「」)、空行を除去して用語名だけにする
```

**抽出を増やしたい場合:** 「最大5つまで」→「最大10つまで」に変更し、`return terms[:5]` → `return terms[:10]` に変更

### 7. Index.md の自動更新ロジックを変えたい

**変更箇所:** `agent.py` の `update_index()` 関数（107行目付近）

この関数は以下のロジックで動いている:
- 新しいケースは `## 📖 技術リファレンス (Glossary)` の直前に挿入
- 新しい用語は `---`（最終セクション区切り）の直前に挿入
- 最終更新日を現在日付で上書き

**注意:** Index.md のレイアウトを大幅に変えると、この関数のマーカー文字列が見つからなくなり、リンクが追記されなくなる。マーカーを変える場合はこの関数内の文字列も合わせて変更すること。

---

## Claude Code の改造ガイド

> 以下は Claude Code の動作を変えたい場合のガイドです。
> agent.py（ローカルLLM）とは独立しているので、片方だけ変えても問題ありません。

### 1. Claude Code のトリガー（反応条件）を変えたい

**変更箇所:** `CLAUDE.md` の「トリガー一覧」セクション

現在のトリガー:
| トリガー | ユーザーの発言例 | 動作 |
|----------|----------------|------|
| トリガー1: まとめて系 | 「まとめて」「記録して」 | ケーススタディ + 用語リファレンスを生成 |
| トリガー2: わからない系 | 「○○って何？」「わからない」 | 用語リファレンスを生成 |
| トリガー3: 提案型 | （AIが検知して提案） | ユーザー同意後に用語リファレンスを生成 |

**新しいトリガーを追加する例:**
```markdown
### トリガー4: コードレビュー

ユーザーが「このコードをレビューして」と言ったら、
レビュー結果を `03_Reviews/` に記録する。
```

`CLAUDE.md` に書くだけで Claude Code が自動的に従うようになります。

### 2. Claude Code の記事形式を変えたい

**変更箇所:** `CLAUDE.md` の「記事の書き方」セクション

ここに書かれた指示が Claude Code の出力形式を決めています。
見出しの名前、必須項目、文体ルールなどを書き換えればOK。

**ローカルLLM側も揃えたい場合は `agent.py` の `GLOSSARY_SYSTEM` / `COMPILE_SYSTEM` も変更すること。**

### 3. Claude Code が Vault にアクセスできなくなった

**確認箇所:** `.mcp.json`

```json
{
  "mcpServers": {
    "obsidian-vault": {
      "command": "npx",
      "args": [
        "-y",
        "@anthropic-ai/mcp-filesystem",
        "C:\\Users\\PC_User\\OneDrive\\ドキュメント\\用語集\\MyReference"
                ↑ ここが Vault の実パスと一致しているか確認
      ]
    }
  }
}
```

### 4. Claude Code の手順書を変えたい

**変更箇所:** `scripts/compile.md`

「まとめて」系のトリガーが発動したとき、Claude Code はこのファイルを参照して処理の流れを決めます。手順を追加・削除・並べ替えできます。

---

## 設定ファイル詳細

### config.json（ローカルLLM用の設定）

```json
{
  "paths": {
    "vault": "...",      // Vault のルート。移動したらここを変更
    "cases": "...",      // 01_Cases のパス
    "glossary": "...",   // 02_Glossary のパス
    "index": "...",      // Index.md のパス
    "scripts": "..."     // スクリプトのパス
  },
  "ollama": {
    "model": "...",      // ollama list で表示される名前
    "fallback": "...",   // メインが失敗したとき使うモデル
    "endpoint": "..."    // 通常は http://localhost:11434
  },
  "templates": {
    "case_study": "...",      // テンプレートファイルのパス（参考用）
    "glossary_entry": "..."
  }
}
```

### .mcp.json（Claude Code 専用の設定）

```json
{
  "mcpServers": {
    "obsidian-vault": {
      "command": "npx",
      "args": ["-y", "@anthropic-ai/mcp-filesystem", "Vaultの絶対パス"]
      // ↑ このパスが config.json の vault パスと一致していること
    }
  }
}
```

### CLAUDE.md（Claude Code 専用の行動規範）

Claude Code はプロジェクトフォルダ起動時にこのファイルを自動で読み込みます。
つまり、ここに書いた内容がそのまま Claude Code のルールになります。

---

## 両方を変えたいときのチェックリスト

記事の形式やルールを変更するとき、両系統で整合性を保つためのチェックリスト:

### 用語リファレンスの形式を変えた場合
- [ ] `agent.py` の `GLOSSARY_SYSTEM` を変更した
- [ ] `CLAUDE.md` の「リファレンス (02_Glossary)」セクションを変更した
- [ ] `scripts/template_glossary.md` を変更した

### ケーススタディの形式を変えた場合
- [ ] `agent.py` の `COMPILE_SYSTEM` を変更した
- [ ] `agent.py` の `required_sections`（品質チェック）を変更した
- [ ] `agent.py` のフォールバックテンプレート（377行目付近）を変更した
- [ ] `CLAUDE.md` の「ケーススタディ (01_Cases)」セクションを変更した
- [ ] `scripts/compile.md` を変更した
- [ ] `scripts/template_case.md` を変更した

### Vault のパスを変えた場合
- [ ] `config.json` の `paths` セクションを変更した
- [ ] `.mcp.json` のパスを変更した
- [ ] `CLAUDE.md` の「パス」セクションを変更した
- [ ] 実際のフォルダが存在することを確認した

---

## トラブルシューティング（開発時）

### ローカルLLM（agent.py）側

| 症状 | 原因 | 対処 |
|------|------|------|
| `ollama` モジュールが見つからない | Python パッケージ未インストール | `pip install ollama --user` |
| Ollama に繋がらない | サーバー未起動 | `ollama serve` を実行 |
| LLMがテンプレートを守らない | プロンプトが複雑すぎる | `GLOSSARY_SYSTEM` / `COMPILE_SYSTEM` を簡潔にする |
| 毎回リトライが走る | 品質チェックの見出し名がプロンプトと不一致 | `required_sections` の文字列を確認 |
| 重複記事が作られる | 大文字小文字の違い | `glossary_exists()` が正しく動いているか確認 |
| Index.md が更新されない | マーカー文字列が変わった | `update_index()` 内の文字列マッチングを確認 |
| コマンドが認識されない | `main()` に分岐がない | サブコマンド登録と `elif` の両方を追加 |
| 生成された記事が空 or 1行だけ | LLMの出力が不安定 | モデルを変えるか、プロンプトを簡潔にする |

### Claude Code 側

| 症状 | 原因 | 対処 |
|------|------|------|
| Claude Code が記事を作らない | トリガーに合致する発言をしていない | `CLAUDE.md` のトリガー一覧を確認 |
| Vault にファイルが書けない | MCP 設定が間違っている | `.mcp.json` のパスを確認 |
| 形式がおかしい | `CLAUDE.md` の指示が曖昧 | 具体的な見出し名とテンプレートを明記する |
| 古い Vault パスに書いている | `CLAUDE.md` のパスが古い | パスセクションを最新に更新 |

---

## 拡張アイデア

将来追加できそうな機能:

- **`search` コマンド** — Vault 内の全文検索（上のコマンド追加ガイドにサンプルあり）
- **`stats` コマンド** — 記事数・用語数・最近の更新を表示
- **`review` コマンド** — 既存記事の品質チェック＆改善提案
- **`export` コマンド** — 全記事をPDFや静的サイトに変換
- **タグ自動分類** — Index.md のカテゴリ振り分けを LLM に自動判定させる
- **定期スキャン** — Windows タスクスケジューラで `scan` を毎日自動実行
- **Web UI** — ブラウザから記事の閲覧・検索ができるダッシュボード
