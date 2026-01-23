"""Tests for code reviewer agent."""

import pytest
import tempfile
from pathlib import Path

from src.agents.reviewer import CodeReviewer
from src.analyzers.models import Severity


class TestCodeReviewer:
    """Tests for CodeReviewer."""

    def test_init_default_analyzers(self):
        """Test default analyzers are loaded."""
        reviewer = CodeReviewer()
        assert len(reviewer.analyzers) == 4

    def test_init_specific_analyzers(self):
        """Test specific analyzers are loaded."""
        reviewer = CodeReviewer(analyzers=["syntax", "security"])
        assert len(reviewer.analyzers) == 2

    def test_list_analyzers(self):
        """Test listing available analyzers."""
        analyzers = CodeReviewer.list_analyzers()
        assert "syntax" in analyzers
        assert "security" in analyzers
        assert "style" in analyzers
        assert "complexity" in analyzers

    def test_review_code(self):
        """Test reviewing code string."""
        code = """
def myFunction():
    eval(user_input)
"""
        reviewer = CodeReviewer()
        result = reviewer.review_code(code)

        assert result.file_path == "<string>"
        assert result.issue_count > 0

    def test_review_code_clean(self):
        """Test reviewing clean code."""
        code = '''
def hello():
    """Say hello."""
    return "Hello, World!"
'''
        reviewer = CodeReviewer(analyzers=["syntax"])
        result = reviewer.review_code(code)

        # Should have minimal issues with only syntax analyzer
        errors = result.issues_by_severity(Severity.ERROR)
        assert len(errors) == 0

    def test_review_file(self):
        """Test reviewing a file."""
        code = """
def test():
    pass
"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write(code)
            f.flush()

            reviewer = CodeReviewer()
            result = reviewer.review_file(f.name)

            assert result.file_path == f.name
            assert "metrics" in result.__dict__

        # Cleanup
        Path(f.name).unlink()

    def test_review_file_not_found(self):
        """Test reviewing non-existent file."""
        reviewer = CodeReviewer()
        with pytest.raises(FileNotFoundError):
            reviewer.review_file("nonexistent.py")

    def test_review_non_python_file(self):
        """Test reviewing non-Python file."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            f.write("Hello")
            f.flush()

            reviewer = CodeReviewer()
            with pytest.raises(ValueError):
                reviewer.review_file(f.name)

        Path(f.name).unlink()

    def test_review_directory(self):
        """Test reviewing a directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create test files
            (Path(tmpdir) / "a.py").write_text("x = 1")
            (Path(tmpdir) / "b.py").write_text("y = 2")

            reviewer = CodeReviewer()
            result = reviewer.review_directory(tmpdir)

            assert len(result.files) == 2

    def test_review_directory_recursive(self):
        """Test reviewing directory recursively."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create nested structure
            subdir = Path(tmpdir) / "sub"
            subdir.mkdir()
            (Path(tmpdir) / "a.py").write_text("x = 1")
            (subdir / "b.py").write_text("y = 2")

            reviewer = CodeReviewer()
            result = reviewer.review_directory(tmpdir, recursive=True)

            assert len(result.files) == 2

    def test_review_directory_not_found(self):
        """Test reviewing non-existent directory."""
        reviewer = CodeReviewer()
        with pytest.raises(FileNotFoundError):
            reviewer.review_directory("nonexistent_dir")

    def test_metrics_calculation(self):
        """Test metrics are calculated."""
        code = """
# Comment
def test():
    pass

x = 1
"""
        reviewer = CodeReviewer()
        result = reviewer.review_code(code)

        assert "total_lines" in result.metrics
        assert "code_lines" in result.metrics
        assert result.metrics["total_lines"] > 0

    def test_summary_generation(self):
        """Test summary is generated."""
        code = """
def test():
    eval(input())
"""
        reviewer = CodeReviewer()
        result = reviewer.review_code(code)

        assert result.summary != ""


class TestReviewerIntegration:
    """Integration tests for full review workflow."""

    def test_full_review(self):
        """Test complete review workflow."""
        code = '''
import os
import unused_module

PASSWORD = "secret123"

def BadlyNamedFunction(x, y, z, a, b, c):
    """Do something."""
    if x:
        if y:
            if z:
                if a:
                    eval(b)
    return x

class lowercase_class:
    pass
'''
        reviewer = CodeReviewer()
        result = reviewer.review_code(code)

        # Should find various issues
        assert result.issue_count > 5

        # Should have security issues (eval, password)
        security_issues = [i for i in result.issues if i.category.value == "security"]
        assert len(security_issues) >= 2

        # Should have style issues (naming)
        style_issues = [i for i in result.issues if i.category.value == "style"]
        assert len(style_issues) >= 1
