"""Keyword extraction and text processing."""

import re
from collections import Counter
from typing import Any
import numpy as np

from ..models.dataclasses import Publication


class KeywordExtractor:
    """Extract and process keywords from publications."""

    # Common stop words to exclude
    STOP_WORDS = {
        "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
        "of", "with", "by", "from", "as", "is", "was", "are", "were", "been",
        "be", "have", "has", "had", "do", "does", "did", "will", "would",
        "could", "should", "may", "might", "must", "shall", "can", "need",
        "this", "that", "these", "those", "it", "its", "they", "them",
        "their", "we", "our", "you", "your", "he", "she", "his", "her",
        "study", "studies", "analysis", "review", "paper", "article",
        "based", "using", "approach", "method", "methods", "results",
        "conclusion", "background", "introduction", "discussion",
        "new", "novel", "first", "recent", "current", "different",
        "various", "several", "many", "some", "any", "all", "each",
        "one", "two", "three", "four", "five", "data", "model", "models",
        "system", "systems", "application", "applications", "performance",
        "evaluation", "comparison", "proposed", "presented", "developed",
        "improved", "enhanced", "efficient", "effective", "significant",
    }

    def __init__(self, min_word_length: int = 3, max_keywords: int = 50):
        """
        Initialize keyword extractor.

        Args:
            min_word_length: Minimum word length to consider
            max_keywords: Maximum keywords to extract per document
        """
        self.min_word_length = min_word_length
        self.max_keywords = max_keywords

    def extract_keywords(self, publications: list[Publication]) -> np.ndarray:
        """
        Extract keywords from all publications and build term-document matrix.

        Args:
            publications: List of publications

        Returns:
            Term-document matrix (documents x terms)
        """
        # Collect all documents' text
        documents = []
        for pub in publications:
            text = self._combine_text(pub)
            keywords = self._extract_single(text)
            documents.append(keywords)

        # Build vocabulary
        all_keywords = set()
        for keywords in documents:
            all_keywords.update(keywords)

        vocab = sorted(all_keywords)
        vocab_index = {word: i for i, word in enumerate(vocab)}

        # Build term-document matrix
        matrix = np.zeros((len(publications), len(vocab)), dtype=np.float32)
        
        for doc_idx, keywords in enumerate(documents):
            keyword_counts = Counter(keywords)
            for keyword, count in keyword_counts.items():
                if keyword in vocab_index:
                    matrix[doc_idx, vocab_index[keyword]] = count

        # TF-IDF weighting
        matrix = self._compute_tfidf(matrix)

        # Store vocabulary for later use
        self.vocabulary_ = vocab
        self.vocab_index_ = vocab_index

        return matrix

    def _combine_text(self, pub: Publication) -> str:
        """Combine title, abstract, and existing keywords."""
        parts = []
        
        if pub.title:
            parts.append(pub.title.lower())
        
        if pub.abstract:
            parts.append(pub.abstract.lower())
        
        if pub.keywords:
            parts.extend([k.lower() for k in pub.keywords])

        return " ".join(parts)

    def _extract_single(self, text: str) -> list[str]:
        """Extract keywords from a single document."""
        # Tokenize
        words = re.findall(r'\b[a-z]+\b', text.lower())
        
        # Filter by length and stop words
        filtered = [
            w for w in words
            if len(w) >= self.min_word_length
            and w not in self.STOP_WORDS
        ]

        # Get top keywords by frequency
        counter = Counter(filtered)
        top_keywords = [kw for kw, _ in counter.most_common(self.max_keywords)]

        return top_keywords

    def _compute_tfidf(self, matrix: np.ndarray) -> np.ndarray:
        """Compute TF-IDF weights for the term-document matrix."""
        if matrix.size == 0:
            return matrix

        # Term frequency (already counts, normalize by doc length)
        doc_lengths = matrix.sum(axis=1, keepdims=True)
        doc_lengths[doc_lengths == 0] = 1  # Avoid division by zero
        tf = matrix / doc_lengths

        # Document frequency
        df = np.sum(matrix > 0, axis=0)
        
        # IDF with smoothing
        n_docs = matrix.shape[0]
        idf = np.log((n_docs + 1) / (df + 1)) + 1

        # TF-IDF
        tfidf = tf * idf

        return tfidf

    def get_top_keywords_per_cluster(
        self,
        publications: list[Publication],
        cluster_assignments: np.ndarray,
        n_keywords: int = 10,
    ) -> dict[int, list[str]]:
        """
        Get top keywords for each cluster.

        Args:
            publications: List of publications
            cluster_assignments: Cluster ID for each publication
            n_keywords: Number of top keywords per cluster

        Returns:
            Dictionary mapping cluster ID to list of keywords
        """
        cluster_keywords: dict[int, Counter] = {}

        for pub, cluster_id in zip(publications, cluster_assignments):
            if cluster_id < 0:  # Noise point
                continue
            
            if cluster_id not in cluster_keywords:
                cluster_keywords[cluster_id] = Counter()
            
            text = self._combine_text(pub)
            keywords = self._extract_single(text)
            cluster_keywords[cluster_id].update(keywords)

        # Get top keywords per cluster
        result = {}
        for cluster_id, counter in cluster_keywords.items():
            result[cluster_id] = [kw for kw, _ in counter.most_common(n_keywords)]

        return result

    def generate_topic_label(self, keywords: list[str]) -> str:
        """Generate a human-readable topic label from keywords."""
        if not keywords:
            return "Unknown Topic"
        
        # Take top 3-5 keywords and format as title
        top_keywords = keywords[:5]
        label = " ".join(top_keywords).title()
        
        # Truncate if too long
        if len(label) > 80:
            label = label[:77] + "..."
        
        return label
