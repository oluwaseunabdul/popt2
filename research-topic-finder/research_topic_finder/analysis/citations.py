"""Citation velocity analysis."""

from datetime import datetime
import numpy as np

from ..models.dataclasses import Publication


class CitationAnalyzer:
    """Analyze citation patterns and velocities."""

    def compute_velocities(
        self, publications: list[Publication]
    ) -> list[Publication]:
        """
        Compute citation velocity (citations per year) for each paper.

        Args:
            publications: List of publications

        Returns:
            Same list with velocity added to metadata
        """
        current_year = datetime.now().year

        for pub in publications:
            # Calculate years since publication
            if pub.year > 0 and pub.year <= current_year:
                years_since_pub = max(1, current_year - pub.year + 1)
                
                # Citations per year
                velocity = pub.citations / years_since_pub
                
                # Store in metadata
                pub.metadata["citation_velocity"] = velocity
                pub.metadata["years_since_pub"] = years_since_pub

        return publications

    def identify_rising_papers(
        self,
        publications: list[Publication],
        top_n: int = 20,
        min_citations: int = 5,
        recency_weight: float = 0.3,
    ) -> list[Publication]:
        """
        Identify "rising" papers based on citation velocity and recency.

        Rising papers have high citation velocity AND are recent.

        Args:
            publications: List of publications with computed velocities
            top_n: Number of top papers to return
            min_citations: Minimum total citations required
            recency_weight: Weight given to recency (0-1)

        Returns:
            List of rising papers sorted by combined score
        """
        current_year = datetime.now().year
        scored_papers = []

        for pub in publications:
            if pub.citations < min_citations:
                continue

            velocity = pub.metadata.get("citation_velocity", 0)
            years_since = pub.metadata.get("years_since_pub", 1)

            # Recency score (newer papers get higher scores)
            recency_score = 1.0 / (years_since + 1)

            # Normalize velocity score (log scale to handle outliers)
            velocity_score = np.log1p(velocity)

            # Combined score
            combined_score = (
                (1 - recency_weight) * velocity_score + recency_weight * recency_score * 10
            )

            scored_papers.append((pub, combined_score))

        # Sort by score descending
        scored_papers.sort(key=lambda x: x[1], reverse=True)

        return [pub for pub, score in scored_papers[:top_n]]

    def compute_cluster_citation_momentum(
        self, publications: list[Publication]
    ) -> float:
        """
        Compute citation momentum for a group of papers.

        Momentum = average velocity of papers from last 3 years

        Args:
            publications: List of publications

        Returns:
            Citation momentum score
        """
        current_year = datetime.now().year
        recent_papers = [
            p for p in publications
            if p.year >= current_year - 3 and p.year <= current_year
        ]

        if not recent_papers:
            return 0.0

        velocities = [
            p.metadata.get("citation_velocity", 0)
            for p in recent_papers
        ]

        return float(np.mean(velocities))

    def get_citation_distribution(
        self, publications: list[Publication]
    ) -> dict[str, float]:
        """
        Get citation statistics for a set of papers.

        Args:
            publications: List of publications

        Returns:
            Dictionary with citation statistics
        """
        citations = [p.citations for p in publications]

        if not citations:
            return {
                "mean": 0.0,
                "median": 0.0,
                "std": 0.0,
                "max": 0,
                "min": 0,
                "total": 0,
            }

        return {
            "mean": float(np.mean(citations)),
            "median": float(np.median(citations)),
            "std": float(np.std(citations)),
            "max": int(max(citations)),
            "min": int(min(citations)),
            "total": int(sum(citations)),
        }
