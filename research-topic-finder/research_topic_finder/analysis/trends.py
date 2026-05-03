"""Publication trend analysis."""

from typing import Any
import numpy as np
from scipy import stats

from ..models.dataclasses import Publication


class TrendAnalyzer:
    """Analyze publication trends over time."""

    def compute_yearly_counts(
        self, publications: list[Publication]
    ) -> dict[int, int]:
        """
        Count publications per year.

        Args:
            publications: List of publications

        Returns:
            Dictionary mapping year to count
        """
        yearly_counts: dict[int, int] = {}
        for pub in publications:
            if pub.year > 0:
                yearly_counts[pub.year] = yearly_counts.get(pub.year, 0) + 1
        
        # Sort by year
        return dict(sorted(yearly_counts.items()))

    def compute_growth_trend(
        self, yearly_counts: dict[int, int]
    ) -> dict[str, Any]:
        """
        Compute growth trend statistics.

        Args:
            yearly_counts: Dictionary of year -> count

        Returns:
            Growth trend statistics
        """
        if len(yearly_counts) < 2:
            return {
                "slope": 0.0,
                "r_squared": 0.0,
                "trend": "insufficient_data",
                "avg_growth_rate": 0.0,
                "recent_3yr_avg": 0,
                "previous_3yr_avg": 0,
            }

        years = np.array(list(yearly_counts.keys()))
        counts = np.array(list(yearly_counts.values()))

        # Linear regression for overall trend
        slope, intercept, r_value, p_value, std_err = stats.linregress(years, counts)

        # Determine trend direction
        if slope > 5:
            trend = "rapid_growth"
        elif slope > 0:
            trend = "growing"
        elif slope < -5:
            trend = "rapid_decline"
        elif slope < 0:
            trend = "declining"
        else:
            trend = "stable"

        # Calculate average growth rate
        growth_rates = []
        sorted_years = sorted(yearly_counts.keys())
        for i in range(1, len(sorted_years)):
            prev_count = yearly_counts[sorted_years[i - 1]]
            curr_count = yearly_counts[sorted_years[i]]
            if prev_count > 0:
                growth_rate = (curr_count - prev_count) / prev_count
                growth_rates.append(growth_rate)

        avg_growth_rate = np.mean(growth_rates) if growth_rates else 0.0

        # Compare recent vs previous period
        recent_3yr_avg = 0
        previous_3yr_avg = 0
        
        if len(sorted_years) >= 6:
            recent_years = sorted_years[-3:]
            previous_years = sorted_years[-6:-3]
            recent_3yr_avg = np.mean([yearly_counts[y] for y in recent_years])
            previous_3yr_avg = np.mean([yearly_counts[y] for y in previous_years])
        elif len(sorted_years) >= 3:
            recent_3yr_avg = np.mean([yearly_counts[y] for y in sorted_years[-3:]])

        return {
            "slope": float(slope),
            "intercept": float(intercept),
            "r_squared": float(r_value**2),
            "p_value": float(p_value),
            "trend": trend,
            "avg_growth_rate": float(avg_growth_rate),
            "recent_3yr_avg": int(recent_3yr_avg),
            "previous_3yr_avg": int(previous_3yr_avg),
            "growth_ratio": float(recent_3yr_avg / previous_3yr_avg) if previous_3yr_avg > 0 else 1.0,
        }

    def get_peak_year(self, yearly_counts: dict[int, int]) -> int | None:
        """Get the year with most publications."""
        if not yearly_counts:
            return None
        return max(yearly_counts, key=yearly_counts.get)

    def compute_cagr(
        self, yearly_counts: dict[int, int], period: int = 5
    ) -> float:
        """
        Compute Compound Annual Growth Rate for recent period.

        Args:
            yearly_counts: Year -> count mapping
            period: Number of years to consider

        Returns:
            CAGR as a decimal (e.g., 0.15 for 15% growth)
        """
        sorted_years = sorted(yearly_counts.keys())
        if len(sorted_years) < period:
            period = len(sorted_years)
        
        if period < 2:
            return 0.0

        end_year = sorted_years[-1]
        start_year = sorted_years[-period]

        start_count = yearly_counts[start_year]
        end_count = yearly_counts[end_year]

        if start_count <= 0:
            return 0.0

        n = end_year - start_year
        if n <= 0:
            return 0.0

        cagr = (end_count / start_count) ** (1 / n) - 1
        return float(cagr)
