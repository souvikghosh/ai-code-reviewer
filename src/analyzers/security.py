"""Security analyzer for Python code."""

import ast
import re

from src.analyzers.base import BaseAnalyzer
from src.analyzers.models import CodeIssue, Severity, IssueCategory


class SecurityAnalyzer(BaseAnalyzer):
    """Analyzer for security vulnerabilities."""

    name = "security"
    category = IssueCategory.SECURITY

    # Dangerous function calls
    DANGEROUS_FUNCTIONS = {
        "eval": "Arbitrary code execution",
        "exec": "Arbitrary code execution",
        "compile": "Potential code injection",
        "__import__": "Dynamic import can be dangerous",
    }

    # Patterns for hardcoded secrets
    SECRET_PATTERNS = [
        (r'password\s*=\s*["\'][^"\']+["\']', "Hardcoded password"),
        (r'api_key\s*=\s*["\'][^"\']+["\']', "Hardcoded API key"),
        (r'secret\s*=\s*["\'][^"\']+["\']', "Hardcoded secret"),
        (r'token\s*=\s*["\'][A-Za-z0-9_-]+["\']', "Hardcoded token"),
    ]

    def analyze(self, code: str, file_path: str | None = None) -> list[CodeIssue]:
        """Analyze code for security issues."""
        issues = []

        try:
            tree = ast.parse(code)
        except SyntaxError:
            return issues

        issues.extend(self._check_dangerous_functions(tree, code))
        issues.extend(self._check_sql_injection(tree, code))
        issues.extend(self._check_hardcoded_secrets(code))
        issues.extend(self._check_insecure_random(tree, code))
        issues.extend(self._check_shell_injection(tree, code))

        return issues

    def _check_dangerous_functions(self, tree: ast.AST, code: str) -> list[CodeIssue]:
        """Check for dangerous function calls."""
        issues = []

        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                func_name = None
                if isinstance(node.func, ast.Name):
                    func_name = node.func.id
                elif isinstance(node.func, ast.Attribute):
                    func_name = node.func.attr

                if func_name in self.DANGEROUS_FUNCTIONS:
                    issues.append(
                        CodeIssue(
                            message=f"Dangerous function '{func_name}': {self.DANGEROUS_FUNCTIONS[func_name]}",
                            severity=Severity.ERROR,
                            category=IssueCategory.SECURITY,
                            line=node.lineno,
                            code_snippet=self.get_code_context(code, node.lineno),
                            suggestion=f"Avoid using '{func_name}' with untrusted input",
                            rule_id="SEC001",
                        )
                    )

        return issues

    def _check_sql_injection(self, tree: ast.AST, code: str) -> list[CodeIssue]:
        """Check for potential SQL injection."""
        issues = []

        for node in ast.walk(tree):
            # Look for string formatting in SQL-like contexts
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mod):
                if isinstance(node.left, ast.Constant) and isinstance(node.left.value, str):
                    if any(kw in node.left.value.upper() for kw in ["SELECT", "INSERT", "UPDATE", "DELETE", "DROP"]):
                        issues.append(
                            CodeIssue(
                                message="Potential SQL injection: String formatting in SQL query",
                                severity=Severity.CRITICAL,
                                category=IssueCategory.SECURITY,
                                line=node.lineno,
                                code_snippet=self.get_code_context(code, node.lineno),
                                suggestion="Use parameterized queries instead of string formatting",
                                rule_id="SEC002",
                            )
                        )

            # Check for f-strings with SQL keywords
            if isinstance(node, ast.JoinedStr):
                # Reconstruct the f-string to check for SQL
                for value in node.values:
                    if isinstance(value, ast.Constant) and isinstance(value.value, str):
                        if any(kw in value.value.upper() for kw in ["SELECT", "INSERT", "UPDATE", "DELETE"]):
                            issues.append(
                                CodeIssue(
                                    message="Potential SQL injection: f-string in SQL query",
                                    severity=Severity.CRITICAL,
                                    category=IssueCategory.SECURITY,
                                    line=node.lineno,
                                    code_snippet=self.get_code_context(code, node.lineno),
                                    suggestion="Use parameterized queries instead of f-strings",
                                    rule_id="SEC002",
                                )
                            )
                            break

        return issues

    def _check_hardcoded_secrets(self, code: str) -> list[CodeIssue]:
        """Check for hardcoded secrets."""
        issues = []
        lines = code.split("\n")

        for i, line in enumerate(lines, 1):
            # Skip comments
            if line.strip().startswith("#"):
                continue

            for pattern, description in self.SECRET_PATTERNS:
                if re.search(pattern, line, re.IGNORECASE):
                    issues.append(
                        CodeIssue(
                            message=f"{description} detected",
                            severity=Severity.ERROR,
                            category=IssueCategory.SECURITY,
                            line=i,
                            code_snippet=self.get_code_context(code, i),
                            suggestion="Use environment variables or a secrets manager",
                            rule_id="SEC003",
                        )
                    )

        return issues

    def _check_insecure_random(self, tree: ast.AST, code: str) -> list[CodeIssue]:
        """Check for insecure random number generation."""
        issues = []

        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                func_name = None
                if isinstance(node.func, ast.Attribute):
                    if isinstance(node.func.value, ast.Name):
                        if node.func.value.id == "random":
                            func_name = f"random.{node.func.attr}"

                if func_name and "random" in func_name:
                    issues.append(
                        CodeIssue(
                            message="'random' module is not cryptographically secure",
                            severity=Severity.WARNING,
                            category=IssueCategory.SECURITY,
                            line=node.lineno,
                            code_snippet=self.get_code_context(code, node.lineno),
                            suggestion="Use 'secrets' module for security-sensitive random values",
                            rule_id="SEC004",
                        )
                    )

        return issues

    def _check_shell_injection(self, tree: ast.AST, code: str) -> list[CodeIssue]:
        """Check for potential shell injection."""
        issues = []
        dangerous_calls = {"system", "popen", "call", "run", "Popen"}

        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                func_name = None
                if isinstance(node.func, ast.Name):
                    func_name = node.func.id
                elif isinstance(node.func, ast.Attribute):
                    func_name = node.func.attr

                if func_name in dangerous_calls:
                    # Check if shell=True is used
                    for keyword in node.keywords:
                        if keyword.arg == "shell":
                            if isinstance(keyword.value, ast.Constant) and keyword.value.value is True:
                                issues.append(
                                    CodeIssue(
                                        message="Shell=True with subprocess can lead to shell injection",
                                        severity=Severity.ERROR,
                                        category=IssueCategory.SECURITY,
                                        line=node.lineno,
                                        code_snippet=self.get_code_context(code, node.lineno),
                                        suggestion="Avoid shell=True or sanitize all inputs",
                                        rule_id="SEC005",
                                    )
                                )

        return issues
