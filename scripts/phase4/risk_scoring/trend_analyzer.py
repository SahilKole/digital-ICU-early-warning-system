"""
Phase 4 - Trend Analyzer
Analyzes rate of change and projects time to threshold crossing.

IMPORTANT: Projections are LINEAR EXTRAPOLATIONS of recent trends, not forecasts.
They assume current rate of change continues unchanged, which is clinically
unrealistic. Use only as one input to clinical decision-making.
"""
import numpy as np
from typing import Dict, List, Optional, Tuple


class TrendAnalyzer:
    """Analyzes risk score trends and extrapolates time to threshold."""

    def __init__(self, critical_threshold: int = 80, high_threshold: int = 60):
        """
        Initialize trend analyzer.

        Args:
            critical_threshold: Score defining critical risk
            high_threshold: Score defining high risk
        """
        self.critical_threshold = critical_threshold
        self.high_threshold = high_threshold

    def compute_rate_of_change(
        self,
        scores: List[float],
        time_intervals_hours: Optional[List[float]] = None
    ) -> float:
        """
        Compute rate of change in risk score.

        Args:
            scores: List of risk scores over time (most recent last)
            time_intervals_hours: Time between measurements in hours.
                                 If None, assumes 1-hour intervals.

        Returns:
            Rate of change in points per hour
        """
        if len(scores) < 2:
            return 0.0

        if time_intervals_hours is None:
            time_intervals_hours = [1.0] * (len(scores) - 1)

        # Compute differences
        diffs = np.diff(scores)
        total_time = sum(time_intervals_hours)

        # Average rate of change
        rate = np.sum(diffs) / total_time if total_time > 0 else 0.0

        return float(rate)

    def extrapolate_time_to_threshold(
        self,
        current_score: float,
        rate_of_change: float,
        threshold: int
    ) -> Optional[float]:
        """
        Extrapolate time until threshold is crossed (LINEAR EXTRAPOLATION).

        Args:
            current_score: Current risk score
            rate_of_change: Rate of change in points per hour
            threshold: Threshold score to reach

        Returns:
            Hours until threshold crossed, or None if:
            - Already above threshold
            - Rate is negative or zero (won't reach threshold)
            - Extrapolation unrealistic (> 72 hours)
        """
        if current_score >= threshold:
            return None  # Already at/above threshold

        if rate_of_change <= 0:
            return None  # Not increasing or decreasing

        score_gap = threshold - current_score
        hours_to_threshold = score_gap / rate_of_change

        # Cap at 72 hours - longer extrapolations are clinically meaningless
        if hours_to_threshold > 72:
            return None

        return float(hours_to_threshold)

    def analyze_trend(
        self,
        scores: List[float],
        outcome_name: str,
        time_intervals_hours: Optional[List[float]] = None
    ) -> Dict:
        """
        Analyze trend for a single outcome.

        Args:
            scores: List of risk scores over time (most recent last)
            outcome_name: Name of the outcome
            time_intervals_hours: Time between measurements

        Returns:
            Dict with trend analysis including extrapolations
        """
        if len(scores) < 2:
            return {
                'outcome': outcome_name,
                'current_score': scores[-1] if scores else 0,
                'rate_of_change': 0.0,
                'trend_direction': 'insufficient_data',
                'time_to_high_risk_hours': None,
                'time_to_critical_risk_hours': None,
                'extrapolation_note': 'Insufficient historical data for trend analysis'
            }

        current_score = scores[-1]
        rate = self.compute_rate_of_change(scores, time_intervals_hours)

        # Determine trend direction
        if abs(rate) < 0.5:
            direction = 'stable'
        elif rate > 0:
            direction = 'increasing'
        else:
            direction = 'decreasing'

        # Extrapolate time to thresholds
        time_to_high = self.extrapolate_time_to_threshold(
            current_score, rate, self.high_threshold
        )
        time_to_critical = self.extrapolate_time_to_threshold(
            current_score, rate, self.critical_threshold
        )

        return {
            'outcome': outcome_name,
            'current_score': float(current_score),
            'rate_of_change': rate,
            'trend_direction': direction,
            'time_to_high_risk_hours': time_to_high,
            'time_to_critical_risk_hours': time_to_critical,
            'extrapolation_note': (
                'Linear extrapolation of recent trend. NOT a clinical forecast. '
                'Assumes constant rate of change, which is unrealistic. '
                'Clinical interventions and patient status changes will alter trajectory.'
            )
        }

    def analyze_all_trends(
        self,
        score_histories: Dict[str, List[float]],
        time_intervals_hours: Optional[List[float]] = None
    ) -> Dict[str, Dict]:
        """
        Analyze trends for all outcomes.

        Args:
            score_histories: Dict mapping outcome names to score lists
            time_intervals_hours: Time intervals between measurements

        Returns:
            Dict mapping outcome names to trend analysis
        """
        return {
            outcome: self.analyze_trend(scores, outcome, time_intervals_hours)
            for outcome, scores in score_histories.items()
        }


if __name__ == '__main__':
    # Test trend analyzer
    print("Testing TrendAnalyzer...")

    analyzer = TrendAnalyzer()

    # Test case 1: Increasing trend
    print("\nTest 1: Increasing trend")
    scores_increasing = [20, 25, 32, 40, 50]
    trend = analyzer.analyze_trend(scores_increasing, 'sepsis')
    print(f"Scores: {scores_increasing}")
    print(f"Current: {trend['current_score']}")
    print(f"Rate of change: {trend['rate_of_change']:.2f} points/hour")
    print(f"Direction: {trend['trend_direction']}")
    print(f"Time to HIGH risk: {trend['time_to_high_risk_hours']:.1f} hours"
          if trend['time_to_high_risk_hours'] else "Time to HIGH risk: N/A")
    print(f"Time to CRITICAL risk: {trend['time_to_critical_risk_hours']:.1f} hours"
          if trend['time_to_critical_risk_hours'] else "Time to CRITICAL risk: N/A")

    # Test case 2: Stable trend
    print("\nTest 2: Stable trend")
    scores_stable = [30, 31, 30, 32, 31]
    trend = analyzer.analyze_trend(scores_stable, 'aki')
    print(f"Scores: {scores_stable}")
    print(f"Direction: {trend['trend_direction']}")
    print(f"Rate: {trend['rate_of_change']:.2f}")

    # Test case 3: Decreasing trend
    print("\nTest 3: Decreasing trend")
    scores_decreasing = [60, 55, 48, 42, 38]
    trend = analyzer.analyze_trend(scores_decreasing, 'respiratory_failure')
    print(f"Scores: {scores_decreasing}")
    print(f"Direction: {trend['trend_direction']}")
    print(f"Rate: {trend['rate_of_change']:.2f}")

    # Test case 4: Already critical
    print("\nTest 4: Already at critical level")
    scores_critical = [70, 75, 82, 85, 88]
    trend = analyzer.analyze_trend(scores_critical, 'mortality')
    print(f"Scores: {scores_critical}")
    print(f"Current: {trend['current_score']}")
    print(f"Time to CRITICAL: {trend['time_to_critical_risk_hours']}")

    print("\nExtrapolation note:")
    print(trend['extrapolation_note'])

    print("\nTrendAnalyzer tests completed!")
