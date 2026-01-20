# AI Code Reviewer

An agentic AI system for automated code review with multi-file analysis, issue detection, and improvement suggestions.

## Features

- **Multi-file Analysis**: Review entire codebases or specific files
- **Code Quality Checks**: Detect code smells, complexity issues, and anti-patterns
- **Security Analysis**: Identify potential security vulnerabilities
- **Style Checking**: Enforce coding standards and best practices
- **Improvement Suggestions**: Actionable recommendations with examples
- **Agentic Architecture**: Specialized agents for different review aspects

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      Code Reviewer Agent                    │
├─────────────┬─────────────┬─────────────┬─────────────────┤
│   Syntax    │  Security   │    Style    │   Complexity    │
│  Analyzer   │  Analyzer   │  Analyzer   │   Analyzer      │
└─────────────┴─────────────┴─────────────┴─────────────────┘
                              │
                        ┌─────┴─────┐
                        │  Report   │
                        │ Generator │
                        └───────────┘
```

## Installation

1. Clone the repository:
```bash
git clone https://github.com/souvikghosh/ai-code-reviewer.git
cd ai-code-reviewer
```

2. Create and activate virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### CLI Usage

Review a single file:
```bash
python -m src.cli.main review path/to/file.py
```

Review a directory:
```bash
python -m src.cli.main review path/to/project --recursive
```

Review with specific analyzers:
```bash
python -m src.cli.main review file.py --analyzers security,style
```

Generate detailed report:
```bash
python -m src.cli.main review project/ --output report.md --format markdown
```

### Python API

```python
from src.agents.reviewer import CodeReviewer

reviewer = CodeReviewer()
results = reviewer.review_file("main.py")

for issue in results.issues:
    print(f"{issue.severity}: {issue.message} (line {issue.line})")
```

## Analyzers

### Syntax Analyzer
- Detects syntax errors and invalid constructs
- Validates function signatures
- Checks import statements

### Security Analyzer
- SQL injection vulnerabilities
- Hardcoded credentials
- Insecure function usage
- Input validation issues

### Style Analyzer
- Naming conventions (PEP 8)
- Line length and formatting
- Documentation coverage
- Import organization

### Complexity Analyzer
- Cyclomatic complexity
- Function length
- Nesting depth
- Code duplication hints

## Output Formats

- **Console**: Colored output for terminal
- **Markdown**: Detailed report with code snippets
- **JSON**: Machine-readable format

## Configuration

Create a `.codereview.yaml` file:

```yaml
analyzers:
  - syntax
  - security
  - style
  - complexity

severity_threshold: warning  # info, warning, error

ignore_patterns:
  - "**/test_*.py"
  - "**/migrations/*"

rules:
  max_line_length: 100
  max_function_length: 50
  max_complexity: 10
```

## Testing

```bash
pytest tests/ -v
```

## Project Structure

```
ai-code-reviewer/
├── src/
│   ├── analyzers/     # Code analysis modules
│   ├── agents/        # Agentic review logic
│   └── cli/           # Command-line interface
├── tests/             # Test suite
├── requirements.txt
└── README.md
```

## License

MIT
