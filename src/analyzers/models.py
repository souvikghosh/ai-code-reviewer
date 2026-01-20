"""Data models for code analysis."""

from enum import Enum
from dataclasses import dataclass, field
from typing import Any


class Severity(str, Enum):
    """Issue severity levels."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class IssueCategory(str, Enum):
    """Issue category."""

    SYNTAX = "syntax"
    SECURITY = "security"
    STYLE = "style"
    COMPLEXITY = "complexity"
    BEST_PRACTICE = "best_practice"


@dataclass
class CodeIssue:
    """Represents a code issue found during analysis."""

    message: str
    severity: Severity
    category: IssueCategory
    line: int | None = None
    column: int | None = None
    end_line: int | None = None
    end_column: int | None = None
    code_snippet: str | None = None
    suggestion: str | None = None
    rule_id: str | None = None

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "message": self.message,
            "severity": self.severity.value,
            "category": self.category.value,
            "line": self.line,
            "column": self.column,
            "code_snippet": self.code_snippet,
            "suggestion": self.suggestion,
            "rule_id": self.rule_id,
        }


@dataclass
class FileAnalysis:
    """Analysis results for a single file."""

    file_path: str
    issues: list[CodeIssue] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)
    summary: str = ""

    @property
    def issue_count(self) -> int:
        """Total number of issues."""
        return len(self.issues)

    @property
    def error_count(self) -> int:
        """Number of errors."""
        return sum(1 for i in self.issues if i.severity == Severity.ERROR)

    @property
    def warning_count(self) -> int:
        """Number of warnings."""
        return sum(1 for i in self.issues if i.severity == Severity.WARNING)

    def issues_by_severity(self, severity: Severity) -> list[CodeIssue]:
        """Get issues by severity."""
        return [i for i in self.issues if i.severity == severity]

    def issues_by_category(self, category: IssueCategory) -> list[CodeIssue]:
        """Get issues by category."""
        return [i for i in self.issues if i.category == category]

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "file_path": self.file_path,
            "issues": [i.to_dict() for i in self.issues],
            "metrics": self.metrics,
            "summary": self.summary,
            "issue_count": self.issue_count,
            "error_count": self.error_count,
            "warning_count": self.warning_count,
        }


@dataclass
class ReviewResult:
    """Complete review results for one or more files."""

    files: list[FileAnalysis] = field(default_factory=list)
    overall_summary: str = ""

    @property
    def total_issues(self) -> int:
        """Total issues across all files."""
        return sum(f.issue_count for f in self.files)

    @property
    def total_errors(self) -> int:
        """Total errors across all files."""
        return sum(f.error_count for f in self.files)

    @property
    def total_warnings(self) -> int:
        """Total warnings across all files."""
        return sum(f.warning_count for f in self.files)

    @property
    def all_issues(self) -> list[CodeIssue]:
        """All issues from all files."""
        issues = []
        for f in self.files:
            issues.extend(f.issues)
        return issues

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "files": [f.to_dict() for f in self.files],
            "overall_summary": self.overall_summary,
            "total_issues": self.total_issues,
            "total_errors": self.total_errors,
            "total_warnings": self.total_warnings,
        }
