"""API client modules."""

from .base import BaseAPIClient
from .openalex import OpenAlexClient
from .crossref import CrossrefClient
from .semanticscholar import SemanticScholarClient
from .router import APIRouter

__all__ = [
    "BaseAPIClient",
    "OpenAlexClient",
    "CrossrefClient",
    "SemanticScholarClient",
    "APIRouter",
]
