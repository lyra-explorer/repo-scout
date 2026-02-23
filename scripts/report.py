#!/usr/bin/env python3
"""report.py - output/raw/ のJSONを読んでハーネス適性レポートを生成"""

import json
import os
import sys
from pathlib import Path
from datetime import datetime

REPO_ROOT = Path(__file__).parent.parent
RAW_DIR   = REPO_ROOT / "output" / "raw"
OUT_FILE  = REPO_ROOT / "output" / "report.md"


def compute_score(data: dict) -> tuple[int, list[str]]:
    """ハーネス適性スコアを計算。(score, reasons) を返す"""
    score = 0
    reasons = []

    if data.get("has_ci"):
        score += 2
        reasons.append("CI設定あり (+2)")

    if data.get("has_tests"):
        score += 2
        reasons.append("テストあり (+2)")

    if data.get("has_build_file"):
        score += 2
        reasons.append("justfile/Makefile あり (+2)")

    if data.get("has_skill_md"):
        score += 1
        reasons.append("SKILL.md あり (+1)")

    if data.get("has_design"):
        score += 1
        reasons.append("設計書(DESIGN.md/ADR) あり (+1)")

    if data.get("has_todos"):
        score += 1
        reasons.append("未完成タスクあり・育成余地 (+1)")

    return score, reasons


def short_comment(data: dict, score: int) -> str:
    """育成方針の短評を生成"""
    name = data.get("name", "")
    lang = data.get("language") or "不明"
    desc = data.get("description") or ""

    if score >= 7:
        policy = "即戦力。ハーネスに組み込んで継続的に改善可能。"
    elif score >= 5:
        policy = "ほぼ整備済み。CI/テストの充実で完全適性を達成できる。"
    elif score >= 3:
        policy = "基盤あり。justfile追加とテスト整備で大きく伸びる。"
    elif score >= 1:
        policy = "育成初期段階。ファイル構成を整えてからハーネス導入を検討。"
    else:
        policy = "スキャフォールドが必要。ゼロから構築する候補。"

    has_readme = bool(data.get("readme"))
    readme_note = "README有" if has_readme else "README無"

    return f"{lang} / {readme_note} — {policy}"


def generate_report(records: list[dict]) -> str:
    """Markdownレポート文字列を生成"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    # スコアでソート（降順）
    scored = []
    for r in records:
        score, reasons = compute_score(r)
        scored.append((score, reasons, r))
    scored.sort(key=lambda x: x[0], reverse=True)

    lines = [
        "# repo-scout ハーネス適性レポート",
        "",
        f"生成日時: {now}",
        f"対象リポジトリ数: {len(scored)}",
        "",
        "---",
        "",
        "## スコア一覧",
        "",
        "| リポジトリ | スコア | 言語 | CI | テスト | justfile | SKILL.md |",
        "| --- | ---: | --- | :---: | :---: | :---: | :---: |",
    ]

    for score, reasons, r in scored:
        ci    = "✓" if r.get("has_ci")         else "✗"
        test  = "✓" if r.get("has_tests")      else "✗"
        build = "✓" if r.get("has_build_file") else "✗"
        skill = "✓" if r.get("has_skill_md")   else "✗"
        lang  = r.get("language") or "-"
        name  = r.get("full_name", r.get("name", "?"))
        lines.append(f"| {name} | {score} | {lang} | {ci} | {test} | {build} | {skill} |")

    lines += ["", "---", "", "## 詳細評価", ""]

    for rank, (score, reasons, r) in enumerate(scored, 1):
        name  = r.get("full_name", r.get("name", "?"))
        desc  = r.get("description") or "（説明なし）"
        lang  = r.get("language") or "不明"
        updated = r.get("updated_at", "")[:10] if r.get("updated_at") else "-"
        comment = short_comment(r, score)

        lines += [
            f"### {rank}. {name}",
            "",
            f"**スコア: {score}/9**",
            "",
            f"- 説明: {desc}",
            f"- 言語: {lang}",
            f"- 最終更新: {updated}",
            "",
            "**採点内訳:**",
        ]
        if reasons:
            for reason in reasons:
                lines.append(f"  - {reason}")
        else:
            lines.append("  - 該当なし（スコア0）")

        lines += [
            "",
            f"**育成方針:** {comment}",
            "",
        ]

        # justfile の一部を表示
        if r.get("justfile"):
            snippet = r["justfile"][:300].strip()
            lines += [
                "<details><summary>justfile (先頭300文字)</summary>",
                "",
                "```",
                snippet,
                "```",
                "",
                "</details>",
                "",
            ]

        # SKILL.md があれば表示
        if r.get("skill_md"):
            snippet = r["skill_md"][:500].strip()
            lines += [
                "<details><summary>SKILL.md (先頭500文字)</summary>",
                "",
                "```markdown",
                snippet,
                "```",
                "",
                "</details>",
                "",
            ]

        lines.append("---")
        lines.append("")

    return "\n".join(lines)


def main():
    if not RAW_DIR.exists():
        print(f"[report] ERROR: {RAW_DIR} が見つかりません。先に scan を実行してください。")
        sys.exit(1)

    json_files = list(RAW_DIR.glob("*.json"))
    if not json_files:
        print(f"[report] ERROR: {RAW_DIR} にJSONファイルがありません。")
        sys.exit(1)

    records = []
    for jf in sorted(json_files):
        try:
            with open(jf, encoding="utf-8") as f:
                records.append(json.load(f))
        except Exception as e:
            print(f"[report] WARNING: {jf} の読み込み失敗: {e}")

    print(f"[report] {len(records)} 件のリポジトリデータを読み込みました")

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    report = generate_report(records)
    OUT_FILE.write_text(report, encoding="utf-8")

    print(f"[report] レポートを出力しました: {OUT_FILE}")


if __name__ == "__main__":
    main()
