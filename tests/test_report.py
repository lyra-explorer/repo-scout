"""test_report.py - report.py の単体テスト"""

import sys
import os
import pytest

# プロジェクトルートをパスに追加
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))

from report import compute_score, short_comment, generate_report


# --- compute_score テスト ---

class TestComputeScore:
    def test_empty_repo_scores_zero(self):
        score, reasons = compute_score({})
        assert score == 0
        assert reasons == []

    def test_ci_adds_2(self):
        score, _ = compute_score({"has_ci": True})
        assert score == 2

    def test_tests_adds_2(self):
        score, _ = compute_score({"has_tests": True})
        assert score == 2

    def test_build_file_adds_2(self):
        score, _ = compute_score({"has_build_file": True})
        assert score == 2

    def test_skill_md_adds_1(self):
        score, _ = compute_score({"has_skill_md": True})
        assert score == 1

    def test_design_adds_1(self):
        score, _ = compute_score({"has_design": True})
        assert score == 1

    def test_todos_adds_1(self):
        score, _ = compute_score({"has_todos": True})
        assert score == 1

    def test_max_score_is_9(self):
        full = {
            "has_ci": True,
            "has_tests": True,
            "has_build_file": True,
            "has_skill_md": True,
            "has_design": True,
            "has_todos": True,
        }
        score, reasons = compute_score(full)
        assert score == 9
        assert len(reasons) == 6

    def test_reasons_contain_labels(self):
        _, reasons = compute_score({"has_ci": True, "has_tests": True})
        assert any("CI" in r for r in reasons)
        assert any("テスト" in r for r in reasons)


# --- short_comment テスト ---

class TestShortComment:
    def test_high_score_instant_adoption(self):
        comment = short_comment({"language": "Python"}, 8)
        assert "即戦力" in comment

    def test_zero_score_scaffold_needed(self):
        comment = short_comment({"language": "Shell"}, 0)
        assert "スキャフォールド" in comment

    def test_language_in_comment(self):
        comment = short_comment({"language": "Go"}, 3)
        assert "Go" in comment

    def test_no_readme_noted(self):
        comment = short_comment({"language": "Rust", "readme": ""}, 2)
        assert "README無" in comment

    def test_has_readme_noted(self):
        comment = short_comment({"language": "Rust", "readme": "# Hello"}, 2)
        assert "README有" in comment


# --- generate_report テスト ---

class TestGenerateReport:
    def _make_repo(self, name, **flags):
        base = {
            "name": name,
            "full_name": f"lyra-explorer/{name}",
            "description": f"{name} の説明",
            "language": "Python",
            "updated_at": "2025-01-01T00:00:00Z",
            "stars": 0,
            "has_ci": False,
            "has_tests": False,
            "has_build_file": False,
            "has_skill_md": False,
            "has_design": False,
            "has_todos": False,
            "readme": "",
            "skill_md": "",
            "justfile": "",
            "file_tree": [],
        }
        base.update(flags)
        return base

    def test_report_contains_title(self):
        report = generate_report([self._make_repo("test-repo")])
        assert "ハーネス適性レポート" in report

    def test_report_contains_repo_name(self):
        report = generate_report([self._make_repo("my-project")])
        assert "my-project" in report

    def test_high_score_repo_ranked_first(self):
        low  = self._make_repo("low-score")
        high = self._make_repo("high-score",
                               has_ci=True, has_tests=True, has_build_file=True)
        report = generate_report([low, high])
        assert report.index("high-score") < report.index("low-score")

    def test_score_table_present(self):
        report = generate_report([self._make_repo("repo-a")])
        assert "スコア一覧" in report
        assert "| --- |" in report

    def test_multiple_repos(self):
        repos = [self._make_repo(f"repo-{i}") for i in range(5)]
        report = generate_report(repos)
        assert "対象リポジトリ数: 5" in report

    def test_justfile_snippet_shown(self):
        repo = self._make_repo("with-justfile", justfile="default: test\ntest:\n    pytest")
        report = generate_report([repo])
        assert "justfile" in report

    def test_skill_md_snippet_shown(self):
        repo = self._make_repo("with-skill", has_skill_md=True,
                               skill_md="# My Skill\nDoes things")
        report = generate_report([repo])
        assert "SKILL.md" in report
