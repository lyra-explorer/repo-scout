#!/usr/bin/env bash
# fetch_file.sh - gh api でファイル1件をbase64デコードして出力
# Usage: fetch_file.sh <owner/repo> <file_path>

set -euo pipefail

REPO="$1"
FILE_PATH="$2"

content=$(gh api "repos/${REPO}/contents/${FILE_PATH}" --jq '.content' 2>/dev/null) || {
    echo ""
    exit 0
}

if [ -z "$content" ] || [ "$content" = "null" ]; then
    echo ""
    exit 0
fi

echo "$content" | base64 -d
