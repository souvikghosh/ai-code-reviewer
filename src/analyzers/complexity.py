"""Complexity analyzer for Python code."""

import ast

from src.analyzers.base import BaseAnalyzer
from src.analyzers.models import CodeIssue, Severity, IssueCategory


class ComplexityAnalyzer(BaseAnalyzer):
    """Analyzer for code complexity metrics."""

    name = "complexity"
    category = IssueCategory.COMPLEXITY

    def __init__(self, config: dict | None = None):
        super().__init__(config)
        self.max_function_length = self.config.get("max_function_length", 50)
        self.max_complexity = self.config.get("max_complexity", 10)
        self.max_nesting_depth = self.config.get("max_nesting_depth", 4)

    def analyze(self, code: str, file_path: str | None = None) -> list[CodeIssue]:
        """Analyze code for complexity issues."""
        issues = []

        try:
            tree = ast.parse(code)
        except SyntaxError:
            return issues

        issues.extend(self._check_function_length(tree, code))
        issues.extend(self._check_cyclomatic_complexity(tree, code))
        issues.extend(self._check_nesting_depth(tree, code))
        issues.extend(self._check_argument_count(tree, code))

        return issues

    def _check_function_length(self, tree: ast.AST, code: str) -> list[CodeIssue]:
        """Check for overly long functions."""
        issues = []

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                # Calculate function length
                if node.body:
                    start_line = node.lineno
                    end_line = max(
                        getattr(n, "end_lineno", n.lineno)
                        for n in ast.walk(node)
                        if hasattr(n, "lineno")
                    )
                    length = end_line - start_line + 1

                    if length > self.max_function_length:
                        issues.append(
                            CodeIssue(
                                message=f"Function '{node.name}' is too long ({length} lines, max {self.max_function_length})",
                                severity=Severity.WARNING,
                                category=IssueCategory.COMPLEXITY,
                                line=node.lineno,
                                code_snippet=self.get_code_context(code, node.lineno),
                                suggestion="Consider breaking this function into smaller, focused functions",
                                rule_id="CMPLX001",
                            )
                        )

        return issues

    def _check_cyclomatic_complexity(self, tree: ast.AST, code: str) -> list[CodeIssue]:
        """Check cyclomatic complexity of functions."""
        issues = []

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                complexity = self._calculate_complexity(node)

                if complexity > self.max_complexity:
                    issues.append(
                        CodeIssue(
                            message=f"Function '{node.name}' has high cyclomatic complexity ({complexity}, max {self.max_complexity})",
                            severity=Severity.WARNING,
                            category=IssueCategory.COMPLEXITY,
                            line=node.lineno,
                            code_snippet=self.get_code_context(code, node.lineno),
                            suggestion="Reduce complexity by extracting conditions into separate functions",
                            rule_id="CMPLX002",
                        )
                    )

        return issues

    def _calculate_complexity(self, node: ast.AST) -> int:
        """Calculate cyclomatic complexity of a function."""
        complexity = 1  # Base complexity

        for child in ast.walk(node):
            # Decision points
            if isinstance(child, (ast.If, ast.While, ast.For, ast.AsyncFor)):
                complexity += 1
            elif isinstance(child, ast.ExceptHandler):
                complexity += 1
            elif isinstance(child, ast.Assert):
                complexity += 1
            elif isinstance(child, ast.comprehension):
                complexity += 1
                # Add for if clauses in comprehension
                complexity += len(child.ifs)
            elif isinstance(child, ast.BoolOp):
                # and/or add to complexity
                complexity += len(child.values) - 1
            elif isinstance(child, ast.IfExp):  # Ternary operator
                complexity += 1

        return complexity

    def _check_nesting_depth(self, tree: ast.AST, code: str) -> list[CodeIssue]:
        """Check for deeply nested code."""
        issues = []

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                max_depth = self._calculate_max_depth(node)

                if max_depth > self.max_nesting_depth:
                    issues.append(
                        CodeIssue(
                            message=f"Function '{node.name}' has deep nesting ({max_depth} levels, max {self.max_nesting_depth})",
                            severity=Severity.WARNING,
                            category=IssueCategory.COMPLEXITY,
                            line=node.lineno,
                            code_snippet=self.get_code_context(code, node.lineno),
                            suggestion="Reduce nesting with early returns, guard clauses, or extract functions",
                            rule_id="CMPLX003",
                        )
                    )

        return issues

    def _calculate_max_depth(self, node: ast.AST, current_depth: int = 0) -> int:
        """Calculate maximum nesting depth."""
        max_depth = current_depth

        nesting_nodes = (ast.If, ast.For, ast.While, ast.AsyncFor, ast.With, ast.AsyncWith, ast.Try)

        for child in ast.iter_child_nodes(node):
            if isinstance(child, nesting_nodes):
                child_depth = self._calculate_max_depth(child, current_depth + 1)
                max_depth = max(max_depth, child_depth)
            else:
                child_depth = self._calculate_max_depth(child, current_depth)
                max_depth = max(max_depth, child_depth)

        return max_depth

    def _check_argument_count(self, tree: ast.AST, code: str) -> list[CodeIssue]:
        """Check for functions with too many arguments."""
        issues = []
        max_args = self.config.get("max_arguments", 5)

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                args = node.args

                # Count all argument types
                total_args = (
                    len(args.args)
                    + len(args.posonlyargs)
                    + len(args.kwonlyargs)
                )

                # Subtract 1 for 'self' or 'cls' if present
                if args.args and args.args[0].arg in ("self", "cls"):
                    total_args -= 1

                if total_args > max_args:
                    issues.append(
                        CodeIssue(
                            message=f"Function '{node.name}' has too many arguments ({total_args}, max {max_args})",
                            severity=Severity.INFO,
                            category=IssueCategory.COMPLEXITY,
                            line=node.lineno,
                            code_snippet=self.get_code_context(code, node.lineno),
                            suggestion="Consider using a configuration object or breaking into smaller functions",
                            rule_id="CMPLX004",
                        )
                    )

        return issues
