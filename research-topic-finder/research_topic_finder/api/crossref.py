"""Crossref API client."""

from typing import Any
from datetime import datetime
import logging

from .base import BaseAPIClient

logger = logging.getLogger(__name__)


class CrossrefClient(BaseAPIClient):
    """Client for Crossref API (https://github.com/CrossRef/rest-api-doc)."""

    name = "crossref"
    base_url = "https://api.crossref.org"

    def search(
        self, keyword: str, years: int, limit: int = 1000
    ) -> list[dict[str, Any]]:
        """
        Search Crossref for publications.

        Args:
            keyword: Search term
            years: Number of years to search back
            limit: Maximum results

        Returns:
            List of publication dictionaries
        """
        current_year = datetime.now().year
        from_year = current_year - years

        results = []
        rows = 100
        offset = 0

        while len(results) < limit:
            url = f"{self.base_url}/works"
            params = {
                "query.title": keyword,
                "from_pub_date": f"{from_year}-01-01",
                "until_pub_date": f"{current_year}-12-31",
                "rows": rows,
                "offset": offset,
                "select": "DOI,title,author,published-print,published-online,abstract,is-referenced-by-count,type,container-title,URL",
            }

            data = self.fetch(url, params)
            if not data or "message" not in data:
                logger.warning(f"Crossref: No results at offset {offset}")
                break

            items = data["message"].get("items", [])
            if not items:
                break

            results.extend(items)
            offset += rows

            # Check if we got fewer results than requested
            if len(items) < rows:
                break

            # Safety limit
            if offset > 1000:
                logger.info("Crossref: Reached offset limit, stopping pagination")
                break

        logger.info(f"Crossref: Retrieved {len(results)} publications")
        return results[:limit]

    def parse_result(self, data: dict[str, Any]) -> dict[str, Any]:
        """Parse Crossref result into standardized format."""
        # Extract authors
        authors = []
        if "author" in data:
            for author in data["author"]:
                if "given" in author and "family" in author:
                    authors.append(f"{author['given']} {author['family']}")
                elif "name" in author:
                    authors.append(author["name"])

        # Get publication year
        year = 0
        if "published-print" in data and data["published-print"]:
            year = data["published-print"].get("date-parts", [[0]])[0][0]
        elif "published-online" in data and data["published-online"]:
            year = data["published-online"].get("date-parts", [[0]])[0][0]

        # Extract abstract (may be base64 encoded)
        abstract = None
        if "abstract" in data:
            abstract = data["abstract"]
            # Crossref sometimes returns base64 encoded abstracts
            if abstract.startswith("JCI"):
                try:
                    import base64
                    abstract = base64.b64decode(abstract).decode("utf-8")
                except Exception:
                    abstract = None

        # Determine publication type
        pub_type = data.get("type", "")
        if pub_type == "journal-article":
            publication_type = "article"
        elif pub_type == "journal-issue":
            publication_type = "article"
        elif pub_type == "proceedings-article":
            publication_type = "article"
        elif pub_type == "book-chapter":
            publication_type = "chapter"
        elif pub_type == "review":
            publication_type = "review"
        else:
            publication_type = "article"

        # Get journal/container title
        journal = None
        if "container-title" in data and data["container-title"]:
            journal = data["container-title"][0] if isinstance(data["container-title"], list) else data["container-title"]

        return {
            "title": data.get("title", [""])[0] if isinstance(data.get("title"), list) else data.get("title", ""),
            "authors": authors,
            "year": year,
            "doi": data.get("DOI"),
            "abstract": abstract,
            "citations": data.get("is-referenced-by-count", 0),
            "citation_year": datetime.now().year,
            "source": "crossref",
            "publication_type": publication_type,
            "keywords": [],
            "journal": journal,
            "url": data.get("URL"),
            "metadata": {"crossref_doi": data.get("DOI")},
        }
