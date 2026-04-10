"""
Self-Encyclopedia ローカルLLMエージェント
=========================================
Ollama (Qwen 2.5 14B) を使って、エラーや学びを
Obsidian Vault へ自動編纂するスクリプト。

使い方:
  python scripts/agent.py compile "エラーの説明やコンテキスト"
  python scripts/agent.py glossary "用語名"
  python scripts/agent.py scan     (直近のターミナル履歴からまとめる)
"""

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

import ollama

# ── 設定読み込み ──────────────────────────────────────────────

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
CONFIG_PATH = PROJECT_DIR / "config.json"

with open(CONFIG_PATH, encoding="utf-8") as f:
    CONFIG = json.load(f)

VAULT = Path(CONFIG["paths"]["vault"])
CASES_DIR = VAULT / "01_Cases"
GLOSSARY_DIR = VAULT / "02_Glossary"
INDEX_PATH = VAULT / "Index.md"
MODEL = CONFIG["ollama"]["model"]
FALLBACK_MODEL = CONFIG["ollama"]["fallback"]

TODAY = datetime.now().strftime("%Y-%m-%d")


# ── Ollama 呼び出し ──────────────────────────────────────────

def ask_llm(system_prompt: str, user_prompt: str) -> str:
    """Ollama にプロンプトを送って応答テキストを返す。"""
    try:
        response = ollama.chat(
            model=MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        return response["message"]["content"]
    except Exception as e:
        print(f"[WARN] {MODEL} で失敗、フォールバック {FALLBACK_MODEL} を試行: {e}")
        response = ollama.chat(
            model=FALLBACK_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        return response["message"]["content"]


# ── ターミナル履歴取得 ────────────────────────────────────────

def get_recent_terminal_history(lines: int = 50) -> str:
    """PowerShell の直近のコマンド履歴を取得する。"""
    history_path = Path.home() / "AppData/Roaming/Microsoft/Windows/PowerShell/PSReadLine/ConsoleHost_history.txt"
    if history_path.exists():
        with open(history_path, encoding="utf-8", errors="replace") as f:
            all_lines = f.readlines()
        return "".join(all_lines[-lines:])
    return "(履歴ファイルが見つかりませんでした)"


# ── 既存記事の一覧 ───────────────────────────────────────────

def list_existing_glossary() -> list[str]:
    """02_Glossary/ にある既存の用語名リストを返す。"""
    if not GLOSSARY_DIR.exists():
        return []
    return [p.stem for p in GLOSSARY_DIR.glob("*.md")]


def glossary_exists(term: str) -> bool:
    """大文字小文字を無視して、既に同名の用語リファレンスがあるか確認する。"""
    existing = list_existing_glossary()
    return term.lower() in [e.lower() for e in existing]


# ── ファイル書き込み ─────────────────────────────────────────

def write_article(directory: Path, filename: str, content: str) -> Path:
    """Markdown ファイルを書き込む。"""
    directory.mkdir(parents=True, exist_ok=True)
    filepath = directory / filename
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"  [OK] {filepath}")
    return filepath


# ── Index.md 更新 ────────────────────────────────────────────

def update_index(new_cases: list[tuple[str, str]] = None,
                 new_glossary: list[tuple[str, str]] = None):
    """Index.md に新しい記事リンクを追加する。"""
    content = INDEX_PATH.read_text(encoding="utf-8")

    if new_cases:
        case_links = "\n".join(
            f"- [[{name}]] — {summary}" for name, summary in new_cases
        )
        placeholder = "_まだ記事がありません。最初のケースが追加されると、ここに自動でリンクされます。_"
        if placeholder in content:
            content = content.replace(placeholder, case_links)
        else:
            marker = "## 📖 技術リファレンス (Glossary)"
            content = content.replace(marker, case_links + "\n\n" + marker)

    if new_glossary:
        glossary_links = "\n".join(
            f"- [[{term}]] — {defn}" for term, defn in new_glossary
        )
        placeholder = "_まだ記事がありません。最初の用語が追加されると、ここに自動でリンクされます。_"
        if placeholder in content:
            content = content.replace(placeholder, glossary_links)
        else:
            marker = "\n---\n"
            idx = content.rfind(marker)
            if idx != -1:
                content = content[:idx] + "\n" + glossary_links + content[idx:]

    content = re.sub(r"\*最終更新:.*\*", f"*最終更新: {TODAY}*", content)
    INDEX_PATH.write_text(content, encoding="utf-8")
    print(f"  [OK] Index.md 更新完了")


# ── 用語抽出 ─────────────────────────────────────────────────

def extract_terms(text: str) -> list[str]:
    """LLM にテキストから専門用語を抽出させる。一行一用語で返させる。"""
    prompt = f"""以下のテキストに登場するPC・IT関連の専門用語を抽出してください。
一行に一つずつ、用語名だけを書いてください。余計な説明は不要です。
一般的すぎる語（ファイル、フォルダなど）は除外してください。
最大5つまで。

テキスト:
{text}"""
    raw = ask_llm("専門用語を抽出するアシスタントです。一行一用語で出力してください。", prompt)
    terms = []
    for line in raw.strip().splitlines():
        cleaned = line.strip().lstrip("0123456789.-) ").strip()
        cleaned = re.sub(r"[*`「」【】]", "", cleaned).strip()
        if cleaned and len(cleaned) < 40:
            terms.append(cleaned)
    return terms[:5]


# ── コマンド: glossary ───────────────────────────────────────

GLOSSARY_SYSTEM = """あなたは「Self-Encyclopedia」の用語解説AIです。
指定された用語を、以下のテンプレートに正確に従って Markdown で解説してください。
テンプレートの見出し構造をそのまま使い、各セクションを埋めてください。

★最重要ルール★
この辞典の目的は「調べた人が、自分の状況で使えるようになる」ことです。
「○○とは何か」だけでなく「自分がいつ・どこで・どう使えばいいか」「これを使うと何ができるか」まで必ず書いてください。

テンプレート:

---
tags: [glossary]
created: {date}
aliases: []
related_cases: []
---

# {用語名}

## 意味 (What It Is)

（本質を一言〜二文で）

## 比喩 (Analogy)

（日常のたとえ話で直感的に。料理、郵便、道具箱、RPGなど身近なもので）

## 役割とできること (Why It Matters)

（なぜ必要か。そして「これがあると何ができるようになるか」を具体的に書く）

**できること:**
- （具体的にできること1）
- （具体的にできること2）
- （具体的にできること3）

## いつ・どこで使うか (When & Where)

（自分がどういう場面でこれに出会うか、どういうときに使うべきか）

**こんなときに使う:**
- （場面1）
- （場面2）

**コード上ではここに現れる:**
（コードやコマンドの中で、この用語がどの部分に対応するかを示す。該当しなければ省略可）

## 実践例 (Hands-On Example)

（コピペで動くコマンドやコードをコードブロックで書き、各行に「何をしているか」のコメントを付ける）

## 関連記事

（関連する用語があれば [[用語名]] のリンクで。なければ「なし」）

ルール:
- 日本語で書く
- 初心者でもわかりやすく
- テンプレートの構造を変えない
- 「できること」は必ず箇条書きで書く
- コード例には日本語コメントを付ける
"""


def cmd_glossary(term: str):
    """単一の用語リファレンスを生成する。"""
    existing = list_existing_glossary()
    if glossary_exists(term):
        print(f"[INFO] '{term}' は既に存在します: {GLOSSARY_DIR / f'{term}.md'}")
        return

    prompt = f"""「{term}」を解説してください。

今日の日付: {TODAY}
既存の用語（[[リンク]]候補）: {', '.join(existing) if existing else 'なし'}

テンプレートに従って Markdown を出力してください。"""

    print(f"[1/3] '{term}' の解説を LLM に依頼中...")
    raw = ask_llm(GLOSSARY_SYSTEM, prompt)

    # コードブロックで囲まれている場合は中身を取り出す
    md_match = re.search(r"```(?:markdown|md)?\s*\n([\s\S]*?)```", raw)
    if md_match:
        article = md_match.group(1).strip()
    else:
        article = raw.strip()

    # frontmatter がなければ付与
    if not article.startswith("---"):
        article = f"""---
tags: [glossary]
created: {TODAY}
aliases: []
related_cases: []
---

{article}"""

    print("[2/3] 記事を書き込み中...")
    write_article(GLOSSARY_DIR, f"{term}.md", article)

    # 一言定義を記事から抽出
    defn_match = re.search(r"## 意味.*?\n\n(.+?)(?:\n\n|\n##)", article, re.DOTALL)
    definition = defn_match.group(1).strip()[:60] if defn_match else term

    print("[3/3] Index.md を更新中...")
    update_index(new_glossary=[(term, definition)])

    print(f"\n✓ '{term}' のリファレンス作成完了!")


# ── コマンド: compile ────────────────────────────────────────

COMPILE_SYSTEM = """あなたはトラブルシューティングの記録係です。日本語で書いてください。

ユーザーが伝える内容を元に、以下の5つのセクションで記事を書いてください。
全セクション必須です。省略しないでください。

## 何が起きたか (What Happened)
ここに環境情報（OS、ツール名）と、発生した現象・エラーメッセージを書く。

## なぜ起きたか (Root Cause)
ここにエラーの根本原因を書く。

## どう直したか (Solution)
ここに解決手順をステップ形式で書く。

## 学んだこと (Takeaway)
ここに今後に活かせる教訓を書く。

## 関連リファレンス
ここに登場した専門用語を [[用語名]] の形式でリストする。
"""


def make_case_filename(context: str) -> str:
    """コンテキストからケースのファイル名を生成する。"""
    prompt = f"""以下の内容を表す短い英語のスラッグ（ハイフン区切り、3〜5語）を1つだけ出力してください。
余計な説明は不要です。スラッグだけ出力してください。

内容: {context[:200]}"""
    raw = ask_llm("短い英語スラッグを生成するアシスタントです。スラッグだけ出力してください。", prompt)
    slug = raw.strip().splitlines()[0].strip().lower()
    slug = re.sub(r"[^a-z0-9\-]", "", slug)[:50]
    if not slug:
        slug = "untitled"
    return f"{TODAY}_{slug}.md"


def cmd_compile(context: str):
    """エラーや学びをケーススタディ + 用語リファレンスとして編纂する。"""
    existing = list_existing_glossary()

    # Step 1: ケーススタディ生成
    prompt = f"""以下のコンテキストからケーススタディを書いてください。

【コンテキスト】
{context}

【今日の日付】{TODAY}

テンプレートに従って Markdown を出力してください。"""

    print("[1/5] ケーススタディを LLM に依頼中...")
    raw = ask_llm(COMPILE_SYSTEM, prompt)

    md_match = re.search(r"```(?:markdown|md)?\s*\n([\s\S]*?)```", raw)
    if md_match:
        case_article = md_match.group(1).strip()
    else:
        case_article = raw.strip()

    if not case_article.startswith("---"):
        case_article = f"""---
tags: [case]
created: {TODAY}
related_glossary: []
---

{case_article}"""

    # 品質チェック: 必須セクションがあるか（最大2回リトライ）
    required_sections = ["## 何が起きたか", "## なぜ起きたか", "## どう直したか"]
    for attempt in range(2):
        missing = [s for s in required_sections if s not in case_article]
        if not missing:
            break
        print(f"  [WARN] 必須セクション不足 ({', '.join(missing)})、再生成中... (試行{attempt+2})")
        retry_prompt = f"""もう一度書き直してください。以下のセクションが必ず含まれている必要があります:
- ## 何が起きたか (What Happened)
- ## なぜ起きたか (Root Cause)
- ## どう直したか (Solution)
- ## 学んだこと (Takeaway)
- ## 関連リファレンス

コンテキスト:
{context}

今日の日付: {TODAY}
テンプレートの全セクションを必ず含めてください。"""
        raw2 = ask_llm(COMPILE_SYSTEM, retry_prompt)
        md_match2 = re.search(r"```(?:markdown|md)?\s*\n([\s\S]*?)```", raw2)
        case_article = md_match2.group(1).strip() if md_match2 else raw2.strip()
        if not case_article.startswith("---"):
            case_article = f"""---
tags: [case]
created: {TODAY}
related_glossary: []
---

{case_article}"""

    # 最終手段: LLMがどうしてもテンプレートを守らない場合、スクリプトで組み立てる
    missing = [s for s in required_sections if s not in case_article]
    if missing:
        print("  [WARN] LLMがテンプレートに従わないため、スクリプトで構成します...")
        # LLM出力からエラー情報らしき部分を本文として使う
        llm_text = case_article
        # frontmatter を除去して本文だけ取得
        fm_end = llm_text.find("---", 3)
        body = llm_text[fm_end+3:].strip() if fm_end > 0 else llm_text.strip()

        case_article = f"""---
tags: [case]
created: {TODAY}
related_glossary: []
---

# トラブル記録

## 何が起きたか (What Happened)

{context}

## なぜ起きたか (Root Cause)

{body if body else '（LLMによる分析が取得できませんでした。手動で追記してください。）'}

## どう直したか (Solution)

（上記コンテキストを参照。必要に応じて手動で追記してください。）

## 学んだこと (Takeaway)

（手動で追記してください。）

## 関連リファレンス

（関連用語があれば [[用語名]] でリンク）
"""

    # Step 2: ファイル名生成
    print("[2/5] ファイル名を生成中...")
    filename = make_case_filename(context)

    # Step 3: ケース書き込み
    print("[3/5] ケーススタディを書き込み中...")
    write_article(CASES_DIR, filename, case_article)
    case_stem = Path(filename).stem

    # タイトルを記事から抽出
    title_match = re.search(r"^# (.+)$", case_article, re.MULTILINE)
    case_summary = title_match.group(1).strip() if title_match else case_stem

    # Step 4: 用語抽出 & リファレンス生成
    print("[4/5] 用語を抽出してリファレンスを生成中...")
    terms = extract_terms(context)
    new_glossary = []
    for term in terms:
        if glossary_exists(term):
            print(f"  [SKIP] {term} — 既存の記事あり")
            continue
        print(f"  → '{term}' のリファレンスを作成中...")
        try:
            gprompt = f"""「{term}」を解説してください。

今日の日付: {TODAY}
既存の用語（[[リンク]]候補）: {', '.join(existing) if existing else 'なし'}
関連ケース: [[{case_stem}]]

テンプレートに従って Markdown を出力してください。"""

            graw = ask_llm(GLOSSARY_SYSTEM, gprompt)
            gmd_match = re.search(r"```(?:markdown|md)?\s*\n([\s\S]*?)```", graw)
            garticle = gmd_match.group(1).strip() if gmd_match else graw.strip()

            if not garticle.startswith("---"):
                garticle = f"""---
tags: [glossary]
created: {TODAY}
aliases: []
related_cases: ["[[{case_stem}]]"]
---

{garticle}"""

            write_article(GLOSSARY_DIR, f"{term}.md", garticle)
            defn_match = re.search(r"## 意味.*?\n\n(.+?)(?:\n\n|\n##)", garticle, re.DOTALL)
            defn = defn_match.group(1).strip()[:60] if defn_match else term
            new_glossary.append((term, defn))
            existing.append(term)
        except Exception as e:
            print(f"  [WARN] '{term}' の生成に失敗: {e}")

    # Step 5: Index 更新
    print("[5/5] Index.md を更新中...")
    update_index(
        new_cases=[(case_stem, case_summary)],
        new_glossary=new_glossary if new_glossary else None,
    )

    print(f"\n✓ 編纂完了! ケース: {filename}, 用語: {len(new_glossary)}件")


# ── コマンド: scan ───────────────────────────────────────────

def cmd_scan():
    """直近のターミナル履歴をスキャンして、まとめるべき事象があれば編纂する。"""
    print("[1/2] ターミナル履歴を取得中...")
    history = get_recent_terminal_history(80)

    if history.strip() == "(履歴ファイルが見つかりませんでした)":
        print("[ERROR] PowerShell 履歴が見つかりません。")
        sys.exit(1)

    print("[2/2] LLM にエラーや学びの抽出を依頼中...")
    triage_prompt = f"""以下はユーザーの直近のターミナル履歴です。
エラーや注目すべき操作があれば、その内容を要約してください。
特に何もなければ「特筆すべき事象なし」と答えてください。

```
{history}
```"""

    summary = ask_llm(
        "あなたはターミナルログを読んでエラーや学びを発見するアシスタントです。日本語で簡潔に回答してください。",
        triage_prompt,
    )

    if "特筆すべき事象なし" in summary:
        print("\n→ 特にまとめるべき事象は見つかりませんでした。")
        return

    print(f"\n→ 検出された事象:\n{summary}\n")
    confirm = input("この内容を編纂しますか？ (y/N): ").strip().lower()
    if confirm == "y":
        cmd_compile(f"ターミナル履歴から検出:\n{summary}\n\n元の履歴:\n{history}")
    else:
        print("キャンセルしました。")


# ── メイン ───────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Self-Encyclopedia ローカルLLMエージェント",
    )
    sub = parser.add_subparsers(dest="command")

    p_compile = sub.add_parser("compile", help="エラーや学びを編纂する")
    p_compile.add_argument("context", help="エラーの説明やコンテキスト")

    p_glossary = sub.add_parser("glossary", help="用語リファレンスを生成する")
    p_glossary.add_argument("term", help="解説する用語名")

    sub.add_parser("scan", help="ターミナル履歴をスキャンして編纂する")

    args = parser.parse_args()

    if args.command == "compile":
        cmd_compile(args.context)
    elif args.command == "glossary":
        cmd_glossary(args.term)
    elif args.command == "scan":
        cmd_scan()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
