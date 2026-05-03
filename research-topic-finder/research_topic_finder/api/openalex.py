"""OpenAlex API client."""

from typing import Any
from datetime import datetime
import logging

from .base import BaseAPIClient

logger = logging.getLogger(__name__)


class OpenAlexClient(BaseAPIClient):
    """Client for OpenAlex API (https://docs.openalex.org)."""

    name = "openalex"
    base_url = "https://api.openalex.org"

    def search(
        self, keyword: str, years: int, limit: int = 1000
    ) -> list[dict[str, Any]]:
        """
        Search OpenAlex for publications.

        Args:
            keyword: Search term
            years: Number of years to search back
            limit: Maximum results (OpenAlex max per page is 200)

        Returns:
            List of publication dictionaries
        """
        current_year = datetime.now().year
        from_year = current_year - years

        results = []
        per_page = 200
        page = 1

        # Build search query - search in title and abstract
        search_query = f"title.search:{keyword} OR abstract.search:{keyword}"

        while len(results) < limit:
            url = f"{self.base_url}/works"
            params = {
                "search": search_query,
                "from_publication_date": f"{from_year}-01-01",
                "to_publication_date": f"{current_year}-12-31",
                "per_page": per_page,
                "page": page,
                "select": "id,title,authorships,publication_year,doi,abstract_inverted_index,cited_by_count,type,journal,keywords,locations",
            }

            data = self.fetch(url, params)
            if not data or "results" not in data:
                logger.warning(f"OpenAlex: No results on page {page}")
                break

            results.extend(data["results"])

            # Check if there are more pages
            if len(data["results"]) < per_page:
                break

            page += 1

            # Safety limit to avoid excessive API calls
            if page > 10:
                logger.info("OpenAlex: Reached page limit, stopping pagination")
                break

        logger.info(f"OpenAlex: Retrieved {len(results)} publications")
        return results[:limit]

    def parse_result(self, data: dict[str, Any]) -> dict[str, Any]:
        """Parse OpenAlex result into standardized format."""
        # Extract authors
        authors = []
        if "authorships" in data:
            for authorship in data["authorships"]:
                if "author" in authorship and "display_name" in authorship["author"]:
                    authors.append(authorship["author"]["display_name"])

        # Reconstruct abstract from inverted index
        abstract = None
        if "abstract_inverted_index" in data and data["abstract_inverted_index"]:
            abstract = self._reconstruct_abstract(data["abstract_inverted_index"])

        # Determine publication type
        pub_type = data.get("type", "article")
        if pub_type == "review":
            publication_type = "review"
        else:
            publication_type = "article"

        # Get journal name
        journal = None
        if "journal" in data and data["journal"]:
            journal = data["journal"].get("display_name")

        # Extract keywords if available
        keywords = []
        if "keywords" in data and data["keywords"]:
            keywords = [kw["display_name"] for kw in data["keywords"][:10]]

        return {
            "title": data.get("title", ""),
            "authors": authors,
            "year": data.get("publication_year", 0),
            "doi": data.get("doi"),
            "abstract": abstract,
            "citations": data.get("cited_by_count", 0),
            "citation_year": datetime.now().year,
            "source": "openalex",
            "publication_type": publication_type,
            "keywords": keywords,
            "journal": journal,
            "url": data.get("id"),
            "metadata": {"openalex_id": data.get("id")},
        }

    def _reconstruct_abstract(self, inverted_index: dict[str, list[int]]) -> str:
        """Reconstruct abstract from OpenAlex inverted index."""
        if not inverted_index:
            return ""

        # Create word-position mapping
        word_positions = {}
        for word, positions in inverted_index.items():
            for pos in positions:
                word_positions[pos] = word

        # Sort by position and join
        sorted_words = [word_positions[i] for i in sorted(word_positions.keys())]
        return " ".join(sorted_words)
