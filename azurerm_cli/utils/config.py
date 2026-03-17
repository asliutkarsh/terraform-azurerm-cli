"""Configuration utilities."""

import os
from pathlib import Path

# Config file path
CONFIG_FILE = Path.home() / ".azurerm-cli" / "config"

# Environment variable for default version
ENV_VERSION = "AZurerm_CLI_VERSION"


def get_default_version() -> str | None:
    """Get the default provider version.

    Priority:
    1. Environment variable (AZurerm_CLI_VERSION)
    2. Config file (~/.azurerm-cli/config)

    Returns:
        Default version string or None if not set.
    """
    # Check environment variable first
    env_version = os.environ.get(ENV_VERSION)
    if env_version:
        return env_version

    # Check config file
    if CONFIG_FILE.exists():
        try:
            content = CONFIG_FILE.read_text(encoding="utf-8").strip()
            if content:
                return content
        except OSError:
            pass

    return None


def set_default_version(version: str) -> None:
    """Set the default provider version in config file.

    Args:
        version: Provider version string (e.g., "4.64.0").
    """
    config_dir = CONFIG_FILE.parent
    config_dir.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(version, encoding="utf-8")


def clear_default_version() -> None:
    """Clear the default version from config file."""
    if CONFIG_FILE.exists():
        CONFIG_FILE.unlink()