"""Terraform Registry API client."""

import logging
import time
from typing import Any, Optional

import requests

from . import endpoints
from ..utils import config

logger = logging.getLogger(__name__)


class TerraformRegistryError(Exception):
    """Base exception for Terraform Registry errors."""

    pass


class ProviderNotFoundError(TerraformRegistryError):
    """Raised when provider is not found."""

    pass


class ResourceNotFoundError(TerraformRegistryError):
    """Raised when resource/data source is not found."""

    pass


class VersionNotFoundError(TerraformRegistryError):
    """Raised when version is not found."""

    pass


class TerraformRegistryClient:
    """Client for interacting with the Terraform Registry API."""

    def __init__(
        self,
        timeout: int = 30,
        max_retries: int = 3,
        retry_delay: float = 1.0,
    ):
        """Initialize the client.

        Args:
            timeout: Request timeout in seconds.
            max_retries: Maximum number of retry attempts.
            retry_delay: Delay between retries in seconds.
        """
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self._session = requests.Session()
        self._session.headers.update(
            {
                "User-Agent": "azurerm-cli/0.1.0",
                "Accept": "application/vnd.api+json",
            }
        )

        # In-memory cache for MVP
        self._cache: dict[str, Any] = {}

    def _request(
        self,
        method: str,
        url: str,
        cache_key: Optional[str] = None,
        **kwargs,
    ) -> dict[str, Any]:
        """Make an HTTP request with retry logic.

        Args:
            method: HTTP method.
            url: Request URL.
            cache_key: Optional cache key for storing response.
            **kwargs: Additional arguments for requests.

        Returns:
            Response JSON data.

        Raises:
            TerraformRegistryError: On request failure.
        """
        # Check cache first
        if cache_key and cache_key in self._cache:
            logger.debug(f"Cache hit for {cache_key}")
            return self._cache[cache_key]

        last_exception = None
        for attempt in range(self.max_retries):
            try:
                response = self._session.request(
                    method, url, timeout=self.timeout, **kwargs
                )

                if response.status_code == 404:
                    raise TerraformRegistryError(f"Resource not found: {url}")

                response.raise_for_status()
                data = response.json()

                # Cache successful responses
                if cache_key:
                    self._cache[cache_key] = data

                return data

            except requests.RequestException as e:
                last_exception = e
                logger.warning(f"Request failed (attempt {attempt + 1}/{self.max_retries}): {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay * (attempt + 1))

        raise TerraformRegistryError(f"Request failed after {self.max_retries} attempts: {last_exception}")

    def get_latest_version(self) -> str:
        """Get the latest version of the AzureRM provider.

        Returns:
            Latest version string (e.g., "4.64.0").

        Raises:
            TerraformRegistryError: On API failure.
        """
        url = endpoints.build_provider_info_v1_url()
        data = self._request("GET", url, cache_key="latest_version")
        return data.get("version", "")

    def get_version_id(self, version: str) -> str:
        """Get the internal version ID for a specific provider version.

        Args:
            version: Provider version string (e.g., "3.50.0").

        Returns:
            Internal version ID as string.

        Raises:
            VersionNotFoundError: If version not found.
        """
        url = endpoints.build_provider_versions_url()
        data = self._request("GET", url, cache_key=f"version_id_{version}")

        included = data.get("included", [])
        for item in included:
            if item.get("type") == "provider-versions":
                item_version = item.get("attributes", {}).get("version")
                if item_version == version:
                    return item.get("id")

        raise VersionNotFoundError(f"Version {version} not found")

    def get_latest_version_id(self) -> str:
        """Get the internal version ID for the latest provider version.

        Returns:
            Internal version ID as string.

        Raises:
            TerraformRegistryError: On API failure.
        """
        # First get the latest version string
        latest_version = self.get_latest_version()
        return self.get_version_id(latest_version)

    def resolve_doc_id(
        self,
        version_id: int,
        category: str,
        slug: str,
    ) -> Optional[int]:
        """Resolve the document ID for a resource or data source.

        Args:
            version_id: Provider version ID.
            category: Category (resources or data-sources).
            slug: Resource/data source slug.

        Returns:
            Document ID or None if not found.

        Raises:
            TerraformRegistryError: On API failure.
        """
        url = endpoints.build_docs_url(version_id, category, slug)
        data = self._request("GET", url, cache_key=f"doc_id_{version_id}_{category}_{slug}")

        data_list = data.get("data", [])
        if data_list:
            return data_list[0].get("id")

        return None

    def get_doc_markdown(self, doc_id: int) -> str:
        """Fetch the markdown content for a document.

        Args:
            doc_id: Document ID.

        Returns:
            Markdown content as string.

        Raises:
            TerraformRegistryError: On API failure.
        """
        url = endpoints.build_doc_detail_url(doc_id)
        data = self._request("GET", url, cache_key=f"doc_content_{doc_id}")

        # Extract markdown from response
        attributes = data.get("data", {}).get("attributes", {})
        return attributes.get("content", "")

    def get_provider_info(self) -> dict[str, Any]:
        """Get basic provider information.

        Returns:
            Provider info dictionary.

        Raises:
            TerraformRegistryError: On API failure.
        """
        url = endpoints.build_provider_info_v1_url()
        return self._request("GET", url, cache_key="provider_info")

    def _list_provider_docs(
        self, version_id: int, category: str, page: int = 1, per_page: int = 100
    ) -> list[dict[str, Any]]:
        """List provider documents for a specific version and category.

        Args:
            version_id: Provider version ID.
            category: Category (resources or data-sources).
            page: Page number.
            per_page: Items per page.

        Returns:
            List of document metadata.
        """
        url = f"{endpoints.BASE_URL}{endpoints.PROVIDER_DOCS}"
        params = {
            "filter[provider-version]": version_id,
            "filter[category]": category,
            "page[size]": per_page,
            "page[number]": page,
        }
        response = self._session.get(url, params=params, timeout=self.timeout)
        response.raise_for_status()
        data = response.json()
        return data.get("data", [])

    def list_resources(self, version: Optional[str] = None) -> list[dict[str, Any]]:
        """List all resources for a given version.

        Args:
            version: Provider version. If None, uses latest (or config default).

        Returns:
            List of resource dictionaries.

        Raises:
            TerraformRegistryError: On API failure.
        """
        # Get version ID - check default config if not provided
        if not version:
            version = config.get_default_version()
        if version:
            version_id = self.get_version_id(version)
        else:
            version_id = self.get_latest_version_id()

        # Fetch all resources by paginating
        resources = []
        page = 1
        while True:
            docs = self._list_provider_docs(version_id, "resources", page=page)
            if not docs:
                break

            for doc in docs:
                attrs = doc.get("attributes", {})
                resources.append(
                    {
                        "name": f"azurerm_{attrs.get('slug', '')}",
                        "description": attrs.get("description", ""),
                    }
                )

            # Check if we have more pages
            if len(docs) < 100:
                break
            page += 1

        return resources

    def list_data_sources(self, version: Optional[str] = None) -> list[dict[str, Any]]:
        """List all data sources for a given version.

        Args:
            version: Provider version. If None, uses latest.

        Returns:
            List of data source dictionaries.

        Raises:
            TerraformRegistryError: On API failure.
        """
        resources = self.list_resources(version)
        # Filter for data sources (they typically start with data. in the name)
        return [r for r in resources if r.get("name", "").startswith("data_")]

    def search(
        self,
        query: str,
        category: str = "resources",
        version: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        """Search for resources or data sources by keyword.

        Args:
            query: Search query.
            category: Category to search (resources or data-sources).
            version: Provider version. If None, uses latest (or config default).

        Returns:
            List of matching resource/data source dictionaries.

        Raises:
            TerraformRegistryError: On API failure.
        """
        items = self.list_resources(version) if category == "resources" else self.list_data_sources(version)

        query_lower = query.lower()
        return [
            item
            for item in items
            if query_lower in item.get("name", "").lower()
            or query_lower in item.get("description", "").lower()
        ]

    def get_resource_doc(
        self,
        name: str,
        category: str = "resources",
        version: Optional[str] = None,
    ) -> str:
        """Get documentation for a resource or data source.

        Args:
            name: Resource or data source name (e.g., azurerm_virtual_machine).
            category: Category (resources or data-sources).
            version: Provider version. If None, uses latest.

        Returns:
            Markdown documentation.

        Raises:
            ResourceNotFoundError: If resource not found.
            TerraformRegistryError: On API failure.
        """
        # Get version ID - check default config if not provided
        if not version:
            version = config.get_default_version()
        if version:
            version_id = self.get_version_id(version)
        else:
            version_id = self.get_latest_version_id()

        # Extract slug from name (remove azurerm_ prefix if present)
        slug = name
        if name.startswith("azurerm_"):
            slug = name[len("azurerm_") :]

        # Resolve document ID
        doc_id = self.resolve_doc_id(version_id, category, slug)

        if doc_id is None:
            raise ResourceNotFoundError(
                f"Resource '{name}' not found in category '{category}'"
            )

        # Get markdown content
        return self.get_doc_markdown(doc_id)

    def clear_cache(self):
        """Clear the internal cache."""
        self._cache.clear()
        logger.debug("Cache cleared")