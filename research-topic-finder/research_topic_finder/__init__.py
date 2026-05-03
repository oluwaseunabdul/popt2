"""
Research Topic Finder - Identify emerging research topics for systematic reviews.

This package provides tools to analyze publication trends, citation patterns,
and topic clusters using open APIs (OpenAlex, Crossref, Semantic Scholar).
"""

__version__ = "0.1.0"
__author__ = "Research Topic Finder Contributors"

from .models.dataclasses import Publication, TopicCluster, ReviewCandidate, AnalysisResult
from .api.router import APIRouter
from .analysis.trends import TrendAnalyzer
from .analysis.citations import CitationAnalyzer
from .analysis.keywords import KeywordExtractor
from .analysis.clustering import TopicClusterer
from .scoring.topic_scorer import TopicScorer
from .utils.deduplication import Deduplicator
from .output.exporters import ExportManager

__all__ = [
    "TopicFinder",
    "Publication",
    "TopicCluster",
    "ReviewCandidate",
    "AnalysisResult",
]


class TopicFinder:
    """Main class for finding emerging research topics."""

    def __init__(
        self,
        keyword: str,
        years: int = 10,
        min_papers_per_cluster: int = 5,
        api_timeout: float = 30.0,
    ):
        """
        Initialize the TopicFinder.

        Args:
            keyword: Search keyword or phrase
            years: Number of years to analyze (default: 10)
            min_papers_per_cluster: Minimum papers required to form a cluster
            api_timeout: Timeout for API requests in seconds
        """
        self.keyword = keyword
        self.years = years
        self.min_papers_per_cluster = min_papers_per_cluster
        self.api_timeout = api_timeout

        self.api_router = APIRouter(timeout=api_timeout)
        self.deduplicator = Deduplicator()
        self.trend_analyzer = TrendAnalyzer()
        self.citation_analyzer = CitationAnalyzer()
        self.keyword_extractor = KeywordExtractor()
        self.clusterer = TopicClusterer(min_samples=min_papers_per_cluster)
        self.scorer = TopicScorer()
        self.exporter = ExportManager()

    def analyze(self) -> AnalysisResult:
        """
        Run the full analysis pipeline.

        Returns:
            AnalysisResult containing all analysis outputs
        """
        # Step 1: Fetch publications from multiple APIs
        publications = self.api_router.fetch_publications(
            keyword=self.keyword, years=self.years
        )

        # Step 2: Deduplicate records
        unique_publications, dedup_stats = self.deduplicator.deduplicate(publications)

        # Step 3: Analyze publication trends
        yearly_counts = self.trend_analyzer.compute_yearly_counts(unique_publications)
        growth_trend = self.trend_analyzer.compute_growth_trend(yearly_counts)

        # Step 4: Compute citation velocities
        publications_with_velocity = self.citation_analyzer.compute_velocities(
            unique_publications
        )
        rising_papers = self.citation_analyzer.identify_rising_papers(
            publications_with_velocity
        )

        # Step 5: Extract keywords and cluster topics
        keyword_matrix = self.keyword_extractor.extract_keywords(unique_publications)
        clusters = self.clusterer.cluster_topics(
            unique_publications, keyword_matrix
        )

        # Step 6: Score each cluster
        scored_clusters = self.scorer.score_clusters(
            clusters, yearly_counts, publications_with_velocity
        )

        # Step 7: Identify under-reviewed clusters
        review_candidates = self.scorer.identify_review_candidates(
            scored_clusters, unique_publications
        )

        # Build result
        result = AnalysisResult(
            keyword=self.keyword,
            years=self.years,
            publications=unique_publications,
            yearly_counts=yearly_counts,
            growth_trend=growth_trend,
            rising_papers=rising_papers,
            clusters=scored_clusters,
            review_candidates=review_candidates,
            prisma_stats=dedup_stats,
        )

        return result

    def export_results(
        self, result: AnalysisResult, output_dir: str, formats: list[str] | None = None
    ) -> dict[str, str]:
        """
        Export results to specified formats.

        Args:
            result: AnalysisResult from analyze()
            output_dir: Directory to save output files
            formats: List of formats ['json', 'csv', 'markdown'] (default: all)

        Returns:
            Dictionary mapping format to file path
        """
        return self.exporter.export(result, output_dir, formats)
