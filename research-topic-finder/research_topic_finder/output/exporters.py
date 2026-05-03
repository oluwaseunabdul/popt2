"""Unified export manager."""

from pathlib import Path
from typing import Any

from ..models.dataclasses import AnalysisResult
from .json_export import JSONExporter
from .csv_export import CSVExporter
from .markdown_report import MarkdownExporter


class ExportManager:
    """Manage exports to multiple formats."""

    def __init__(self):
        """Initialize the export manager."""
        self.json_exporter = JSONExporter()
        self.csv_exporter = CSVExporter()
        self.markdown_exporter = MarkdownExporter()

    def export(
        self,
        result: AnalysisResult,
        output_dir: str | Path,
        formats: list[str] | None = None,
    ) -> dict[str, Any]:
        """
        Export results to specified formats.

        Args:
            result: AnalysisResult to export
            output_dir: Directory for output files
            formats: List of formats ['json', 'csv', 'markdown'] (default: all)

        Returns:
            Dictionary mapping format to file paths
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        if formats is None:
            formats = ["json", "csv", "markdown"]

        results = {}

        timestamp = f"{result.keyword.replace(' ', '_')[:30]}"

        if "json" in formats:
            json_path = output_dir / f"{timestamp}_analysis.json"
            results["json"] = self.json_exporter.export(result, json_path)

        if "csv" in formats:
            csv_files = self.csv_exporter.export(
                result, output_dir, prefix=timestamp
            )
            results["csv"] = csv_files

        if "markdown" in formats:
            md_path = output_dir / f"{timestamp}_report.md"
            results["markdown"] = self.markdown_exporter.export(result, md_path)

        return results

    def export_json(
        self, result: AnalysisResult, output_path: str | Path
    ) -> str:
        """Export to JSON only."""
        return self.json_exporter.export(result, output_path)

    def export_csv(
        self,
        result: AnalysisResult,
        output_dir: str | Path,
        prefix: str | None = None,
    ) -> dict[str, str]:
        """Export to CSV files only."""
        return self.csv_exporter.export(result, output_dir, prefix)

    def export_markdown(
        self, result: AnalysisResult, output_path: str | Path
    ) -> str:
        """Export to Markdown only."""
        return self.markdown_exporter.export(result, output_path)
