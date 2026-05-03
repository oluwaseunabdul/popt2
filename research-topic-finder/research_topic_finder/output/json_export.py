"""JSON export functionality."""

import json
from pathlib import Path
from datetime import datetime

from ..models.dataclasses import AnalysisResult


class JSONExporter:
    """Export analysis results to JSON format."""

    def export(self, result: AnalysisResult, output_path: str | Path) -> str:
        """
        Export results to JSON file.

        Args:
            result: AnalysisResult to export
            output_path: Path to output file

        Returns:
            Path to created file
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Convert to dict and add metadata
        data = result.to_dict()
        data["export_metadata"] = {
            "exported_at": datetime.now().isoformat(),
            "format": "json",
            "version": "1.0",
        }

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, default=str)

        return str(output_path)

    def export_minimal(self, result: AnalysisResult, output_path: str | Path) -> str:
        """
        Export a minimal JSON with just key findings.

        Args:
            result: AnalysisResult to export
            output_path: Path to output file

        Returns:
            Path to created file
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        data = {
            "keyword": result.keyword,
            "years": result.years,
            "total_publications": len(result.publications),
            "yearly_counts": result.yearly_counts,
            "growth_trend": result.growth_trend,
            "rising_papers_count": len(result.rising_papers),
            "clusters": [
                {
                    "id": c.cluster_id,
                    "label": c.label,
                    "status": c.status,
                    "size": c.size,
                    "score": c.score,
                    "keywords": c.keywords[:5],
                }
                for c in result.clusters
            ],
            "review_candidates": [
                {
                    "topic": c.topic,
                    "priority_score": c.priority_score,
                    "suggested_question": c.suggested_question,
                }
                for c in result.review_candidates[:10]
            ],
            "prisma": result.prisma_stats.to_dict(),
            "exported_at": datetime.now().isoformat(),
        }

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

        return str(output_path)
