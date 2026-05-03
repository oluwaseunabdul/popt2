"""Semantic Scholar API client."""

from typing import Any
from datetime import datetime
import logging

from .base import BaseAPIClient

logger = logging.getLogger(__name__)


class SemanticScholarClient(BaseAPIClient):
    """Client for Semantic Scholar API (https://api.semanticscholar.org)."""

    name = "semanticscholar"
    base_url = "https://api.semanticscholar.org/graph/v1"

    def search(
        self, keyword: str, years: int, limit: int = 1000
    ) -> list[dict[str, Any]]:
        """
        Search Semantic Scholar for publications.

        Args:
            keyword: Search term
            years: Number of years to search back
            limit: Maximum results (S2 max is 100 per request)

        Returns:
            List of publication dictionaries
        """
        current_year = datetime.now().year
        from_year = current_year - years

        results = []
        offset = 0
        page_size = 100

        while len(results) < limit:
            url = f"{self.base_url}/paper/search"
            params = {
                "query": keyword,
                "year": f"{from_year}-{current_year}",
                "limit": page_size,
                "offset": offset,
                "fields": "title,authors,year,abstract,citationCount,publicationTypes,journal,url,externalIds",
            }

            data = self.fetch(url, params)
            if not data or "data" not in data:
                logger.warning(f"S2: No results at offset {offset}")
                break

            items = data["data"]
            if not items:
                break

            results.extend(items)
            offset += page_size

            # Check if we got fewer results than requested
            if len(items) < page_size:
                break

            # Safety limit - S2 has stricter rate limits
            if offset > 500:
                logger.info("S2: Reached offset limit, stopping pagination")
                break

        logger.info(f"S2: Retrieved {len(results)} publications")
        return results[:limit]

    def parse_result(self, data: dict[str, Any]) -> dict[str, Any]:
        """Parse Semantic Scholar result into standardized format."""
        # Extract authors
        authors = []
        if "authors" in data:
            for author in data["authors"]:
                if "name" in author:
                    authors.append(author["name"])

        # Get DOI from externalIds
        doi = None
        if "externalIds" in data and data["externalIds"]:
            doi = data["externalIds"].get("DOI")

        # Determine publication type
        pub_types = data.get("publicationTypes", [])
        if "Review" in pub_types:
            publication_type = "review"
        elif "JournalArticle" in pub_types:
            publication_type = "article"
        elif "Conference" in pub_types:
            publication_type = "article"
        else:
            publication_type = "article"

        # Get journal info
        journal = None
        if "journal" in data and data["journal"]:
            journal = data["journal"].get("name")

        return {
            "title": data.get("title", ""),
            "authors": authors,
            "year": data.get("year", 0),
            "doi": doi,
            "abstract": data.get("abstract"),
            "citations": data.get("citationCount", 0),
            "citation_year": datetime.now().year,
            "source": "semanticscholar",
            "publication_type": publication_type,
            "keywords": [],
            "journal": journal,
            "url": data.get("url"),
            "metadata": {"s2_paper_id": data.get("paperId")},
        }
