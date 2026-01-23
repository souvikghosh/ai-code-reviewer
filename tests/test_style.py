"""Tests for style analyzer."""

import pytest

from src.analyzers.style import StyleAnalyzer


class TestStyleAnalyzer:
    """Tests for StyleAnalyzer."""

    @pytest.fixture
    def analyzer(self):
        """Create analyzer instance."""
        return StyleAnalyzer({"max_line_length": 80})

    def test_line_length(self, analyzer):
        """Test line length detection."""
        code = "x = " + "a" * 100  # Very long line
        issues = analyzer.analyze(code)
        long_lines = [i for i in issues if i.rule_id == "STYLE001"]
        assert len(long_lines) == 1

    def test_acceptable_line_length(self, analyzer):
        """Test acceptable line length."""
        code = "x = 1"
        issues = analyzer.analyze(code)
        long_lines = [i for i in issues if i.rule_id == "STYLE001"]
        assert len(long_lines) == 0

    def test_function_naming_camel_case(self, analyzer):
        """Test function naming - camelCase should warn."""
        code = """
def myFunction():
    pass
"""
        issues = analyzer.analyze(code)
        naming = [i for i in issues if i.rule_id == "STYLE002"]
        assert len(naming) == 1
        assert "snake_case" in naming[0].message

    def test_function_naming_snake_case(self, analyzer):
        """Test function naming - snake_case is OK."""
        code = """
def my_function():
    pass
"""
        issues = analyzer.analyze(code)
        naming = [i for i in issues if i.rule_id == "STYLE002"]
        assert len(naming) == 0

    def test_class_naming_lowercase(self, analyzer):
        """Test class naming - lowercase should warn."""
        code = """
class my_class:
    pass
"""
        issues = analyzer.analyze(code)
        naming = [i for i in issues if i.rule_id == "STYLE003"]
        assert len(naming) == 1
        assert "PascalCase" in naming[0].message

    def test_class_naming_pascal_case(self, analyzer):
        """Test class naming - PascalCase is OK."""
        code = """
class MyClass:
    pass
"""
        issues = analyzer.analyze(code)
        naming = [i for i in issues if i.rule_id == "STYLE003"]
        assert len(naming) == 0

    def test_trailing_whitespace(self, analyzer):
        """Test trailing whitespace detection."""
        code = "x = 1   \ny = 2"
        issues = analyzer.analyze(code)
        trailing = [i for i in issues if i.rule_id == "STYLE004"]
        assert len(trailing) == 1

    def test_missing_docstring(self, analyzer):
        """Test missing docstring detection."""
        code = """
def my_function():
    return 42
"""
        issues = analyzer.analyze(code)
        docstring = [i for i in issues if i.rule_id == "STYLE005"]
        assert len(docstring) == 1

    def test_has_docstring(self, analyzer):
        """Test function with docstring is OK."""
        code = '''
def my_function():
    """This function does something."""
    return 42
'''
        issues = analyzer.analyze(code)
        docstring = [i for i in issues if i.rule_id == "STYLE005"]
        assert len(docstring) == 0

    def test_import_after_code(self, analyzer):
        """Test import after code detection."""
        code = """
x = 1
import os
"""
        issues = analyzer.analyze(code)
        import_issues = [i for i in issues if i.rule_id == "STYLE006"]
        assert len(import_issues) == 1
