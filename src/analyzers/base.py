"""Base analyzer class."""

from abc import ABC, abstractmethod
from pathlib import Path

from src.analyzers.models import CodeIssue, IssueCategory


class BaseAnalyzer(ABC):
    """Abstract base class for code analyzers."""

    name: str = "base"
    category: IssueCategory = IssueCategory.BEST_PRACTICE

    def __init__(self, config: dict | None = None):
        self.config = config or {}

    @abstractmethod
    def analyze(self, code: str, file_path: str | None = None) -> list[CodeIssue]:
        """Analyze code and return list of issues.

        Args:
            code: Source code to analyze
            file_path: Optional file path for context

        Returns:
            List of CodeIssue objects
        """
        pass

    def analyze_file(self, file_path: str | Path) -> list[CodeIssue]:
        """Analyze a file.

        Args:
            file_path: Path to the file

        Returns:
            List of CodeIssue objects
        """
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        code = path.read_text()
        return self.analyze(code, str(file_path))

    def get_code_context(self, code: str, line: int, context_lines: int = 2) -> str:
        """Get code context around a specific line.

        Args:
            code: Full source code
            line: Line number (1-indexed)
            context_lines: Number of lines before/after

        Returns:
            Code snippet with context
        """
        lines = code.split("\n")
        start = max(0, line - 1 - context_lines)
        end = min(len(lines), line + context_lines)

        snippet_lines = []
        for i in range(start, end):
            prefix = ">>> " if i == line - 1 else "    "
            snippet_lines.append(f"{prefix}{i + 1}: {lines[i]}")

        return "\n".join(snippet_lines)
