"""Topic clustering using co-occurrence networks."""

import numpy as np
from sklearn.cluster import DBSCAN, KMeans
from sklearn.decomposition import TruncatedSVD
from sklearn.preprocessing import normalize

from ..models.dataclasses import Publication, TopicCluster
from .keywords import KeywordExtractor


class TopicClusterer:
    """Cluster publications into research topics."""

    def __init__(
        self,
        min_samples: int = 5,
        eps: float = 0.5,
        n_components: int = 50,
        random_state: int = 42,
    ):
        """
        Initialize the clusterer.

        Args:
            min_samples: Minimum samples for DBSCAN cluster
            eps: DBSCAN epsilon parameter
            n_components: Number of SVD components for dimensionality reduction
            random_state: Random seed for reproducibility
        """
        self.min_samples = min_samples
        self.eps = eps
        self.n_components = n_components
        self.random_state = random_state
        self.keyword_extractor = KeywordExtractor()

    def cluster_topics(
        self,
        publications: list[Publication],
        keyword_matrix: np.ndarray | None = None,
    ) -> list[TopicCluster]:
        """
        Cluster publications into research topics.

        Args:
            publications: List of publications
            keyword_matrix: Pre-computed TF-IDF matrix (optional)

        Returns:
            List of TopicCluster objects
        """
        if len(publications) < self.min_samples:
            return []

        # Compute keyword matrix if not provided
        if keyword_matrix is None:
            keyword_matrix = self.keyword_extractor.extract_keywords(publications)

        if keyword_matrix.shape[0] < self.min_samples or keyword_matrix.shape[1] == 0:
            return []

        # Dimensionality reduction with SVD
        n_components = min(self.n_components, keyword_matrix.shape[1] - 1, keyword_matrix.shape[0] - 1)
        if n_components < 2:
            n_components = max(1, n_components)
        
        svd = TruncatedSVD(n_components=n_components, random_state=self.random_state)
        reduced_matrix = svd.fit_transform(keyword_matrix)

        # Normalize for better clustering
        reduced_matrix = normalize(reduced_matrix)

        # Cluster with DBSCAN (good for arbitrary shapes and noise detection)
        db = DBSCAN(eps=self.eps, min_samples=self.min_samples, metric="cosine")
        labels = db.fit_predict(reduced_matrix)

        # Get keywords per cluster
        cluster_keywords = self.keyword_extractor.get_top_keywords_per_cluster(
            publications, labels
        )

        # Build cluster objects
        clusters = []
        unique_labels = set(labels)
        unique_labels.discard(-1)  # Remove noise label

        for cluster_id in unique_labels:
            cluster_pubs = [
                pub for pub, label in zip(publications, labels) if label == cluster_id
            ]

            if len(cluster_pubs) < self.min_samples:
                continue

            keywords = cluster_keywords.get(cluster_id, [])
            
            # Calculate cluster statistics
            avg_citations = np.mean([p.citations for p in cluster_pubs])
            avg_year = np.mean([p.year for p in cluster_pubs if p.year > 0])
            
            cluster = TopicCluster(
                cluster_id=int(cluster_id),
                keywords=keywords,
                publications=cluster_pubs,
                size=len(cluster_pubs),
                avg_citations=float(avg_citations),
                avg_year=float(avg_year),
                growth_rate=0.0,  # Will be computed later
                citation_momentum=0.0,  # Will be computed later
                label=self.keyword_extractor.generate_topic_label(keywords),
            )

            clusters.append(cluster)

        # Sort by size descending
        clusters.sort(key=lambda c: c.size, reverse=True)

        # Reassign cluster IDs after sorting
        for i, cluster in enumerate(clusters):
            cluster.cluster_id = i

        return clusters

    def cluster_with_kmeans(
        self,
        publications: list[Publication],
        keyword_matrix: np.ndarray,
        n_clusters: int = 10,
    ) -> list[TopicCluster]:
        """
        Alternative clustering using K-Means.

        Args:
            publications: List of publications
            keyword_matrix: TF-IDF matrix
            n_clusters: Number of clusters

        Returns:
            List of TopicCluster objects
        """
        if keyword_matrix.shape[0] < n_clusters:
            n_clusters = max(1, keyword_matrix.shape[0] // 2)

        # Dimensionality reduction
        n_components = min(self.n_components, keyword_matrix.shape[1] - 1)
        svd = TruncatedSVD(n_components=n_components, random_state=self.random_state)
        reduced_matrix = svd.fit_transform(keyword_matrix)
        reduced_matrix = normalize(reduced_matrix)

        # K-Means clustering
        kmeans = KMeans(n_clusters=n_clusters, random_state=self.random_state, n_init=10)
        labels = kmeans.fit_predict(reduced_matrix)

        # Get keywords per cluster
        cluster_keywords = self.keyword_extractor.get_top_keywords_per_cluster(
            publications, labels
        )

        # Build cluster objects
        clusters = []
        for cluster_id in range(n_clusters):
            cluster_pubs = [
                pub for pub, label in zip(publications, labels) if label == cluster_id
            ]

            if not cluster_pubs:
                continue

            keywords = cluster_keywords.get(cluster_id, [])
            avg_citations = np.mean([p.citations for p in cluster_pubs])
            avg_year = np.mean([p.year for p in cluster_pubs if p.year > 0])

            cluster = TopicCluster(
                cluster_id=cluster_id,
                keywords=keywords,
                publications=cluster_pubs,
                size=len(cluster_pubs),
                avg_citations=float(avg_citations),
                avg_year=float(avg_year),
                growth_rate=0.0,
                citation_momentum=0.0,
                label=self.keyword_extractor.generate_topic_label(keywords),
            )

            clusters.append(cluster)

        clusters.sort(key=lambda c: c.size, reverse=True)
        return clusters
