"""Search command - search for resources or data sources."""

import argparse

from rich.console import Console

from ..api.client import TerraformRegistryClient, TerraformRegistryError
from ..utils.formatter import format_resources_table, format_data_sources_table, print_error

console = Console()


def add_parser(subparsers: argparse._SubParsersAction) -> argparse.ArgumentParser:
    """Add the search subcommand parser.

    Args:
        subparsers: Subparsers object from the main parser.

    Returns:
        The parser for the search command.
    """
    parser = subparsers.add_parser(
        "search",
        help="Search for resources or data sources by keyword",
        description="Search for AzureRM resources or data sources by keyword.",
    )
    parser.add_argument(
        "query",
        help="Search query (keyword to search for)",
    )
    parser.add_argument(
        "--category",
        "-c",
        choices=["resources", "data-sources"],
        default="resources",
        help="Category to search (resources or data-sources). Default: resources",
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
        help="Limit the number of results",
    )
    return parser


def run(args: argparse.Namespace, client: TerraformRegistryClient) -> int:
    """Run the search command.

    Args:
        args: Parsed arguments.
        client: API client instance.

    Returns:
        Exit code (0 for success, 1 for error).
    """
    try:
        # Search for resources/data sources
        results = client.search(
            query=args.query,
            category=args.category,
            version=args.version,
        )

        if not results:
            console.print(f"[yellow]No results found for '{args.query}'[/yellow]")
            return 0

        # Apply limit if specified
        if args.limit and args.limit > 0:
            results = results[: args.limit]

        # Print results as table
        if args.category == "resources":
            table = format_resources_table(results)
        else:
            table = format_data_sources_table(results)

        console.print(table)
        console.print(f"\n[bold]Found:[/bold] {len(results)} matching {args.category}")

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