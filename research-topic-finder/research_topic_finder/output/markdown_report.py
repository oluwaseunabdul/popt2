"""Markdown report generation."""

from pathlib import Path
from datetime import datetime

from ..models.dataclasses import AnalysisResult


class MarkdownExporter:
    """Generate Markdown reports from analysis results."""

    def export(
        self, result: AnalysisResult, output_path: str | Path
    ) -> str:
        """
        Generate a comprehensive Markdown report.

        Args:
            result: AnalysisResult to export
            output_path: Path to output file

        Returns:
            Path to created file
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        lines = []

        # Title and metadata
        lines.extend(self._generate_header(result))

        # Executive summary
        lines.extend(self._generate_executive_summary(result))

        # Publication trends
        lines.extend(self._generate_trends_section(result))

        # Rising papers
        lines.extend(self._generate_rising_papers(result))

        # Topic clusters
        lines.extend(self._generate_clusters_section(result))

        # Review candidates
        lines.extend(self._generate_candidates_section(result))

        # PRISMA flow
        lines.extend(self._generate_prisma_section(result))

        # Footer
        lines.extend(self._generate_footer())

        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        return str(output_path)

    def _generate_header(self, result: AnalysisResult) -> list[str]:
        """Generate report header."""
        return [
            f"# Research Topic Analysis Report",
            "",
            f"**Search Query:** `{result.keyword}`",
            f"**Time Period:** Last {result.years} years",
            f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            "",
            "---",
            "",
        ]

    def _generate_executive_summary(self, result: AnalysisResult) -> list[str]:
        """Generate executive summary."""
        hot_clusters = sum(1 for c in result.clusters if c.status == "hot")
        stable_clusters = sum(1 for c in result.clusters if c.status == "stable")
        declining_clusters = sum(1 for c in result.clusters if c.status == "declining")

        return [
            "## Executive Summary",
            "",
            f"This analysis identified **{len(result.publications)} publications** "
            f"related to \"{result.keyword}\" over the past {result.years} years.",
            "",
            "### Key Findings",
            "",
            f"- **Topic Clusters:** {len(result.clusters)} distinct research fronts identified",
            f"  - 🔴 Hot topics: {hot_clusters}",
            f"  - 🟡 Stable topics: {stable_clusters}",
            f"  - 🟢 Declining topics: {declining_clusters}",
            f"- **Rising Papers:** {len(result.rising_papers)} high-velocity papers identified",
            f"- **Review Candidates:** {len(result.review_candidates)} under-reviewed topics flagged",
            "",
        ]

    def _generate_trends_section(self, result: AnalysisResult) -> list[str]:
        """Generate publication trends section."""
        lines = [
            "## Publication Trends",
            "",
            "### Yearly Publication Counts",
            "",
            "| Year | Publications |",
            "|------|-------------|",
        ]

        for year, count in sorted(result.yearly_counts.items()):
            bar = "█" * min(count // max(1, max(result.yearly_counts.values()) // 20), 20)
            lines.append(f"| {year} | {count} {bar} |")

        lines.extend([
            "",
            "### Growth Analysis",
            "",
            f"- **Trend:** {result.growth_trend.get('trend', 'unknown')}",
            f"- **Average Growth Rate:** {result.growth_trend.get('avg_growth_rate', 0):.1%}",
            f"- **Recent 3-year Average:** {result.growth_trend.get('recent_3yr_avg', 0)} papers/year",
            "",
        ])

        return lines

    def _generate_rising_papers(self, result: AnalysisResult) -> list[str]:
        """Generate rising papers section."""
        if not result.rising_papers:
            return ["## Rising Papers", "", "No rising papers identified.", ""]

        lines = [
            "## Rising Papers",
            "",
            "Papers with high citation velocity and recent publication dates:",
            "",
        ]

        for i, pub in enumerate(result.rising_papers[:15], 1):
            velocity = pub.metadata.get("citation_velocity", pub.citations)
            lines.extend([
                f"### {i}. {pub.title}",
                "",
                f"- **Authors:** {', '.join(pub.authors[:3])}{' et al.' if len(pub.authors) > 3 else ''}",
                f"- **Year:** {pub.year}",
                f"- **Citations:** {pub.citations} ({velocity:.1f}/year)",
                f"- **DOI:** [{pub.doi}](https://doi.org/{pub.doi})" if pub.doi else "",
                "",
            ])

        return lines

    def _generate_clusters_section(self, result: AnalysisResult) -> list[str]:
        """Generate topic clusters section."""
        if not result.clusters:
            return ["## Topic Clusters", "", "No clusters identified.", ""]

        lines = [
            "## Topic Clusters",
            "",
            "Research fronts identified through keyword co-occurrence analysis:",
            "",
        ]

        for cluster in result.clusters[:10]:
            status_icon = {"hot": "🔴", "stable": "🟡", "declining": "🟢"}.get(cluster.status, "⚪")
            
            lines.extend([
                f"### Cluster {cluster.cluster_id}: {cluster.label}",
                "",
                f"{status_icon} **Status:** {cluster.status.upper()}",
                "",
                f"- **Size:** {cluster.size} papers",
                f"- **Avg Citations:** {cluster.avg_citations:.1f}",
                f"- **Growth Rate:** {cluster.growth_rate:.1%}",
                f"- **Citation Momentum:** {cluster.citation_momentum:.1f} cites/year",
                f"- **Score:** {cluster.score:.2f}",
                "",
                f"**Top Keywords:** {', '.join(cluster.keywords[:8])}",
                "",
            ])

        return lines

    def _generate_candidates_section(self, result: AnalysisResult) -> list[str]:
        """Generate review candidates section."""
        if not result.review_candidates:
            return ["## Systematic Review Candidates", "", "No review candidates identified.", ""]

        lines = [
            "## 📋 Systematic Review Candidates",
            "",
            "Under-reviewed topics recommended for systematic review:",
            "",
        ]

        for i, candidate in enumerate(result.review_candidates[:10], 1):
            lines.extend([
                f"### #{i} Priority Score: {candidate.priority_score:.2f}",
                "",
                f"**Topic:** {candidate.topic}",
                "",
                f"> **Suggested Review Question:** {candidate.suggested_question}",
                "",
                f"**Rationale:** {candidate.rationale}",
                "",
                f"- **Recent Papers:** {candidate.recent_paper_count}",
                f"- **Existing Reviews:** {candidate.review_count} ({candidate.review_ratio:.1%})",
                f"- **Growth Rate:** {candidate.growth_rate:.1%}",
                f"- **Keywords:** {', '.join(candidate.keywords[:6])}",
                "",
                "---",
                "",
            ])

        return lines

    def _generate_prisma_section(self, result: AnalysisResult) -> list[str]:
        """Generate PRISMA flow section."""
        s = result.prisma_stats

        return [
            "## PRISMA Flow Summary",
            "",
            "### Records Identified and Screened",
            "",
            "| Stage | Count |",
            "|-------|-------|",
            f"| **Records from OpenAlex** | {s.identified_openalex} |",
            f"| **Records from Crossref** | {s.identified_crossref} |",
            f"| **Records from Semantic Scholar** | {s.identified_semantic_scholar} |",
            f"| **Total Identified** | **{s.total_identified}** |",
            f"| Duplicates Removed | {s.duplicates_removed} |",
            f"| **Records Screened** | **{s.screened}** |",
            f"| Studies Included | {len(result.publications)} |",
            "",
        ]

    def _generate_footer(self) -> list[str]:
        """Generate report footer."""
        return [
            "---",
            "",
            "*Report generated by Research Topic Finder*",
            "",
        ]
