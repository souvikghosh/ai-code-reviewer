"""Tests for security analyzer."""

import pytest

from src.analyzers.security import SecurityAnalyzer
from src.analyzers.models import Severity


class TestSecurityAnalyzer:
    """Tests for SecurityAnalyzer."""

    @pytest.fixture
    def analyzer(self):
        """Create analyzer instance."""
        return SecurityAnalyzer()

    def test_eval_detection(self, analyzer):
        """Test eval() detection."""
        code = """
result = eval(user_input)
"""
        issues = analyzer.analyze(code)
        dangerous = [i for i in issues if i.rule_id == "SEC001"]
        assert len(dangerous) == 1
        assert "eval" in dangerous[0].message

    def test_exec_detection(self, analyzer):
        """Test exec() detection."""
        code = """
exec(code_string)
"""
        issues = analyzer.analyze(code)
        dangerous = [i for i in issues if i.rule_id == "SEC001"]
        assert len(dangerous) == 1
        assert "exec" in dangerous[0].message

    def test_sql_injection_format(self, analyzer):
        """Test SQL injection with % formatting."""
        code = '''
query = "SELECT * FROM users WHERE id = %s" % user_id
'''
        issues = analyzer.analyze(code)
        sql = [i for i in issues if i.rule_id == "SEC002"]
        assert len(sql) == 1
        assert sql[0].severity == Severity.CRITICAL

    def test_hardcoded_password(self, analyzer):
        """Test hardcoded password detection."""
        code = '''
password = "secret123"
'''
        issues = analyzer.analyze(code)
        secrets = [i for i in issues if i.rule_id == "SEC003"]
        assert len(secrets) >= 1
        assert any("password" in i.message.lower() for i in secrets)

    def test_hardcoded_api_key(self, analyzer):
        """Test hardcoded API key detection."""
        code = '''
api_key = "sk_live_1234567890"
'''
        issues = analyzer.analyze(code)
        secrets = [i for i in issues if i.rule_id == "SEC003"]
        assert len(secrets) >= 1

    def test_shell_injection(self, analyzer):
        """Test shell injection detection."""
        code = """
import subprocess
subprocess.run(cmd, shell=True)
"""
        issues = analyzer.analyze(code)
        shell = [i for i in issues if i.rule_id == "SEC005"]
        assert len(shell) == 1

    def test_shell_false_ok(self, analyzer):
        """Test shell=False is OK."""
        code = """
import subprocess
subprocess.run(cmd, shell=False)
"""
        issues = analyzer.analyze(code)
        shell = [i for i in issues if i.rule_id == "SEC005"]
        assert len(shell) == 0

    def test_insecure_random(self, analyzer):
        """Test insecure random detection."""
        code = """
import random
token = random.randint(0, 1000000)
"""
        issues = analyzer.analyze(code)
        insecure = [i for i in issues if i.rule_id == "SEC004"]
        assert len(insecure) >= 1

    def test_safe_code(self, analyzer):
        """Test safe code has no security issues."""
        code = """
import secrets
import os

token = secrets.token_hex(16)
db_url = os.environ.get("DATABASE_URL")
"""
        issues = analyzer.analyze(code)
        # Should have minimal security issues
        critical = [i for i in issues if i.severity == Severity.CRITICAL]
        assert len(critical) == 0
