"""List command - list available resources and data sources."""

import argparse
import sys

from rich.console import Console

from ..api.client import TerraformRegistryClient, TerraformRegistryError
from ..utils.formatter import format_resources_table, format_data_sources_table, print_error

console = Console()


def add_parser(subparsers: argparse._SubParsersAction) -> argparse.ArgumentParser:
    """Add the list subcommand parser.

    Args:
        subparsers: Subparsers object from the main parser.

    Returns:
        The parser for the list command.
    """
    parser = subparsers.add_parser(
        "list",
        help="List all resources or data sources",
        description="List all available AzureRM resources or data sources for a given version.",
    )
    parser.add_argument(
        "category",
        choices=["resources", "data-sources"],
        help="Category to list (resources or data-sources)",
    )
    parser.add_argument(
        "--version",
        "-v",
        help="Provider version (e.g., 3.50.0). If not specified, uses latest.",
    )
    parser.add_argument(
        "--limit",
        "-l",
        type=int,
        help="Limit the number of results (default: show all)",
    )
    return parser


def run(args: argparse.Namespace, client: TerraformRegistryClient) -> int:
    """Run the list command.

    Args:
        args: Parsed arguments.
        client: API client instance.

    Returns:
        Exit code (0 for success, 1 for error).
    """
    try:
        # Get resources or data sources
        if args.category == "resources":
            items = client.list_resources(version=args.version)
            table = format_resources_table(items)
        else:
            items = client.list_data_sources(version=args.version)
            table = format_data_sources_table(items)

        # Apply limit if specified
        if args.limit and args.limit > 0:
            items = items[: args.limit]

        # Print the table
        console.print(table)

        # Print summary
        console.print(f"\n[bold]Total:[/bold] {len(items)} {args.category}")

        return 0

    except TerraformRegistryError as e:
        print_error(f"API error: {e}")
        return 1
    except KeyboardInterrupt:
        print_error("Operation cancelled by user")
        return 130
    except Exception as e:
        print_error(f"Unexpected error: {e}")
        return 1