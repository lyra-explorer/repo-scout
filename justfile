# repo-scout justfile
# just-testパターン踏襲: scan / report / all / test / clean

# デフォルト: scan → report を順番に実行
default: all

# scan → report を順番に実行
all: scan report

# リポジトリをスキャンして output/raw/ にJSON保存
scan:
    @echo "=== [scan] スキャン開始 ==="
    bash scripts/scan.sh
    @echo "=== [scan] 完了 ==="

# output/raw/ のJSONからMarkdownレポートを生成
report:
    @echo "=== [report] レポート生成 ==="
    python3 scripts/report.py
    @echo "=== [report] 完了 ==="

# テスト実行（pytest）
test:
    @echo "=== [test] 単体テスト ==="
    pytest tests/ -v

# output/ 以下を削除（.gitkeep は残す）
clean:
    @echo "=== [clean] output/ をクリア ==="
    find output/ -mindepth 1 ! -name '.gitkeep' -delete
    @echo "=== [clean] 完了 ==="
