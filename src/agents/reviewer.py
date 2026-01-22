"""Code reviewer agent that orchestrates analyzers."""

from pathlib import Path
from typing import Type

from src.analyzers.base import BaseAnalyzer
from src.analyzers.models import (
    FileAnalysis,
    ReviewResult,
    CodeIssue,
    Severity,
)
from src.analyzers.syntax import SyntaxAnalyzer
from src.analyzers.security import SecurityAnalyzer
from src.analyzers.style import StyleAnalyzer
from src.analyzers.complexity import ComplexityAnalyzer


class CodeReviewer:
    """Agentic code reviewer that coordinates multiple analyzers."""

    # Available analyzers
    ANALYZERS: dict[str, Type[BaseAnalyzer]] = {
        "syntax": SyntaxAnalyzer,
        "security": SecurityAnalyzer,
        "style": StyleAnalyzer,
        "complexity": ComplexityAnalyzer,
    }

    def __init__(
        self,
        analyzers: list[str] | None = None,
        config: dict | None = None,
    ):
        """Initialize the code reviewer.

        Args:
            analyzers: List of analyzer names to use. If None, uses all.
            config: Configuration dict passed to analyzers.
        """
        self.config = config or {}

        # Initialize requested analyzers
        analyzer_names = analyzers or list(self.ANALYZERS.keys())
        self.analyzers: list[BaseAnalyzer] = []

        for name in analyzer_names:
            if name in self.ANALYZERS:
                analyzer_class = self.ANALYZERS[name]
                self.analyzers.append(analyzer_class(self.config))

    def review_code(self, code: str, file_path: str = "<string>") -> FileAnalysis:
        """Review a code string.

        Args:
            code: Source code to review
            file_path: Optional file path for context

        Returns:
            FileAnalysis with issues and metrics
        """
        all_issues: list[CodeIssue] = []

        for analyzer in self.analyzers:
            issues = analyzer.analyze(code, file_path)
            all_issues.extend(issues)

        # Sort issues by severity (most severe first) and line number
        severity_order = {
            Severity.CRITICAL: 0,
            Severity.ERROR: 1,
            Severity.WARNING: 2,
            Severity.INFO: 3,
        }
        all_issues.sort(key=lambda i: (severity_order[i.severity], i.line or 0))

        # Calculate metrics
        metrics = self._calculate_metrics(code, all_issues)

        # Generate summary
        summary = self._generate_summary(all_issues)

        return FileAnalysis(
            file_path=file_path,
            issues=all_issues,
            metrics=metrics,
            summary=summary,
        )

    def review_file(self, file_path: str | Path) -> FileAnalysis:
        """Review a single file.

        Args:
            file_path: Path to the file

        Returns:
            FileAnalysis with issues and metrics
        """
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        if not path.suffix == ".py":
            raise ValueError(f"Only Python files are supported: {file_path}")

        code = path.read_text()
        return self.review_code(code, str(file_path))

    def review_directory(
        self,
        directory: str | Path,
        recursive: bool = True,
        pattern: str = "*.py",
    ) -> ReviewResult:
        """Review all Python files in a directory.

        Args:
            directory: Path to directory
            recursive: Whether to search recursively
            pattern: Glob pattern for files

        Returns:
            ReviewResult with all file analyses
        """
        path = Path(directory)
        if not path.exists():
            raise FileNotFoundError(f"Directory not found: {directory}")

        if not path.is_dir():
            raise ValueError(f"Not a directory: {directory}")

        # Find all Python files
        if recursive:
            files = list(path.rglob(pattern))
        else:
            files = list(path.glob(pattern))

        # Exclude common directories
        exclude_dirs = {"venv", ".venv", "__pycache__", ".git", "node_modules", ".tox"}
        files = [
            f for f in files
            if not any(ex in f.parts for ex in exclude_dirs)
        ]

        # Review each file
        file_analyses = []
        for file_path in files:
            try:
                analysis = self.review_file(file_path)
                file_analyses.append(analysis)
            except Exception as e:
                # Create error analysis
                file_analyses.append(
                    FileAnalysis(
                        file_path=str(file_path),
                        issues=[
                            CodeIssue(
                                message=f"Failed to analyze file: {str(e)}",
                                severity=Severity.ERROR,
                                category=self.analyzers[0].category if self.analyzers else None,
                            )
                        ],
                    )
                )

        # Generate overall summary
        overall_summary = self._generate_overall_summary(file_analyses)

        return ReviewResult(
            files=file_analyses,
            overall_summary=overall_summary,
        )

    def _calculate_metrics(self, code: str, issues: list[CodeIssue]) -> dict:
        """Calculate code metrics."""
        lines = code.split("\n")
        code_lines = [l for l in lines if l.strip() and not l.strip().startswith("#")]

        return {
            "total_lines": len(lines),
            "code_lines": len(code_lines),
            "blank_lines": len([l for l in lines if not l.strip()]),
            "comment_lines": len([l for l in lines if l.strip().startswith("#")]),
            "total_issues": len(issues),
            "critical_count": sum(1 for i in issues if i.severity == Severity.CRITICAL),
            "error_count": sum(1 for i in issues if i.severity == Severity.ERROR),
            "warning_count": sum(1 for i in issues if i.severity == Severity.WARNING),
            "info_count": sum(1 for i in issues if i.severity == Severity.INFO),
        }

    def _generate_summary(self, issues: list[CodeIssue]) -> str:
        """Generate a summary of the review."""
        if not issues:
            return "No issues found. Code looks good!"

        critical = sum(1 for i in issues if i.severity == Severity.CRITICAL)
        errors = sum(1 for i in issues if i.severity == Severity.ERROR)
        warnings = sum(1 for i in issues if i.severity == Severity.WARNING)
        info = sum(1 for i in issues if i.severity == Severity.INFO)

        parts = []
        if critical:
            parts.append(f"{critical} critical")
        if errors:
            parts.append(f"{errors} error(s)")
        if warnings:
            parts.append(f"{warnings} warning(s)")
        if info:
            parts.append(f"{info} info")

        return f"Found {len(issues)} issue(s): {', '.join(parts)}"

    def _generate_overall_summary(self, analyses: list[FileAnalysis]) -> str:
        """Generate overall summary for multiple files."""
        total_issues = sum(a.issue_count for a in analyses)
        files_with_issues = sum(1 for a in analyses if a.issue_count > 0)

        if total_issues == 0:
            return f"Reviewed {len(analyses)} file(s). No issues found!"

        return (
            f"Reviewed {len(analyses)} file(s). "
            f"Found {total_issues} total issue(s) in {files_with_issues} file(s)."
        )

    @classmethod
    def list_analyzers(cls) -> list[str]:
        """List available analyzer names."""
        return list(cls.ANALYZERS.keys())
