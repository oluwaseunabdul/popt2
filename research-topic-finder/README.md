# Research Topic Finder

An open-source Python library and CLI tool that identifies emerging research topics for systematic reviews using open, publicly available APIs (OpenAlex, Crossref, Semantic Scholar). No single API is a point of failure.

## Features

- **Multi-API Fallback**: Queries OpenAlex, Crossref, and Semantic Scholar with automatic failover
- **Publication Trends**: Year-wise counts and growth trend analysis over the last 10 years
- **Citation Velocity**: Computes citations/year for each paper to identify "rising" papers
- **Topic Clustering**: Extracts keywords, builds co-occurrence networks, clusters research fronts
- **Topic Scoring**: Classifies clusters as "hot," "stable," or "declining"
- **Review Gap Analysis**: Identifies under-reviewed clusters (many recent papers, few reviews)
- **Multiple Outputs**: JSON, CSV, and Markdown reports with PRISMA flow summary

## Installation

```bash
pip install -e .
```

## Usage

### Command Line

```bash
# Basic usage
research-finder --keyword "machine learning healthcare"

# With custom parameters
research-finder --keyword "deep learning" --years 10 --output-dir ./results

# Output specific formats
research-finder --keyword "CRISPR" --format json,csv,markdown
```

### Python API

```python
from research_topic_finder import TopicFinder

finder = TopicFinder(keyword="quantum computing")
results = finder.analyze()

# Get ranked review candidates
candidates = results.get_review_candidates()
for candidate in candidates:
    print(f"{candidate.topic}: {candidate.score}")
```

## Architecture

### Data Flow

```
User Query → API Router → [OpenAlex | Crossref | Semantic Scholar]
                ↓
         Deduplication Engine
                ↓
         Trend Analysis Module
                ↓
         Keyword Extraction & Clustering
                ↓
         Topic Scoring Engine
                ↓
         Review Gap Detector
                ↓
         Output Generator (JSON/CSV/Markdown)
```

### API Fallback Strategy

1. **Primary**: OpenAlex (comprehensive, free, no rate limits for moderate use)
2. **Secondary**: Crossref (DOI metadata, citation data)
3. **Tertiary**: Semantic Scholar (citation contexts, influential citations)

Each API is queried in parallel with a timeout. Results are merged and deduplicated by DOI/Title similarity.

### Deduplication Logic

- **Exact match**: Same DOI
- **Fuzzy match**: Title similarity > 95% (using Levenshtein distance)
- **Author-year match**: Same first author + publication year + similar title

## Package Structure

```
research_topic_finder/
├── __init__.py
├── cli.py                 # Command-line interface
├── api/
│   ├── __init__.py
│   ├── base.py            # Abstract API client
│   ├── openalex.py        # OpenAlex client
│   ├── crossref.py        # Crossref client
│   └── semanticscholar.py # Semantic Scholar client
├── analysis/
│   ├── __init__.py
│   ├── trends.py          # Publication trends & growth
│   ├── citations.py       # Citation velocity calculation
│   ├── keywords.py        # Keyword extraction
│   └── clustering.py      # Topic clustering
├── scoring/
│   ├── __init__.py
│   └── topic_scorer.py    # Hot/stable/declining classification
├── output/
│   ├── __init__.py
│   ├── json_export.py
│   ├── csv_export.py
│   └── markdown_report.py
├── models/
│   ├── __init__.py
│   └── dataclasses.py     # Data models
└── utils/
    ├── __init__.py
    ├── deduplication.py   # Record deduplication
    └── prisima.py         # PRISMA flow tracking
```

## Dependencies

Minimal dependencies:
- `requests` - HTTP API calls
- `numpy` - Numerical operations
- `scikit-learn` - Clustering algorithms
- `pandas` - Data manipulation
- `python-Levenshtein` - String similarity for deduplication

## License

MIT License

## Contributing

Contributions welcome! Please read CONTRIBUTING.md for guidelines.
