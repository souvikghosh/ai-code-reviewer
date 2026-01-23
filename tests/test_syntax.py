"""Tests for syntax analyzer."""

import pytest

from src.analyzers.syntax import SyntaxAnalyzer
from src.analyzers.models import Severity


class TestSyntaxAnalyzer:
    """Tests for SyntaxAnalyzer."""

    @pytest.fixture
    def analyzer(self):
        """Create analyzer instance."""
        return SyntaxAnalyzer()

    def test_valid_code(self, analyzer):
        """Test valid Python code."""
        code = """
def hello():
    return "Hello, World!"
"""
        issues = analyzer.analyze(code)
        # Should have no syntax errors
        syntax_errors = [i for i in issues if i.rule_id == "SYNTAX001"]
        assert len(syntax_errors) == 0

    def test_syntax_error(self, analyzer):
        """Test code with syntax error."""
        code = """
def broken(
    # Missing closing paren
"""
        issues = analyzer.analyze(code)
        assert len(issues) >= 1
        assert issues[0].severity == Severity.ERROR
        assert "syntax" in issues[0].message.lower()

    def test_bare_except(self, analyzer):
        """Test bare except detection."""
        code = """
try:
    x = 1
except:
    pass
"""
        issues = analyzer.analyze(code)
        bare_except = [i for i in issues if i.rule_id == "SYNTAX002"]
        assert len(bare_except) == 1
        assert bare_except[0].severity == Severity.WARNING

    def test_except_with_type(self, analyzer):
        """Test except with type is OK."""
        code = """
try:
    x = 1
except Exception:
    pass
"""
        issues = analyzer.analyze(code)
        bare_except = [i for i in issues if i.rule_id == "SYNTAX002"]
        assert len(bare_except) == 0

    def test_unused_import(self, analyzer):
        """Test unused import detection."""
        code = """
import os
import sys

def main():
    print(sys.version)
"""
        issues = analyzer.analyze(code)
        unused = [i for i in issues if i.rule_id == "SYNTAX003"]
        # 'os' is unused
        assert len(unused) >= 1
        assert any("os" in i.message for i in unused)

    def test_used_import(self, analyzer):
        """Test used imports don't trigger warning."""
        code = """
import json

data = json.loads('{}')
"""
        issues = analyzer.analyze(code)
        unused = [i for i in issues if i.rule_id == "SYNTAX003"]
        json_unused = [i for i in unused if "json" in i.message]
        assert len(json_unused) == 0
