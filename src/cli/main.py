"""Command-line interface for the code reviewer."""

import json
import sys
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.syntax import Syntax
from rich.text import Text

from src.agents.reviewer import CodeReviewer
from src.analyzers.models import Severity, FileAnalysis, ReviewResult


console = Console()


SEVERITY_COLORS = {
    Severity.CRITICAL: "red bold",
    Severity.ERROR: "red",
    Severity.WARNING: "yellow",
    Severity.INFO: "blue",
}

SEVERITY_ICONS = {
    Severity.CRITICAL: "💀",
    Severity.ERROR: "❌",
    Severity.WARNING: "⚠️",
    Severity.INFO: "ℹ️",
}


@click.group()
@click.version_option(version="1.0.0")
def cli():
    """AI Code Reviewer - Automated code review tool."""
    pass


@cli.command()
@click.argument("path", type=click.Path(exists=True))
@click.option(
    "--recursive", "-r",
    is_flag=True,
    help="Review directories recursively",
)
@click.option(
    "--analyzers", "-a",
    help="Comma-separated list of analyzers (syntax,security,style,complexity)",
)
@click.option(
    "--output", "-o",
    type=click.Path(),
    help="Output file path",
)
@click.option(
    "--format", "-f",
    type=click.Choice(["console", "json", "markdown"]),
    default="console",
    help="Output format",
)
@click.option(
    "--min-severity",
    type=click.Choice(["info", "warning", "error", "critical"]),
    default="info",
    help="Minimum severity to report",
)
def review(path, recursive, analyzers, output, format, min_severity):
    """Review code in a file or directory."""
    # Parse analyzers
    analyzer_list = None
    if analyzers:
        analyzer_list = [a.strip() for a in analyzers.split(",")]

    # Create reviewer
    reviewer = CodeReviewer(analyzers=analyzer_list)

    # Review
    path_obj = Path(path)

    if path_obj.is_file():
        result = ReviewResult(files=[reviewer.review_file(path_obj)])
    else:
        result = reviewer.review_directory(path_obj, recursive=recursive)

    # Filter by severity
    severity_order = ["info", "warning", "error", "critical"]
    min_severity_idx = severity_order.index(min_severity)
    allowed_severities = {
        Severity(s) for s in severity_order[min_severity_idx:]
    }

    for file_analysis in result.files:
        file_analysis.issues = [
            i for i in file_analysis.issues
            if i.severity in allowed_severities
        ]

    # Output
    if format == "console":
        _output_console(result)
    elif format == "json":
        _output_json(result, output)
    elif format == "markdown":
        _output_markdown(result, output)

    # Exit code based on issues
    if result.total_errors > 0:
        sys.exit(1)


@cli.command()
def list_analyzers():
    """List available analyzers."""
    console.print("\n[bold]Available Analyzers:[/bold]\n")

    for name in CodeReviewer.list_analyzers():
        console.print(f"  • {name}")

    console.print()


def _output_console(result: ReviewResult):
    """Output results to console with rich formatting."""
    console.print()

    for file_analysis in result.files:
        _print_file_analysis(file_analysis)

    # Summary
    console.print(Panel(
        result.overall_summary,
        title="Review Summary",
        border_style="green" if result.total_issues == 0 else "yellow",
    ))


def _print_file_analysis(analysis: FileAnalysis):
    """Print analysis for a single file."""
    console.print(f"\n[bold cyan]📄 {analysis.file_path}[/bold cyan]")

    if not analysis.issues:
        console.print("  [green]✓ No issues found[/green]")
        return

    # Create issues table
    table = Table(show_header=True, header_style="bold")
    table.add_column("Line", style="dim", width=6)
    table.add_column("Severity", width=10)
    table.add_column("Category", width=12)
    table.add_column("Message")

    for issue in analysis.issues:
        severity_style = SEVERITY_COLORS[issue.severity]
        icon = SEVERITY_ICONS[issue.severity]

        table.add_row(
            str(issue.line) if issue.line else "-",
            Text(f"{icon} {issue.severity.value}", style=severity_style),
            issue.category.value,
            issue.message,
        )

    console.print(table)

    # Print suggestions for errors
    errors = [i for i in analysis.issues if i.severity in (Severity.ERROR, Severity.CRITICAL)]
    if errors:
        console.print("\n[bold]Suggestions:[/bold]")
        for issue in errors:
            if issue.suggestion:
                console.print(f"  • Line {issue.line}: {issue.suggestion}")


def _output_json(result: ReviewResult, output_path: str | None):
    """Output results as JSON."""
    data = result.to_dict()
    json_str = json.dumps(data, indent=2)

    if output_path:
        Path(output_path).write_text(json_str)
        console.print(f"[green]Results written to {output_path}[/green]")
    else:
        print(json_str)


def _output_markdown(result: ReviewResult, output_path: str | None):
    """Output results as Markdown."""
    lines = [
        "# Code Review Report",
        "",
        f"**Summary:** {result.overall_summary}",
        "",
        f"- Total Files: {len(result.files)}",
        f"- Total Issues: {result.total_issues}",
        f"- Errors: {result.total_errors}",
        f"- Warnings: {result.total_warnings}",
        "",
    ]

    for file_analysis in result.files:
        lines.append(f"## {file_analysis.file_path}")
        lines.append("")

        if not file_analysis.issues:
            lines.append("✅ No issues found")
            lines.append("")
            continue

        lines.append("| Line | Severity | Category | Message |")
        lines.append("|------|----------|----------|---------|")

        for issue in file_analysis.issues:
            line = issue.line or "-"
            lines.append(
                f"| {line} | {issue.severity.value} | {issue.category.value} | {issue.message} |"
            )

        lines.append("")

        # Add suggestions
        errors = [i for i in file_analysis.issues if i.suggestion]
        if errors:
            lines.append("### Suggestions")
            lines.append("")
            for issue in errors:
                if issue.suggestion:
                    lines.append(f"- **Line {issue.line}**: {issue.suggestion}")
            lines.append("")

    md_content = "\n".join(lines)

    if output_path:
        Path(output_path).write_text(md_content)
        console.print(f"[green]Results written to {output_path}[/green]")
    else:
        print(md_content)


if __name__ == "__main__":
    cli()
