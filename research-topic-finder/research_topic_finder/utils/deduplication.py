"""Record deduplication logic."""

import re
from typing import Any
from collections import defaultdict

from ..models.dataclasses import Publication, PRISMAStats


class Deduplicator:
    """Deduplicate publication records from multiple sources."""

    def __init__(
        self,
        title_similarity_threshold: float = 0.95,
        use_doi: bool = True,
        use_fuzzy: bool = True,
    ):
        """
        Initialize the deduplicator.

        Args:
            title_similarity_threshold: Threshold for fuzzy title matching
            use_doi: Use DOI for exact matching
            use_fuzzy: Use fuzzy matching for titles without DOI
        """
        self.title_similarity_threshold = title_similarity_threshold
        self.use_doi = use_doi
        self.use_fuzzy = use_fuzzy

    def deduplicate(
        self, publications: list[Publication]
    ) -> tuple[list[Publication], PRISMAStats]:
        """
        Remove duplicate publications.

        Deduplication strategy:
        1. Exact DOI match (highest priority)
        2. Fuzzy title match (>95% similarity)
        3. Author-year-title match

        Args:
            publications: List of publications (may contain duplicates)

        Returns:
            Tuple of (unique publications, PRISMA stats)
        """
        if not publications:
            return [], PRISMAStats()

        # Group by DOI first (exact match)
        doi_groups: dict[str | None, list[Publication]] = defaultdict(list)
        no_doi = []

        for pub in publications:
            if self.use_doi and pub.doi:
                doi_groups[pub.doi.lower()].append(pub)
            else:
                no_doi.append(pub)

        # Select best record from each DOI group
        unique_pubs = []
        duplicates_count = 0

        for doi, group in doi_groups.items():
            if len(group) == 1:
                unique_pubs.append(group[0])
            else:
                # Prefer record with most information
                best = self._select_best_record(group)
                unique_pubs.append(best)
                duplicates_count += len(group) - 1

        # Handle publications without DOI using fuzzy matching
        if self.use_fuzzy and no_doi:
            no_doi_unique, fuzzy_dups = self._fuzzy_deduplicate(no_doi)
            unique_pubs.extend(no_doi_unique)
            duplicates_count += fuzzy_dups

        # Build PRISMA stats
        prisma_stats = PRISMAStats(
            duplicates_removed=duplicates_count,
            screened=len(unique_pubs),
        )

        return unique_pubs, prisma_stats

    def _select_best_record(self, group: list[Publication]) -> Publication:
        """Select the best record from a group of duplicates."""
        # Score each record
        def score_record(pub: Publication) -> int:
            score = 0
            if pub.abstract:
                score += 3
            if pub.keywords:
                score += 2
            if pub.journal:
                score += 1
            if pub.publication_type == "review":
                score += 1  # Keep review designation
            # Prefer certain sources
            if pub.source == "openalex":
                score += 2
            elif pub.source == "crossref":
                score += 1
            return score

        return max(group, key=score_record)

    def _fuzzy_deduplicate(
        self, publications: list[Publication]
    ) -> tuple[list[Publication], int]:
        """
        Fuzzy deduplicate publications without DOI.

        Uses normalized title comparison.
        """
        if len(publications) < 2:
            return publications, 0

        # Group by year and first author
        groups: dict[tuple, list[Publication]] = defaultdict(list)
        
        for pub in publications:
            first_author = pub.authors[0].lower().split()[-1] if pub.authors else ""
            key = (pub.year, first_author)
            groups[key].append(pub)

        unique_pubs = []
        duplicates_count = 0

        for key, group in groups.items():
            if len(group) == 1:
                unique_pubs.append(group[0])
            else:
                # Compare titles within group
                kept = self._dedupe_by_title(group)
                unique_pubs.extend(kept)
                duplicates_count += len(group) - len(kept)

        return unique_pubs, duplicates_count

    def _dedupe_by_title(self, group: list[Publication]) -> list[Publication]:
        """Deduplicate a small group by title similarity."""
        if len(group) <= 1:
            return group

        kept = []
        for pub in group:
            is_duplicate = False
            
            for existing in kept:
                similarity = self._title_similarity(pub.title, existing.title)
                if similarity >= self.title_similarity_threshold:
                    is_duplicate = True
                    # Keep the better record
                    if self._record_score(pub) > self._record_score(existing):
                        kept.remove(existing)
                        kept.append(pub)
                    break
            
            if not is_duplicate:
                kept.append(pub)

        return kept

    def _title_similarity(self, title1: str, title2: str) -> float:
        """Compute similarity between two titles."""
        if not title1 or not title2:
            return 0.0

        # Normalize titles
        t1 = self._normalize_title(title1)
        t2 = self._normalize_title(title2)

        if t1 == t2:
            return 1.0

        # Simple word-based Jaccard similarity
        words1 = set(t1.split())
        words2 = set(t2.split())

        if not words1 or not words2:
            return 0.0

        intersection = len(words1 & words2)
        union = len(words1 | words2)

        return intersection / union if union > 0 else 0.0

    def _normalize_title(self, title: str) -> str:
        """Normalize title for comparison."""
        # Lowercase
        title = title.lower()
        # Remove punctuation
        title = re.sub(r'[^\w\s]', '', title)
        # Remove extra whitespace
        title = ' '.join(title.split())
        # Remove common prefixes
        title = re.sub(r'^(a|an|the)\s+', '', title)
        return title.strip()

    def _record_score(self, pub: Publication) -> int:
        """Score a publication record for quality."""
        score = 0
        if pub.abstract:
            score += 3
        if pub.keywords:
            score += 2
        if pub.journal:
            score += 1
        if pub.citations > 0:
            score += min(pub.citations // 10, 5)
        return score
