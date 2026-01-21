"""Style analyzer for Python code."""

import ast
import re

from src.analyzers.base import BaseAnalyzer
from src.analyzers.models import CodeIssue, Severity, IssueCategory


class StyleAnalyzer(BaseAnalyzer):
    """Analyzer for code style issues (PEP 8)."""

    name = "style"
    category = IssueCategory.STYLE

    def __init__(self, config: dict | None = None):
        super().__init__(config)
        self.max_line_length = self.config.get("max_line_length", 100)

    def analyze(self, code: str, file_path: str | None = None) -> list[CodeIssue]:
        """Analyze code for style issues."""
        issues = []

        lines = code.split("\n")

        issues.extend(self._check_line_length(lines))
        issues.extend(self._check_naming_conventions(code))
        issues.extend(self._check_trailing_whitespace(lines))
        issues.extend(self._check_missing_docstrings(code))
        issues.extend(self._check_import_order(code))

        return issues

    def _check_line_length(self, lines: list[str]) -> list[CodeIssue]:
        """Check for lines exceeding max length."""
        issues = []

        for i, line in enumerate(lines, 1):
            if len(line) > self.max_line_length:
                issues.append(
                    CodeIssue(
                        message=f"Line exceeds {self.max_line_length} characters ({len(line)} chars)",
                        severity=Severity.INFO,
                        category=IssueCategory.STYLE,
                        line=i,
                        suggestion=f"Break line into multiple lines or reduce length",
                        rule_id="STYLE001",
                    )
                )

        return issues

    def _check_naming_conventions(self, code: str) -> list[CodeIssue]:
        """Check naming conventions."""
        issues = []

        try:
            tree = ast.parse(code)
        except SyntaxError:
            return issues

        for node in ast.walk(tree):
            # Check function names (should be snake_case)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if not node.name.startswith("_") and not self._is_snake_case(node.name):
                    if node.name != node.name.lower():
                        issues.append(
                            CodeIssue(
                                message=f"Function '{node.name}' should use snake_case",
                                severity=Severity.WARNING,
                                category=IssueCategory.STYLE,
                                line=node.lineno,
                                code_snippet=self.get_code_context(code, node.lineno),
                                suggestion=f"Rename to '{self._to_snake_case(node.name)}'",
                                rule_id="STYLE002",
                            )
                        )

            # Check class names (should be PascalCase)
            elif isinstance(node, ast.ClassDef):
                if not self._is_pascal_case(node.name):
                    issues.append(
                        CodeIssue(
                            message=f"Class '{node.name}' should use PascalCase",
                            severity=Severity.WARNING,
                            category=IssueCategory.STYLE,
                            line=node.lineno,
                            code_snippet=self.get_code_context(code, node.lineno),
                            suggestion=f"Rename to '{self._to_pascal_case(node.name)}'",
                            rule_id="STYLE003",
                        )
                    )

            # Check constant names (UPPER_CASE at module level)
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        # Check if it's a module-level constant (all caps in the value suggests constant)
                        if isinstance(node.value, ast.Constant):
                            if target.id.isupper() or "_" in target.id:
                                continue  # Already uppercase
                            # Simple heuristic: if name is all lowercase with underscores, it's probably not a constant

        return issues

    def _check_trailing_whitespace(self, lines: list[str]) -> list[CodeIssue]:
        """Check for trailing whitespace."""
        issues = []

        for i, line in enumerate(lines, 1):
            if line.endswith(" ") or line.endswith("\t"):
                issues.append(
                    CodeIssue(
                        message="Trailing whitespace",
                        severity=Severity.INFO,
                        category=IssueCategory.STYLE,
                        line=i,
                        suggestion="Remove trailing whitespace",
                        rule_id="STYLE004",
                    )
                )

        return issues

    def _check_missing_docstrings(self, code: str) -> list[CodeIssue]:
        """Check for missing docstrings in functions and classes."""
        issues = []

        try:
            tree = ast.parse(code)
        except SyntaxError:
            return issues

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                # Skip private/dunder methods
                if node.name.startswith("_"):
                    continue

                has_docstring = (
                    node.body
                    and isinstance(node.body[0], ast.Expr)
                    and isinstance(node.body[0].value, ast.Constant)
                    and isinstance(node.body[0].value.value, str)
                )

                if not has_docstring:
                    node_type = "Class" if isinstance(node, ast.ClassDef) else "Function"
                    issues.append(
                        CodeIssue(
                            message=f"{node_type} '{node.name}' is missing a docstring",
                            severity=Severity.INFO,
                            category=IssueCategory.STYLE,
                            line=node.lineno,
                            code_snippet=self.get_code_context(code, node.lineno),
                            suggestion=f"Add a docstring describing the {node_type.lower()}'s purpose",
                            rule_id="STYLE005",
                        )
                    )

        return issues

    def _check_import_order(self, code: str) -> list[CodeIssue]:
        """Check import statement organization."""
        issues = []

        try:
            tree = ast.parse(code)
        except SyntaxError:
            return issues

        # Collect imports
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append((alias.name, node.lineno, "import"))
            elif isinstance(node, ast.ImportFrom):
                imports.append((node.module or "", node.lineno, "from"))

        # Check if imports are mixed with code
        first_non_import_line = None
        for node in ast.iter_child_nodes(tree):
            if not isinstance(node, (ast.Import, ast.ImportFrom, ast.Expr)):
                first_non_import_line = node.lineno
                break
            elif isinstance(node, ast.Expr):
                # Skip docstrings
                if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                    continue
                first_non_import_line = node.lineno
                break

        if first_non_import_line:
            for name, lineno, _ in imports:
                if lineno > first_non_import_line:
                    issues.append(
                        CodeIssue(
                            message="Import statement found after non-import code",
                            severity=Severity.WARNING,
                            category=IssueCategory.STYLE,
                            line=lineno,
                            code_snippet=self.get_code_context(code, lineno),
                            suggestion="Move all imports to the top of the file",
                            rule_id="STYLE006",
                        )
                    )

        return issues

    def _is_snake_case(self, name: str) -> bool:
        """Check if name is snake_case."""
        return bool(re.match(r"^[a-z][a-z0-9_]*$", name))

    def _is_pascal_case(self, name: str) -> bool:
        """Check if name is PascalCase."""
        return bool(re.match(r"^[A-Z][a-zA-Z0-9]*$", name))

    def _to_snake_case(self, name: str) -> str:
        """Convert name to snake_case."""
        s1 = re.sub("(.)([A-Z][a-z]+)", r"\1_\2", name)
        return re.sub("([a-z0-9])([A-Z])", r"\1_\2", s1).lower()

    def _to_pascal_case(self, name: str) -> str:
        """Convert name to PascalCase."""
        return "".join(word.capitalize() for word in name.split("_"))
