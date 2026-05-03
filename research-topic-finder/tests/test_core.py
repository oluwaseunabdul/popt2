"""Tests for Research Topic Finder."""

import pytest
from datetime import datetime

from research_topic_finder.models.dataclasses import (
    Publication,
    TopicCluster,
    ReviewCandidate,
    PRISMAStats,
)
from research_topic_finder.utils.deduplication import Deduplicator
from research_topic_finder.analysis.trends import TrendAnalyzer
from research_topic_finder.analysis.citations import CitationAnalyzer
from research_topic_finder.analysis.keywords import KeywordExtractor


class TestPublication:
    """Test Publication dataclass."""

    def test_create_publication(self):
        pub = Publication(
            title="Test Paper",
            authors=["Author A", "Author B"],
            year=2023,
            doi="10.1234/test",
            citations=10,
        )
        assert pub.title == "Test Paper"
        assert len(pub.authors) == 2
        assert pub.year == 2023

    def test_publication_hash(self):
        pub1 = Publication(title="Test", authors=["A"], year=2023)
        pub2 = Publication(title="Test", authors=["A"], year=2023)
        assert hash(pub1) == hash(pub2)


class TestDeduplicator:
    """Test deduplication logic."""

    def test_deduplicate_by_doi(self):
        pubs = [
            Publication(title="Paper 1", authors=["A"], year=2023, doi="10.1/test"),
            Publication(title="Paper 1 Updated", authors=["A", "B"], year=2023, doi="10.1/test"),
            Publication(title="Paper 2", authors=["C"], year=2023, doi="10.2/test"),
        ]
        
        dedup = Deduplicator()
        unique, stats = dedup.deduplicate(pubs)
        
        assert len(unique) == 2
        assert stats.duplicates_removed == 1

    def test_title_normalization(self):
        dedup = Deduplicator()
        
        t1 = "The Machine Learning Approach"
        t2 = "machine learning approach"
        
        norm1 = dedup._normalize_title(t1)
        norm2 = dedup._normalize_title(t2)
        
        assert norm1 == norm2


class TestTrendAnalyzer:
    """Test trend analysis."""

    def test_yearly_counts(self):
        pubs = [
            Publication(title="P1", authors=["A"], year=2020),
            Publication(title="P2", authors=["B"], year=2020),
            Publication(title="P3", authors=["C"], year=2021),
            Publication(title="P4", authors=["D"], year=2022),
        ]
        
        analyzer = TrendAnalyzer()
        counts = analyzer.compute_yearly_counts(pubs)
        
        assert counts[2020] == 2
        assert counts[2021] == 1
        assert counts[2022] == 1

    def test_growth_trend(self):
        yearly_counts = {2020: 10, 2021: 15, 2022: 20, 2023: 30}
        
        analyzer = TrendAnalyzer()
        trend = analyzer.compute_growth_trend(yearly_counts)
        
        assert trend["trend"] in ["growing", "rapid_growth"]
        assert trend["slope"] > 0


class TestCitationAnalyzer:
    """Test citation analysis."""

    def test_compute_velocities(self):
        current_year = datetime.now().year
        pubs = [
            Publication(
                title="Old Paper",
                authors=["A"],
                year=current_year - 5,
                citations=50,
            ),
            Publication(
                title="New Paper",
                authors=["B"],
                year=current_year - 1,
                citations=10,
            ),
        ]
        
        analyzer = CitationAnalyzer()
        result = analyzer.compute_velocities(pubs)
        
        # Old paper should have lower velocity
        old_velocity = result[0].metadata["citation_velocity"]
        new_velocity = result[1].metadata["citation_velocity"]
        
        assert old_velocity < new_velocity  # 10/year vs 10/year

    def test_identify_rising_papers(self):
        current_year = datetime.now().year
        pubs = [
            Publication(
                title="Rising Star",
                authors=["A"],
                year=current_year - 2,
                citations=100,
            ),
            Publication(
                title="Old Classic",
                authors=["B"],
                year=current_year - 10,
                citations=100,
            ),
        ]
        
        analyzer = CitationAnalyzer()
        pubs_with_vel = analyzer.compute_velocities(pubs)
        rising = analyzer.identify_rising_papers(pubs_with_vel, top_n=1, min_citations=5)
        
        # Recent paper should be ranked higher
        assert rising[0].title == "Rising Star"


class TestKeywordExtractor:
    """Test keyword extraction."""

    def test_extract_keywords(self):
        pubs = [
            Publication(
                title="Machine Learning for Healthcare Applications",
                authors=["A"],
                year=2023,
                abstract="This paper presents a machine learning approach for healthcare.",
            ),
        ]
        
        extractor = KeywordExtractor()
        matrix = extractor.extract_keywords(pubs)
        
        assert matrix.shape[0] == 1  # One document
        assert "machine" in extractor.vocabulary_ or "learning" in extractor.vocabulary_

    def test_stop_words(self):
        extractor = KeywordExtractor()
        
        text = "the machine learning approach is based on the data"
        keywords = extractor._extract_single(text)
        
        assert "the" not in keywords
        assert "is" not in keywords
        assert "based" not in keywords  # In stop words
        assert "machine" in keywords or "learning" in keywords


class TestTopicCluster:
    """Test TopicCluster dataclass."""

    def test_cluster_to_dict(self):
        cluster = TopicCluster(
            cluster_id=0,
            keywords=["ml", "healthcare"],
            publications=[],
            size=10,
            avg_citations=15.5,
            avg_year=2022.0,
            growth_rate=0.2,
            citation_momentum=5.0,
            label="ML Healthcare",
            status="hot",
            score=7.5,
        )
        
        d = cluster.to_dict()
        
        assert d["cluster_id"] == 0
        assert d["status"] == "hot"
        assert d["size"] == 10


class TestPRISMAStats:
    """Test PRISMA statistics."""

    def test_prisma_to_dict(self):
        stats = PRISMAStats(
            identified_openalex=100,
            identified_crossref=80,
            identified_semantic_scholar=60,
            duplicates_removed=50,
            screened=190,
        )
        
        d = stats.to_dict()
        
        assert d["identified"]["total"] == 240
        assert d["duplicates_removed"] == 50


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
