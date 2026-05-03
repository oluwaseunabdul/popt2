"""API Router with fallback strategy."""

from typing import Any
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed

from .base import BaseAPIClient
from .openalex import OpenAlexClient
from .crossref import CrossrefClient
from .semanticscholar import SemanticScholarClient
from ..models.dataclasses import Publication, PRISMAStats

logger = logging.getLogger(__name__)


class APIRouter:
    """
    Routes API requests with automatic fallback.
    
    Strategy:
    1. Query all APIs in parallel
    2. Merge results
    3. Deduplicate by DOI/title
    """

    def __init__(self, timeout: float = 30.0):
        """
        Initialize the API router.

        Args:
            timeout: Request timeout in seconds
        """
        self.clients: list[BaseAPIClient] = [
            OpenAlexClient(timeout=timeout),
            CrossrefClient(timeout=timeout),
            SemanticScholarClient(timeout=timeout),
        ]
        self.timeout = timeout

    def fetch_publications(
        self, keyword: str, years: int, limit_per_api: int = 500
    ) -> list[Publication]:
        """
        Fetch publications from all APIs with parallel execution.

        Args:
            keyword: Search term
            years: Number of years to search back
            limit_per_api: Maximum results per API

        Returns:
            List of Publication objects (may contain duplicates)
        """
        all_results = []
        prisma_stats = PRISMAStats()

        def fetch_from_client(client: BaseAPIClient) -> tuple[str, list[dict], int]:
            """Fetch from a single client."""
            try:
                logger.info(f"Querying {client.name} API...")
                raw_results = client.search(keyword, years, limit=limit_per_api)
                
                # Parse results
                parsed = []
                for item in raw_results:
                    try:
                        parsed_item = client.parse_result(item)
                        if parsed_item.get("title"):  # Only include if has title
                            parsed.append(parsed_item)
                    except Exception as e:
                        logger.warning(f"Failed to parse result from {client.name}: {e}")
                
                return client.name, parsed, len(parsed)
            except Exception as e:
                logger.error(f"{client.name} API failed: {e}")
                return client.name, [], 0

        # Query all APIs in parallel
        with ThreadPoolExecutor(max_workers=3) as executor:
            futures = {
                executor.submit(fetch_from_client, client): client
                for client in self.clients
            }

            for future in as_completed(futures):
                client_name, results, count = future.result()
                all_results.extend(results)
                
                # Track PRISMA stats
                if client_name == "openalex":
                    prisma_stats.identified_openalex = count
                elif client_name == "crossref":
                    prisma_stats.identified_crossref = count
                elif client_name == "semanticscholar":
                    prisma_stats.identified_semantic_scholar = count

        prisma_stats.total_identified = len(all_results)
        
        # Convert to Publication objects
        publications = []
        for item in all_results:
            pub = Publication(
                title=item.get("title", ""),
                authors=item.get("authors", []),
                year=item.get("year", 0),
                doi=item.get("doi"),
                abstract=item.get("abstract"),
                citations=item.get("citations", 0),
                citation_year=item.get("citation_year"),
                source=item.get("source", ""),
                publication_type=item.get("publication_type", "article"),
                keywords=item.get("keywords", []),
                journal=item.get("journal"),
                url=item.get("url"),
                metadata=item.get("metadata", {}),
            )
            publications.append(pub)

        logger.info(f"Total publications fetched: {len(publications)}")
        
        # Store PRISMA stats for later retrieval
        self._prisma_stats = prisma_stats

        return publications

    def get_prisma_stats(self) -> PRISMAStats:
        """Get PRISMA statistics from last fetch."""
        return getattr(self, "_prisma_stats", PRISMAStats())
