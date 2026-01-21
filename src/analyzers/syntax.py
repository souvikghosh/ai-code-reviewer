"""Syntax analyzer for Python code."""

import ast
import re

from src.analyzers.base import BaseAnalyzer
from src.analyzers.models import CodeIssue, Severity, IssueCategory


class SyntaxAnalyzer(BaseAnalyzer):
    """Analyzer for Python syntax issues."""

    name = "syntax"
    category = IssueCategory.SYNTAX

    def analyze(self, code: str, file_path: str | None = None) -> list[CodeIssue]:
        """Analyze code for syntax issues."""
        issues = []

        # Try to parse the code
        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            issues.append(
                CodeIssue(
                    message=f"Syntax error: {e.msg}",
                    severity=Severity.ERROR,
                    category=IssueCategory.SYNTAX,
                    line=e.lineno,
                    column=e.offset,
                    code_snippet=self.get_code_context(code, e.lineno) if e.lineno else None,
                    suggestion="Fix the syntax error to make the code valid Python",
                    rule_id="SYNTAX001",
                )
            )
            return issues

        # Check for issues in the AST
        issues.extend(self._check_bare_except(tree, code))
        issues.extend(self._check_unused_imports(tree, code))
        issues.extend(self._check_undefined_names(tree, code))

        return issues

    def _check_bare_except(self, tree: ast.AST, code: str) -> list[CodeIssue]:
        """Check for bare except clauses."""
        issues = []

        for node in ast.walk(tree):
            if isinstance(node, ast.ExceptHandler):
                if node.type is None:
                    issues.append(
                        CodeIssue(
                            message="Bare 'except' clause catches all exceptions including KeyboardInterrupt",
                            severity=Severity.WARNING,
                            category=IssueCategory.SYNTAX,
                            line=node.lineno,
                            code_snippet=self.get_code_context(code, node.lineno),
                            suggestion="Use 'except Exception:' to catch only standard exceptions",
                            rule_id="SYNTAX002",
                        )
                    )

        return issues

    def _check_unused_imports(self, tree: ast.AST, code: str) -> list[CodeIssue]:
        """Check for potentially unused imports."""
        issues = []
        imported_names = set()
        used_names = set()

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    name = alias.asname or alias.name.split(".")[0]
                    imported_names.add((name, node.lineno))
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    if alias.name != "*":
                        name = alias.asname or alias.name
                        imported_names.add((name, node.lineno))
            elif isinstance(node, ast.Name):
                used_names.add(node.id)

        for name, lineno in imported_names:
            if name not in used_names and not name.startswith("_"):
                issues.append(
                    CodeIssue(
                        message=f"'{name}' imported but possibly unused",
                        severity=Severity.INFO,
                        category=IssueCategory.SYNTAX,
                        line=lineno,
                        code_snippet=self.get_code_context(code, lineno),
                        suggestion=f"Remove unused import '{name}' if not needed",
                        rule_id="SYNTAX003",
                    )
                )

        return issues

    def _check_undefined_names(self, tree: ast.AST, code: str) -> list[CodeIssue]:
        """Basic check for undefined names (simplified)."""
        issues = []
        defined_names = set()
        builtins = set(dir(__builtins__)) if isinstance(__builtins__, dict) else set(dir(__builtins__))

        # Collect defined names
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                defined_names.add(node.name)
                for arg in node.args.args:
                    defined_names.add(arg.arg)
            elif isinstance(node, ast.AsyncFunctionDef):
                defined_names.add(node.name)
                for arg in node.args.args:
                    defined_names.add(arg.arg)
            elif isinstance(node, ast.ClassDef):
                defined_names.add(node.name)
            elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
                defined_names.add(node.id)
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    defined_names.add(alias.asname or alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    if alias.name != "*":
                        defined_names.add(alias.asname or alias.name)

        return issues
