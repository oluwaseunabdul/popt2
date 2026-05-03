"""Base API client interface."""

from abc import ABC, abstractmethod
from typing import Any
import logging

logger = logging.getLogger(__name__)


class BaseAPIClient(ABC):
    """Abstract base class for API clients."""

    name: str = "base"
    base_url: str = ""

    def __init__(self, timeout: float = 30.0, api_key: str | None = None):
        """
        Initialize the API client.

        Args:
            timeout: Request timeout in seconds
            api_key: Optional API key for authentication
        """
        self.timeout = timeout
        self.api_key = api_key
        self.session = self._create_session()

    def _create_session(self):
        """Create a requests session with default headers."""
        import requests

        session = requests.Session()
        session.headers.update(
            {
                "User-Agent": "ResearchTopicFinder/0.1.0 (https://github.com/research-topic-finder)",
                "Accept": "application/json",
            }
        )
        if self.api_key:
            session.headers["Authorization"] = f"Bearer {self.api_key}"
        return session

    @abstractmethod
    def search(
        self, keyword: str, years: int, limit: int = 1000
    ) -> list[dict[str, Any]]:
        """
        Search for publications.

        Args:
            keyword: Search term
            years: Number of years to search back
            limit: Maximum number of results

        Returns:
            List of publication dictionaries
        """
        pass

    @abstractmethod
    def parse_result(self, data: dict[str, Any]) -> dict[str, Any]:
        """
        Parse API response into standardized format.

        Args:
            data: Raw API response

        Returns:
            Standardized publication dictionary
        """
        pass

    def fetch(
        self, url: str, params: dict[str, Any] | None = None
    ) -> dict[str, Any] | list[dict[str, Any]] | None:
        """
        Make an HTTP GET request.

        Args:
            url: URL to fetch
            params: Query parameters

        Returns:
            JSON response or None on failure
        """
        try:
            response = self.session.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.warning(f"{self.name} API request failed: {e}")
            return None

    def is_available(self) -> bool:
        """Check if the API is available."""
        try:
            response = self.session.get(self.base_url, timeout=5.0)
            return response.status_code < 500
        except Exception:
            return False
