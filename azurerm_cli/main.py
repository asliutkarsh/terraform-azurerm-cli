"""Main CLI entry point."""

import argparse
import logging
import sys

from .api.client import TerraformRegistryClient
from .commands import doc, list as list_cmd, search

logger = logging.getLogger(__name__)


def setup_logging(verbose: bool = False):
    """Set up logging configuration.

    Args:
        verbose: Enable verbose logging.
    """
    level = logging.DEBUG if verbose else logging.WARNING
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )


def create_parser() -> argparse.ArgumentParser:
    """Create the main argument parser.

    Returns:
        Configured argument parser.
    """
    parser = argparse.ArgumentParser(
        prog="azurerm-cli",
        description="CLI tool to fetch Terraform AzureRM provider documentation from the official Terraform Registry",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s doc azurerm_virtual_machine
  %(prog)s doc azurerm_virtual_network --category data-sources
  %(prog)s doc azurerm_virtual_machine --version 3.50.0 --set-default
  %(prog)s list resources
  %(prog)s list data-sources --version 4.64.0
  %(prog)s search redis
  %(prog)s search storage --category data-sources

Configuration:
  Set default version using:
    - Environment variable: AZurerm_CLI_VERSION=4.60.0
    - Config file: %(prog)s doc <resource> --version 4.60.0 --set-default
    - Config file location: ~/.azurerm-cli/config
        """,
    )

    # Global options
    parser.add_argument(
        "--verbose",
        "-V",
        action="store_true",
        help="Enable verbose output",
    )
    parser.add_argument(
        "--version",
        action="version",
        version="%(prog)s 0.1.0",
        help="Show version information",
    )

    # Create subparsers
    subparsers = parser.add_subparsers(
        title="commands",
        dest="command",
        description="Available commands",
        required=True,
    )

    # Add subcommands
    doc.add_parser(subparsers)
    list_cmd.add_parser(subparsers)
    search.add_parser(subparsers)

    return parser


def main(argv: list[str] | None = None) -> int:
    """Main entry point.

    Args:
        argv: Command line arguments (defaults to sys.argv).

    Returns:
        Exit code.
    """
    parser = create_parser()
    args = parser.parse_args(argv)

    # Set up logging
    setup_logging(args.verbose)

    # Create client
    client = TerraformRegistryClient()

    # Run the appropriate command
    command = args.command
    if command == "doc":
        return doc.run(args, client)
    elif command == "list":
        return list_cmd.run(args, client)
    elif command == "search":
        return search.run(args, client)
    else:
        parser.print_help()
        return 1


if __name__ == "__main__":
    sys.exit(main())