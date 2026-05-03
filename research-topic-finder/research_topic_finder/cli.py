#!/usr/bin/env python3
"""Command-line interface for Research Topic Finder."""

import argparse
import logging
import sys
from pathlib import Path

from . import TopicFinder


def setup_logging(verbose: bool = False) -> None:
    """Configure logging."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        stream=sys.stderr,
    )


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        prog="research-finder",
        description="Find emerging research topics for systematic reviews",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  research-finder --keyword "machine learning healthcare"
  research-finder --keyword "deep learning" --years 5 --output-dir ./results
  research-finder --keyword "CRISPR" --format json,csv,markdown --verbose
        """,
    )

    parser.add_argument(
        "--keyword", "-k",
        required=True,
        help="Search keyword or phrase",
    )

    parser.add_argument(
        "--years", "-y",
        type=int,
        default=10,
        help="Number of years to analyze (default: 10)",
    )

    parser.add_argument(
        "--output-dir", "-o",
        type=str,
        default="./results",
        help="Output directory (default: ./results)",
    )

    parser.add_argument(
        "--format", "-f",
        type=str,
        default="json,csv,markdown",
        help="Output formats: json,csv,markdown (default: all)",
    )

    parser.add_argument(
        "--min-cluster-size",
        type=int,
        default=5,
        help="Minimum papers per cluster (default: 5)",
    )

    parser.add_argument(
        "--api-timeout",
        type=float,
        default=30.0,
        help="API request timeout in seconds (default: 30)",
    )

    parser.add_argument(
        "--limit", "-l",
        type=int,
        default=500,
        help="Max publications per API (default: 500)",
    )

    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose output",
    )

    args = parser.parse_args()

    # Setup logging
    setup_logging(args.verbose)
    logger = logging.getLogger(__name__)

    try:
        # Parse formats
        formats = [f.strip().lower() for f in args.format.split(",")]
        valid_formats = {"json", "csv", "markdown"}
        formats = [f for f in formats if f in valid_formats]
        
        if not formats:
            logger.error("No valid output formats specified")
            return 1

        logger.info(f"Starting analysis for keyword: '{args.keyword}'")
        logger.info(f"Time period: last {args.years} years")
        logger.info(f"Output formats: {', '.join(formats)}")

        # Initialize finder
        finder = TopicFinder(
            keyword=args.keyword,
            years=args.years,
            min_papers_per_cluster=args.min_cluster_size,
            api_timeout=args.api_timeout,
        )

        # Run analysis
        logger.info("Fetching publications from APIs...")
        result = finder.analyze()

        logger.info(f"Found {len(result.publications)} unique publications")
        logger.info(f"Identified {len(result.clusters)} topic clusters")
        logger.info(f"Found {len(result.review_candidates)} review candidates")

        # Export results
        output_dir = Path(args.output_dir)
        logger.info(f"Exporting results to {output_dir}")
        
        export_paths = finder.export_results(result, output_dir, formats)

        # Print summary
        print("\n" + "=" * 60)
        print("ANALYSIS COMPLETE")
        print("=" * 60)
        print(f"\nKeyword: {args.keyword}")
        print(f"Publications analyzed: {len(result.publications)}")
        print(f"Topic clusters: {len(result.clusters)}")
        print(f"Review candidates: {len(result.review_candidates)}")
        
        # Show top review candidates
        if result.review_candidates:
            print("\n📋 Top Review Candidates:")
            for i, candidate in enumerate(result.review_candidates[:5], 1):
                print(f"  {i}. {candidate.topic} (score: {candidate.priority_score:.2f})")
                print(f"     Question: {candidate.suggested_question}")

        print("\n📁 Output files:")
        for fmt, paths in export_paths.items():
            if isinstance(paths, dict):
                for file_type, path in paths.items():
                    print(f"  {fmt.upper()} ({file_type}): {path}")
            else:
                print(f"  {fmt.upper()}: {paths}")

        # PRISMA summary
        print("\n📊 PRISMA Flow Summary:")
        s = result.prisma_stats
        print(f"  OpenAlex: {s.identified_openalex}")
        print(f"  Crossref: {s.identified_crossref}")
        print(f"  Semantic Scholar: {s.identified_semantic_scholar}")
        print(f"  Total identified: {s.total_identified}")
        print(f"  Duplicates removed: {s.duplicates_removed}")
        print(f"  Final records: {len(result.publications)}")

        print("\n" + "=" * 60)

        return 0

    except KeyboardInterrupt:
        logger.info("Analysis interrupted by user")
        return 130
    except Exception as e:
        logger.error(f"Analysis failed: {e}", exc_info=args.verbose)
        return 1


if __name__ == "__main__":
    sys.exit(main())
