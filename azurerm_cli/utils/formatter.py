"""Output formatting utilities."""

from typing import Any

from rich.console import Console
from rich.table import Table

import sys

console = Console()
stderr_console = Console(file=sys.stderr)


def format_resources_table(resources: list[dict[str, Any]]) -> str:
    """Format resources as a table.

    Args:
        resources: List of resource dictionaries.

    Returns:
        Formatted table string.
    """
    table = Table(title="Resources", show_header=True, header_style="bold cyan")
    table.add_column("Name", style="green", no_wrap=True)
    table.add_column("Description", style="white")

    for resource in resources:
        name = resource.get("name", "")
        description = resource.get("description", "") or ""
        # Truncate long descriptions
        if len(description) > 60:
            description = description[:57] + "..."
        table.add_row(name, description)

    return table


def format_data_sources_table(data_sources: list[dict[str, Any]]) -> str:
    """Format data sources as a table.

    Args:
        data_sources: List of data source dictionaries.

    Returns:
        Formatted table string.
    """
    table = Table(title="Data Sources", show_header=True, header_style="bold cyan")
    table.add_column("Name", style="green", no_wrap=True)
    table.add_column("Description", style="white")

    for ds in data_sources:
        name = ds.get("name", "")
        description = ds.get("description", "") or ""
        # Truncate long descriptions
        if len(description) > 60:
            description = description[:57] + "..."
        table.add_row(name, description)

    return table


def print_error(message: str):
    """Print error message to stderr.

    Args:
        message: Error message.
    """
    stderr_console.print(f"[bold red]Error:[/bold red] {message}")


def print_info(message: str):
    """Print info message.

    Args:
        message: Info message.
    """
    console.print(f"[bold blue]Info:[/bold blue] {message}")


def print_success(message: str):
    """Print success message.

    Args:
        message: Success message.
    """
    console.print(f"[bold green]Success:[/bold green] {message}")