"""Topic scoring and review candidate identification."""

from datetime import datetime
import numpy as np

from ..models.dataclasses import (
    Publication,
    TopicCluster,
    ReviewCandidate,
)


class TopicScorer:
    """Score topic clusters and identify review candidates."""

    def __init__(
        self,
        hot_growth_threshold: float = 0.2,
        declining_threshold: float = -0.1,
        min_review_ratio: float = 0.1,
        recency_years: int = 3,
    ):
        """
        Initialize the topic scorer.

        Args:
            hot_growth_threshold: Growth rate threshold for "hot" status
            declining_threshold: Growth rate threshold for "declining" status
            min_review_ratio: Minimum review ratio to consider a topic well-reviewed
            recency_years: Number of recent years to consider
        """
        self.hot_growth_threshold = hot_growth_threshold
        self.declining_threshold = declining_threshold
        self.min_review_ratio = min_review_ratio
        self.recency_years = recency_years

    def score_clusters(
        self,
        clusters: list[TopicCluster],
        yearly_counts: dict[int, int],
        publications: list[Publication],
    ) -> list[TopicCluster]:
        """
        Score each cluster and assign status (hot/stable/declining).

        Args:
            clusters: List of topic clusters
            yearly_counts: Overall yearly publication counts
            publications: All publications

        Returns:
            Clusters with scores and status assigned
        """
        current_year = datetime.now().year

        for cluster in clusters:
            # Compute growth rate from cluster publications
            pub_years = [p.year for p in cluster.publications if p.year > 0]
            if len(pub_years) < 2:
                cluster.growth_rate = 0.0
            else:
                # Simple growth rate: compare recent vs older
                mid_year = int(np.median(pub_years))
                older_count = sum(1 for y in pub_years if y <= mid_year)
                newer_count = sum(1 for y in pub_years if y > mid_year)
                
                if older_count > 0:
                    cluster.growth_rate = (newer_count - older_count) / older_count
                else:
                    cluster.growth_rate = 0.0

            # Compute citation momentum
            recent_pubs = [
                p for p in cluster.publications
                if p.year >= current_year - self.recency_years
            ]
            
            if recent_pubs:
                velocities = [
                    p.metadata.get("citation_velocity", p.citations)
                    for p in recent_pubs
                ]
                cluster.citation_momentum = float(np.mean(velocities))
            else:
                cluster.citation_momentum = 0.0

            # Calculate composite score
            cluster.score = self._compute_cluster_score(cluster)

            # Assign status
            cluster.status = self._assign_status(cluster)

        return clusters

    def _compute_cluster_score(self, cluster: TopicCluster) -> float:
        """Compute composite score for a cluster."""
        # Normalize components
        growth_component = np.clip(cluster.growth_rate, -1, 2)  # Cap at 200% growth
        momentum_component = np.log1p(cluster.citation_momentum) / 5  # Normalize
        size_component = np.log1p(cluster.size) / 10  # Normalize by cluster size
        
        # Weighted combination
        score = (
            0.4 * growth_component +
            0.35 * momentum_component +
            0.15 * size_component +
            0.1 * (cluster.avg_citations / 100)  # Normalize citations
        )
        
        return float(np.clip(score, 0, 10))

    def _assign_status(self, cluster: TopicCluster) -> str:
        """Assign hot/stable/declining status based on metrics."""
        if cluster.growth_rate >= self.hot_growth_threshold:
            return "hot"
        elif cluster.growth_rate <= self.declining_threshold:
            return "declining"
        else:
            return "stable"

    def identify_review_candidates(
        self,
        clusters: list[TopicCluster],
        publications: list[Publication],
        min_recent_papers: int = 10,
    ) -> list[ReviewCandidate]:
        """
        Identify under-reviewed clusters as systematic review candidates.

        Args:
            clusters: Scored topic clusters
            publications: All publications
            min_recent_papers: Minimum recent papers required

        Returns:
            List of review candidates ranked by priority
        """
        current_year = datetime.now().year
        candidates = []

        for cluster in clusters:
            # Count recent papers and reviews in this cluster
            recent_pubs = [
                p for p in cluster.publications
                if p.year >= current_year - self.recency_years
            ]

            if len(recent_pubs) < min_recent_papers:
                continue

            review_count = sum(
                1 for p in recent_pubs
                if p.publication_type == "review"
            )

            total_recent = len(recent_pubs)
            review_ratio = review_count / total_recent if total_recent > 0 else 0

            # Skip well-reviewed topics
            if review_ratio >= self.min_review_ratio:
                continue

            # Calculate priority score
            priority_score = self._calculate_priority_score(
                cluster=cluster,
                recent_paper_count=total_recent,
                review_count=review_count,
                review_ratio=review_ratio,
            )

            # Generate suggested review question
            suggested_question = self._generate_review_question(cluster)

            # Generate rationale
            rationale = self._generate_rationale(
                cluster=cluster,
                recent_paper_count=total_recent,
                review_count=review_count,
                review_ratio=review_ratio,
            )

            candidate = ReviewCandidate(
                topic=cluster.label,
                cluster_id=cluster.cluster_id,
                recent_paper_count=total_recent,
                review_count=review_count,
                review_ratio=review_ratio,
                growth_rate=cluster.growth_rate,
                citation_momentum=cluster.citation_momentum,
                priority_score=priority_score,
                suggested_question=suggested_question,
                keywords=cluster.keywords[:10],
                rationale=rationale,
            )

            candidates.append(candidate)

        # Sort by priority score descending
        candidates.sort(key=lambda c: c.priority_score, reverse=True)

        return candidates

    def _calculate_priority_score(
        self,
        cluster: TopicCluster,
        recent_paper_count: int,
        review_count: int,
        review_ratio: float,
    ) -> float:
        """Calculate priority score for a review candidate."""
        # High priority: many recent papers, few reviews, high growth, high momentum
        volume_score = np.log1p(recent_paper_count) / 5
        gap_score = 1 - review_ratio  # Higher when fewer reviews
        growth_score = np.clip(cluster.growth_rate + 0.5, 0, 1)  # Shift to positive
        momentum_score = np.log1p(cluster.citation_momentum) / 5

        priority = (
            0.25 * volume_score +
            0.35 * gap_score +
            0.25 * growth_score +
            0.15 * momentum_score
        )

        return float(np.clip(priority * 10, 0, 10))

    def _generate_review_question(self, cluster: TopicCluster) -> str:
        """Generate a suggested systematic review question."""
        keywords = cluster.keywords[:5]
        if not keywords:
            return f"What is the current state of research on {cluster.label}?"

        topic = " ".join(keywords[:3]).lower()
        
        templates = [
            f"What are the effects of {topic} on health outcomes?",
            f"How effective is {topic} compared to alternative approaches?",
            f"What are the barriers and facilitators to implementing {topic}?",
            f"What is the current evidence base for {topic}?",
            f"How has {topic} evolved over the past decade?",
        ]

        # Choose template based on cluster characteristics
        if cluster.status == "hot":
            return templates[4]  # Evolution question for hot topics
        elif cluster.growth_rate > 0.3:
            return templates[0]  # Effects question for fast-growing topics
        else:
            return templates[3]  # General evidence question

    def _generate_rationale(
        self,
        cluster: TopicCluster,
        recent_paper_count: int,
        review_count: int,
        review_ratio: float,
    ) -> str:
        """Generate rationale for why this is a good review candidate."""
        parts = []

        # Volume argument
        parts.append(
            f"This topic has {recent_paper_count} recent publications "
            f"(last {self.recency_years} years)"
        )

        # Gap argument
        if review_count == 0:
            parts.append("with NO existing review articles")
        else:
            parts.append(f"but only {review_count} review articles ({review_ratio:.1%})")

        # Trend argument
        if cluster.status == "hot":
            parts.append(f". The topic is HOT with {cluster.growth_rate:.1%} growth")
        elif cluster.status == "stable":
            parts.append(". The topic shows stable publication activity")
        else:
            parts.append(f". Publication activity is declining ({cluster.growth_rate:.1%})")

        # Momentum argument
        if cluster.citation_momentum > 5:
            parts.append(f". High citation momentum ({cluster.citation_momentum:.1f} cites/year)")

        return "".join(parts) + "."
