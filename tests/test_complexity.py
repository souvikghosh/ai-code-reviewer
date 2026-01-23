"""Tests for complexity analyzer."""

import pytest

from src.analyzers.complexity import ComplexityAnalyzer


class TestComplexityAnalyzer:
    """Tests for ComplexityAnalyzer."""

    @pytest.fixture
    def analyzer(self):
        """Create analyzer instance."""
        return ComplexityAnalyzer({
            "max_function_length": 10,
            "max_complexity": 5,
            "max_nesting_depth": 3,
            "max_arguments": 4,
        })

    def test_function_length(self, analyzer):
        """Test long function detection."""
        # Create a function with many lines
        lines = ["def long_function():"]
        for i in range(15):
            lines.append(f"    x{i} = {i}")
        code = "\n".join(lines)

        issues = analyzer.analyze(code)
        length_issues = [i for i in issues if i.rule_id == "CMPLX001"]
        assert len(length_issues) == 1
        assert "too long" in length_issues[0].message

    def test_short_function_ok(self, analyzer):
        """Test short function is OK."""
        code = """
def short_function():
    return 42
"""
        issues = analyzer.analyze(code)
        length_issues = [i for i in issues if i.rule_id == "CMPLX001"]
        assert len(length_issues) == 0

    def test_high_complexity(self, analyzer):
        """Test high complexity detection."""
        code = """
def complex_function(x):
    if x > 0:
        if x > 10:
            if x > 100:
                return "big"
            return "medium"
        return "small"
    elif x < 0:
        if x < -10:
            return "negative big"
        return "negative"
    else:
        return "zero"
"""
        issues = analyzer.analyze(code)
        complexity_issues = [i for i in issues if i.rule_id == "CMPLX002"]
        assert len(complexity_issues) == 1
        assert "complexity" in complexity_issues[0].message.lower()

    def test_low_complexity_ok(self, analyzer):
        """Test low complexity is OK."""
        code = """
def simple_function(x):
    if x > 0:
        return True
    return False
"""
        issues = analyzer.analyze(code)
        complexity_issues = [i for i in issues if i.rule_id == "CMPLX002"]
        assert len(complexity_issues) == 0

    def test_deep_nesting(self, analyzer):
        """Test deep nesting detection."""
        code = """
def nested_function():
    if True:
        for i in range(10):
            while True:
                if i > 5:
                    pass
"""
        issues = analyzer.analyze(code)
        nesting_issues = [i for i in issues if i.rule_id == "CMPLX003"]
        assert len(nesting_issues) == 1
        assert "nesting" in nesting_issues[0].message.lower()

    def test_shallow_nesting_ok(self, analyzer):
        """Test shallow nesting is OK."""
        code = """
def shallow_function():
    if True:
        for i in range(10):
            print(i)
"""
        issues = analyzer.analyze(code)
        nesting_issues = [i for i in issues if i.rule_id == "CMPLX003"]
        assert len(nesting_issues) == 0

    def test_too_many_arguments(self, analyzer):
        """Test too many arguments detection."""
        code = """
def many_args(a, b, c, d, e, f):
    pass
"""
        issues = analyzer.analyze(code)
        arg_issues = [i for i in issues if i.rule_id == "CMPLX004"]
        assert len(arg_issues) == 1

    def test_acceptable_arguments(self, analyzer):
        """Test acceptable argument count."""
        code = """
def few_args(a, b, c):
    pass
"""
        issues = analyzer.analyze(code)
        arg_issues = [i for i in issues if i.rule_id == "CMPLX004"]
        assert len(arg_issues) == 0

    def test_self_not_counted(self, analyzer):
        """Test self is not counted in arguments."""
        code = """
class MyClass:
    def method(self, a, b, c, d):
        pass
"""
        issues = analyzer.analyze(code)
        arg_issues = [i for i in issues if i.rule_id == "CMPLX004"]
        assert len(arg_issues) == 0
