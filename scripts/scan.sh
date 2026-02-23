#!/usr/bin/env bash
# scan.sh - gh repo list → 各READMEとSKILL.md取得してJSON保存
# Usage: scan.sh [config_path]

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
CONFIG="${1:-${REPO_ROOT}/config/targets.yaml}"
OUTPUT_DIR="${REPO_ROOT}/output/raw"
FETCH="${SCRIPT_DIR}/fetch_file.sh"

mkdir -p "$OUTPUT_DIR"

# targets.yamlからアカウント一覧を読む
ACCOUNTS=$(python3 -c "
import yaml, sys
with open('${CONFIG}') as f:
    cfg = yaml.safe_load(f)
for a in cfg.get('accounts', []):
    print(a)
")

echo "[scan] 対象アカウント: $ACCOUNTS"

for ACCOUNT in $ACCOUNTS; do
    echo "[scan] ${ACCOUNT} のリポジトリを取得中..."

    REPO_NAMES=$(gh repo list "$ACCOUNT" --json name --limit 100 --jq '.[].name' 2>/dev/null) || {
        echo "[scan] WARNING: ${ACCOUNT} のリポジトリ取得失敗"
        continue
    }

    for REPO_NAME in $REPO_NAMES; do
        FULL_NAME="${ACCOUNT}/${REPO_NAME}"
        OUTPUT_FILE="${OUTPUT_DIR}/${ACCOUNT}_${REPO_NAME}.json"
        TMP_DIR=$(mktemp -d)

        echo "[scan]   -> ${FULL_NAME} を処理中..."

        # リポジトリ基本情報
        gh api "repos/${FULL_NAME}" > "${TMP_DIR}/repo_info.json" 2>/dev/null || {
            echo "[scan]   WARNING: ${FULL_NAME} の情報取得失敗"
            rm -rf "$TMP_DIR"
            continue
        }

        # ファイルツリー取得
        gh api "repos/${FULL_NAME}/git/trees/HEAD?recursive=1" \
            --jq '[.tree[] | select(.type=="blob") | .path]' \
            > "${TMP_DIR}/tree.json" 2>/dev/null || echo "[]" > "${TMP_DIR}/tree.json"

        # 主要ファイルの内容を取得
        "$FETCH" "$FULL_NAME" "README.md"  > "${TMP_DIR}/readme.txt"  2>/dev/null || true
        "$FETCH" "$FULL_NAME" "SKILL.md"   > "${TMP_DIR}/skill_md.txt" 2>/dev/null || true
        "$FETCH" "$FULL_NAME" "justfile"   > "${TMP_DIR}/justfile.txt" 2>/dev/null || true

        # Pythonでデータを統合してJSON出力
        python3 - "${TMP_DIR}" "${OUTPUT_FILE}" << 'PYEOF'
import json, sys, os

tmp = sys.argv[1]
out = sys.argv[2]

with open(f"{tmp}/repo_info.json") as f:
    info = json.load(f)

with open(f"{tmp}/tree.json") as f:
    try:
        tree = json.load(f)
    except:
        tree = []

def read_file(path):
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            return f.read().strip()
    except:
        return ""

readme    = read_file(f"{tmp}/readme.txt")
skill_md  = read_file(f"{tmp}/skill_md.txt")
justfile  = read_file(f"{tmp}/justfile.txt")

tree_lower = [f.lower() for f in tree]

def has_pattern(patterns):
    return any(any(p.lower() in f for p in patterns) for f in tree_lower)

has_ci       = has_pattern(['.github/workflows', '.circleci', '.travis.yml', 'jenkinsfile'])
has_tests    = has_pattern(['test', 'spec', '__test__', '.test.', '_test.'])
has_build    = any(f in ['justfile', 'makefile', 'gnumakefile'] for f in tree_lower)
has_skill_md = bool(skill_md)
has_design   = has_pattern(['design.md', 'adr/', 'docs/adr'])

# TODO/FIXMEで未完成タスク判定
combined_text = (readme + skill_md + justfile).lower()
has_todos = any(kw in combined_text for kw in ['todo', 'fixme', 'wip', '[ ]', 'tbd'])

data = {
    'name': info.get('name', ''),
    'full_name': info.get('full_name', ''),
    'description': info.get('description') or '',
    'updated_at': info.get('updated_at', ''),
    'language': info.get('language') or '',
    'stars': info.get('stargazers_count', 0),
    'has_ci': has_ci,
    'has_tests': has_tests,
    'has_build_file': has_build,
    'has_skill_md': has_skill_md,
    'has_design': has_design,
    'has_todos': has_todos,
    'readme': readme,
    'skill_md': skill_md,
    'justfile': justfile,
    'file_tree': tree,
}

with open(out, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print(f"  saved: {out}")
PYEOF

        rm -rf "$TMP_DIR"
    done
done

echo "[scan] 完了。${OUTPUT_DIR} を確認してください。"
