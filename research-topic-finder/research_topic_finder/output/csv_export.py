"""CSV export functionality."""

import csv
from pathlib import Path
from datetime import datetime

from ..models.dataclasses import AnalysisResult, Publication, TopicCluster, ReviewCandidate


class CSVExporter:
    """Export analysis results to CSV format."""

    def export(
        self,
        result: AnalysisResult,
        output_dir: str | Path,
        prefix: str | None = None,
    ) -> dict[str, str]:
        """
        Export results to multiple CSV files.

        Creates separate files for:
        - publications.csv
        - clusters.csv
        - review_candidates.csv

        Args:
            result: AnalysisResult to export
            output_dir: Directory for output files
            prefix: Optional filename prefix

        Returns:
            Dictionary mapping file type to path
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        if prefix is None:
            prefix = f"results_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        files = {}

        # Export publications
        pubs_path = output_dir / f"{prefix}_publications.csv"
        self._export_publications(result.publications, pubs_path)
        files["publications"] = str(pubs_path)

        # Export clusters
        clusters_path = output_dir / f"{prefix}_clusters.csv"
        self._export_clusters(result.clusters, clusters_path)
        files["clusters"] = str(clusters_path)

        # Export review candidates
        candidates_path = output_dir / f"{prefix}_review_candidates.csv"
        self._export_review_candidates(result.review_candidates, candidates_path)
        files["review_candidates"] = str(candidates_path)

        return files

    def _export_publications(
        self, publications: list[Publication], output_path: Path
    ) -> None:
        """Export publications to CSV."""
        fieldnames = [
            "title",
            "authors",
            "year",
            "doi",
            "citations",
            "publication_type",
            "journal",
            "source",
            "url",
        ]

        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
            writer.writeheader()

            for pub in publications:
                row = {
                    "title": pub.title,
                    "authors": "; ".join(pub.authors),
                    "year": pub.year,
                    "doi": pub.doi or "",
                    "citations": pub.citations,
                    "publication_type": pub.publication_type,
                    "journal": pub.journal or "",
                    "source": pub.source,
                    "url": pub.url or "",
                }
                writer.writerow(row)

    def _export_clusters(
        self, clusters: list[TopicCluster], output_path: Path
    ) -> None:
        """Export clusters to CSV."""
        fieldnames = [
            "cluster_id",
            "label",
            "status",
            "size",
            "avg_citations",
            "avg_year",
            "growth_rate",
            "citation_momentum",
            "score",
            "keywords",
        ]

        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()

            for cluster in clusters:
                row = {
                    "cluster_id": cluster.cluster_id,
                    "label": cluster.label,
                    "status": cluster.status,
                    "size": cluster.size,
                    "avg_citations": round(cluster.avg_citations, 2),
                    "avg_year": round(cluster.avg_year, 1),
                    "growth_rate": round(cluster.growth_rate, 4),
                    "citation_momentum": round(cluster.citation_momentum, 2),
                    "score": round(cluster.score, 4),
                    "keywords": "; ".join(cluster.keywords[:10]),
                }
                writer.writerow(row)

    def _export_review_candidates(
        self, candidates: list[ReviewCandidate], output_path: Path
    ) -> None:
        """Export review candidates to CSV."""
        fieldnames = [
            "rank",
            "topic",
            "cluster_id",
            "priority_score",
            "recent_paper_count",
            "review_count",
            "review_ratio",
            "growth_rate",
            "citation_momentum",
            "suggested_question",
            "keywords",
            "rationale",
        ]

        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()

            for rank, candidate in enumerate(candidates, 1):
                row = {
                    "rank": rank,
                    "topic": candidate.topic,
                    "cluster_id": candidate.cluster_id,
                    "priority_score": round(candidate.priority_score, 4),
                    "recent_paper_count": candidate.recent_paper_count,
                    "review_count": candidate.review_count,
                    "review_ratio": round(candidate.review_ratio, 4),
                    "growth_rate": round(candidate.growth_rate, 4),
                    "citation_momentum": round(candidate.citation_momentum, 2),
                    "suggested_question": candidate.suggested_question,
                    "keywords": "; ".join(candidate.keywords),
                    "rationale": candidate.rationale,
                }
                writer.writerow(row)
