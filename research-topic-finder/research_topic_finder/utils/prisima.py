"""PRISMA flow tracking and reporting."""

from ..models.dataclasses import PRISMAStats, AnalysisResult


class PRISMATracker:
    """Track and report PRISMA flow diagram statistics."""

    def __init__(self):
        """Initialize the PRISMA tracker."""
        self.stats = PRISMAStats()

    def update_from_stats(self, stats: PRISMAStats) -> None:
        """Update internal stats from external source."""
        self.stats = stats

    def generate_flow_text(self) -> str:
        """Generate text representation of PRISMA flow."""
        s = self.stats
        
        lines = [
            "PRISMA Flow Diagram Summary",
            "=" * 40,
            "",
            "IDENTIFICATION",
            f"  Records identified from OpenAlex: {s.identified_openalex}",
            f"  Records identified from Crossref: {s.identified_crossref}",
            f"  Records identified from Semantic Scholar: {s.identified_semantic_scholar}",
            f"  Total records identified: {s.total_identified}",
            "",
            "SCREENING",
            f"  Duplicates removed: {s.duplicates_removed}",
            f"  Records screened: {s.screened}",
            f"  Records excluded during screening: {s.excluded_screening}",
            "",
            "ELIGIBILITY",
            f"  Full-text articles assessed: {s.full_text_assessed}",
            f"  Full-text articles excluded: {s.excluded_full_text}",
            "",
            "INCLUDED",
            f"  Studies included in analysis: {s.included}",
        ]
        
        return "\n".join(lines)

    def generate_markdown_table(self) -> str:
        """Generate Markdown table of PRISMA statistics."""
        s = self.stats
        
        table = [
            "| Stage | Count |",
            "|-------|-------|",
            f"| **Records Identified** | |",
            f"| OpenAlex | {s.identified_openalex} |",
            f"| Crossref | {s.identified_crossref} |",
            f"| Semantic Scholar | {s.identified_semantic_scholar} |",
            f"| **Total Identified** | **{s.total_identified}** |",
            f"| Duplicates Removed | {s.duplicates_removed} |",
            f"| **Records Screened** | **{s.screened}** |",
            f"| Excluded During Screening | {s.excluded_screening} |",
            f"| Full-Text Assessed | {s.full_text_assessed} |",
            f"| Excluded Full-Text | {s.excluded_full_text} |",
            f"| **Included in Analysis** | **{s.included}** |",
        ]
        
        return "\n".join(table)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return self.stats.to_dict()


def generate_prisima_summary(result: AnalysisResult) -> str:
    """
    Generate a complete PRISMA summary from analysis results.

    Args:
        result: AnalysisResult object

    Returns:
        Formatted PRISMA summary string
    """
    tracker = PRISMATracker()
    tracker.update_from_stats(result.prisma_stats)
    
    # Set included count to total publications analyzed
    tracker.stats.included = len(result.publications)
    tracker.stats.full_text_assessed = len(result.publications)
    
    return tracker.generate_flow_text()
