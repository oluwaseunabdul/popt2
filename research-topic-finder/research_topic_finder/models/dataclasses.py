"""Data models for Research Topic Finder."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class Publication:
    """Represents a single publication record."""

    title: str
    authors: list[str]
    year: int
    doi: str | None = None
    abstract: str | None = None
    citations: int = 0
    citation_year: int | None = None  # Year citations were counted
    source: str = ""  # Which API provided this record
    publication_type: str = "article"  # article, review, book, etc.
    keywords: list[str] = field(default_factory=list)
    journal: str | None = None
    url: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __hash__(self):
        return hash((self.title, self.year, tuple(sorted(self.authors))))

    def __eq__(self, other):
        if not isinstance(other, Publication):
            return False
        return (
            self.title == other.title
            and self.year == other.year
            and set(self.authors) == set(other.authors)
        )


@dataclass
class TopicCluster:
    """Represents a cluster of related research topics."""

    cluster_id: int
    keywords: list[str]
    publications: list[Publication]
    size: int
    avg_citations: float
    avg_year: float
    growth_rate: float  # Publication growth rate
    citation_momentum: float  # Citation velocity trend
    label: str = ""  # Auto-generated topic label
    status: str = "unknown"  # hot, stable, declining
    score: float = 0.0

    def to_dict(self) -> dict:
        return {
            "cluster_id": self.cluster_id,
            "keywords": self.keywords,
            "size": self.size,
            "avg_citations": self.avg_citations,
            "avg_year": self.avg_year,
            "growth_rate": self.growth_rate,
            "citation_momentum": self.citation_momentum,
            "label": self.label,
            "status": self.status,
            "score": self.score,
            "publication_count": len(self.publications),
        }


@dataclass
class ReviewCandidate:
    """A potential systematic review topic."""

    topic: str
    cluster_id: int
    recent_paper_count: int
    review_count: int
    review_ratio: float  # reviews / total papers
    growth_rate: float
    citation_momentum: float
    priority_score: float
    suggested_question: str
    keywords: list[str]
    rationale: str

    def to_dict(self) -> dict:
        return {
            "topic": self.topic,
            "cluster_id": self.cluster_id,
            "recent_paper_count": self.recent_paper_count,
            "review_count": self.review_count,
            "review_ratio": self.review_ratio,
            "growth_rate": self.growth_rate,
            "citation_momentum": self.citation_momentum,
            "priority_score": self.priority_score,
            "suggested_question": self.suggested_question,
            "keywords": self.keywords,
            "rationale": self.rationale,
        }


@dataclass
class PRISMAStats:
    """PRISMA flow diagram statistics."""

    identified_openalex: int = 0
    identified_crossref: int = 0
    identified_semantic_scholar: int = 0
    total_identified: int = 0
    duplicates_removed: int = 0
    screened: int = 0
    excluded_screening: int = 0
    full_text_assessed: int = 0
    excluded_full_text: int = 0
    included: int = 0

    def to_dict(self) -> dict:
        return {
            "identified": {
                "openalex": self.identified_openalex,
                "crossref": self.identified_crossref,
                "semantic_scholar": self.identified_semantic_scholar,
                "total": self.total_identified,
            },
            "duplicates_removed": self.duplicates_removed,
            "screened": self.screened,
            "excluded_screening": self.excluded_screening,
            "full_text_assessed": self.full_text_assessed,
            "excluded_full_text": self.excluded_full_text,
            "included": self.included,
        }


@dataclass
class AnalysisResult:
    """Complete analysis results."""

    keyword: str
    years: int
    publications: list[Publication]
    yearly_counts: dict[int, int]
    growth_trend: dict[str, Any]
    rising_papers: list[Publication]
    clusters: list[TopicCluster]
    review_candidates: list[ReviewCandidate]
    prisma_stats: PRISMAStats

    def get_review_candidates(
        self, min_priority: float = 0.0
    ) -> list[ReviewCandidate]:
        """Get ranked review candidates above minimum priority."""
        candidates = [c for c in self.review_candidates if c.priority_score >= min_priority]
        return sorted(candidates, key=lambda x: x.priority_score, reverse=True)

    def to_dict(self) -> dict:
        return {
            "keyword": self.keyword,
            "years": self.years,
            "summary": {
                "total_publications": len(self.publications),
                "yearly_counts": self.yearly_counts,
                "growth_trend": self.growth_trend,
                "rising_papers_count": len(self.rising_papers),
                "clusters_count": len(self.clusters),
                "review_candidates_count": len(self.review_candidates),
            },
            "yearly_counts": self.yearly_counts,
            "growth_trend": self.growth_trend,
            "rising_papers": [
                {"title": p.title, "year": p.year, "citations": p.citations}
                for p in self.rising_papers[:20]  # Top 20
            ],
            "clusters": [c.to_dict() for c in self.clusters],
            "review_candidates": [c.to_dict() for c in self.review_candidates],
            "prisma": self.prisma_stats.to_dict(),
        }
