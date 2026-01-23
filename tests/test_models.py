"""Tests for data models."""

import pytest

from src.analyzers.models import (
    CodeIssue,
    FileAnalysis,
    ReviewResult,
    Severity,
    IssueCategory,
)


class TestCodeIssue:
    """Tests for CodeIssue model."""

    def test_create_issue(self):
        """Test creating a code issue."""
        issue = CodeIssue(
            message="Test message",
            severity=Severity.ERROR,
            category=IssueCategory.SYNTAX,
            line=10,
        )
        assert issue.message == "Test message"
        assert issue.severity == Severity.ERROR
        assert issue.line == 10

    def test_to_dict(self):
        """Test serialization."""
        issue = CodeIssue(
            message="Test",
            severity=Severity.WARNING,
            category=IssueCategory.STYLE,
            line=5,
            suggestion="Fix it",
        )
        d = issue.to_dict()
        assert d["message"] == "Test"
        assert d["severity"] == "warning"
        assert d["category"] == "style"
        assert d["suggestion"] == "Fix it"


class TestFileAnalysis:
    """Tests for FileAnalysis model."""

    def test_empty_analysis(self):
        """Test analysis with no issues."""
        analysis = FileAnalysis(file_path="test.py")
        assert analysis.issue_count == 0
        assert analysis.error_count == 0

    def test_with_issues(self):
        """Test analysis with issues."""
        issues = [
            CodeIssue("Error 1", Severity.ERROR, IssueCategory.SYNTAX),
            CodeIssue("Error 2", Severity.ERROR, IssueCategory.SECURITY),
            CodeIssue("Warning 1", Severity.WARNING, IssueCategory.STYLE),
        ]
        analysis = FileAnalysis(file_path="test.py", issues=issues)

        assert analysis.issue_count == 3
        assert analysis.error_count == 2
        assert analysis.warning_count == 1

    def test_issues_by_severity(self):
        """Test filtering by severity."""
        issues = [
            CodeIssue("Error", Severity.ERROR, IssueCategory.SYNTAX),
            CodeIssue("Warning", Severity.WARNING, IssueCategory.STYLE),
        ]
        analysis = FileAnalysis(file_path="test.py", issues=issues)

        errors = analysis.issues_by_severity(Severity.ERROR)
        assert len(errors) == 1
        assert errors[0].message == "Error"

    def test_issues_by_category(self):
        """Test filtering by category."""
        issues = [
            CodeIssue("Security issue", Severity.ERROR, IssueCategory.SECURITY),
            CodeIssue("Style issue", Severity.WARNING, IssueCategory.STYLE),
        ]
        analysis = FileAnalysis(file_path="test.py", issues=issues)

        security = analysis.issues_by_category(IssueCategory.SECURITY)
        assert len(security) == 1

    def test_to_dict(self):
        """Test serialization."""
        analysis = FileAnalysis(
            file_path="test.py",
            issues=[CodeIssue("Test", Severity.INFO, IssueCategory.STYLE)],
            summary="1 issue found",
        )
        d = analysis.to_dict()
        assert d["file_path"] == "test.py"
        assert len(d["issues"]) == 1
        assert d["issue_count"] == 1


class TestReviewResult:
    """Tests for ReviewResult model."""

    def test_empty_result(self):
        """Test empty review result."""
        result = ReviewResult()
        assert result.total_issues == 0
        assert result.total_errors == 0

    def test_with_files(self):
        """Test result with multiple files."""
        file1 = FileAnalysis(
            file_path="a.py",
            issues=[CodeIssue("E1", Severity.ERROR, IssueCategory.SYNTAX)],
        )
        file2 = FileAnalysis(
            file_path="b.py",
            issues=[
                CodeIssue("E2", Severity.ERROR, IssueCategory.SYNTAX),
                CodeIssue("W1", Severity.WARNING, IssueCategory.STYLE),
            ],
        )
        result = ReviewResult(files=[file1, file2])

        assert result.total_issues == 3
        assert result.total_errors == 2
        assert result.total_warnings == 1

    def test_all_issues(self):
        """Test getting all issues from all files."""
        file1 = FileAnalysis(
            file_path="a.py",
            issues=[CodeIssue("E1", Severity.ERROR, IssueCategory.SYNTAX)],
        )
        file2 = FileAnalysis(
            file_path="b.py",
            issues=[CodeIssue("E2", Severity.ERROR, IssueCategory.SYNTAX)],
        )
        result = ReviewResult(files=[file1, file2])

        all_issues = result.all_issues
        assert len(all_issues) == 2
